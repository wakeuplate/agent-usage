import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from agent_usage_ingest import ingest_codex_directory, ingest_usage_tray_history
from agent_usage_store import default_db_path, init_agent_schema
from codex_adapter import parse_codex_jsonl_file
from quota_adapter import flatten_snapshot
from dashboard import get_dashboard_data
from scanner import init_db


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


class TestCodexAdapter(unittest.TestCase):
    def test_mixed_model_fixture_joins_events_and_uses_last_usage(self):
        parsed = parse_codex_jsonl_file(FIXTURES / "codex" / "mixed-model-session.jsonl")
        self.assertEqual(parsed["diagnostics"]["unknown_events"], 1)
        self.assertEqual([turn["model"] for turn in parsed["turns"]], ["gpt-5-codex", "gpt-5-mini"])
        self.assertEqual([turn["total_tokens"] for turn in parsed["turns"]], [120, 230])
        self.assertEqual([turn["session_id"] for turn in parsed["turns"]], ["synthetic-session-001"] * 2)
        self.assertEqual([turn["project"] for turn in parsed["turns"]], ["synthetic/agent-usage"] * 2)

    def test_partial_tail_is_not_committed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "partial.jsonl"
            path.write_text(
                '{"type":"session_meta","payload":{"id":"s"}}\n'
                '{"type":"token_count","payload":{"info":{"last_token_usage":{"total_tokens":1}}}}\n'
                '{"type":"token_count"}',
                encoding="utf-8",
            )
            parsed = parse_codex_jsonl_file(path)
            self.assertTrue(parsed["diagnostics"]["partial_line"])
            self.assertEqual(len(parsed["turns"]), 1)
            self.assertLess(parsed["final_offset"], path.stat().st_size)

    def test_real_event_msg_wrapper_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rollout.jsonl"
            records = [
                {"type": "session_meta", "payload": {"id": "real-shape-session", "session_id": "real-shape-session"}},
                {"type": "event_msg", "payload": {"type": "thread_settings_applied", "thread_settings": {"model": "gpt-5"}}},
                {"type": "event_msg", "payload": {"type": "token_count", "info": {"last_token_usage": {"input_tokens": 3, "cached_input_tokens": 1, "output_tokens": 2, "reasoning_output_tokens": 1, "total_tokens": 5}}}},
            ]
            path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
            parsed = parse_codex_jsonl_file(path)
            self.assertEqual(len(parsed["turns"]), 1)
            self.assertEqual(parsed["turns"][0]["session_id"], "real-shape-session")
            self.assertEqual(parsed["turns"][0]["model"], "gpt-5")


class TestAgentIngestion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.conn = sqlite3.connect(self.root / "usage.db")
        self.conn.row_factory = sqlite3.Row
        init_agent_schema(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_codex_ingestion_is_incremental_and_deletion_retains_history(self):
        sessions = self.root / "sessions"
        sessions.mkdir()
        source = sessions / "synthetic.jsonl"
        source.write_text(
            '{"type":"session_meta","payload":{"id":"s"}}\n'
            '{"type":"thread_settings_applied","payload":{"thread_settings":{"model":"m"}}}\n'
            '{"type":"token_count","event_id":"e1","payload":{"info":{"last_token_usage":{"total_tokens":1}}}}\n',
            encoding="utf-8",
        )
        first = ingest_codex_directory(self.conn, sessions)
        second = ingest_codex_directory(self.conn, sessions)
        self.assertEqual(first["inserted"], 1)
        self.assertEqual(second["inserted"], 0)

        with source.open("a", encoding="utf-8") as handle:
            handle.write('{"type":"token_count","event_id":"e2","payload":{"info":{"last_token_usage":{"total_tokens":2}}}}\n')
        third = ingest_codex_directory(self.conn, sessions)
        self.assertEqual(third["inserted"], 1)
        source.unlink()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM codex_turns").fetchone()[0], 2)

    def test_usage_tray_nested_snapshot_is_flattened_and_deduped(self):
        source = self.root / "snapshots.jsonl"
        source.write_text(
            (FIXTURES / "usage-tray" / "snapshots.jsonl").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        first = ingest_usage_tray_history(self.conn, source)
        second = ingest_usage_tray_history(self.conn, source)
        self.assertEqual(first["inserted"], 6)
        self.assertEqual(second["inserted"], 0)
        rows = self.conn.execute("SELECT provider, window_name FROM quota_snapshots ORDER BY provider, window_name").fetchall()
        self.assertIn(("claude", "five_hour"), [(r[0], r[1]) for r in rows])

    def test_default_db_path_is_not_claude_directory(self):
        old = os.environ.get("AGENT_USAGE_DB")
        try:
            os.environ["AGENT_USAGE_DB"] = str(self.root / "custom.db")
            self.assertEqual(default_db_path(), self.root / "custom.db")
            self.assertNotIn(".claude", str(default_db_path()))
        finally:
            if old is None:
                os.environ.pop("AGENT_USAGE_DB", None)
            else:
                os.environ["AGENT_USAGE_DB"] = old

    def test_existing_codex_rows_receive_project_during_rescan(self):
        sessions = self.root / "sessions"
        sessions.mkdir()
        source = sessions / "synthetic.jsonl"
        self.conn.execute(
            "INSERT INTO codex_turns (source_path, event_id, session_id, project_name, model) VALUES (?, ?, ?, ?, ?)",
            (str(source), "e1", "s", "unknown", "m"),
        )
        self.conn.commit()
        source.write_text(
            '{"type":"session_meta","payload":{"id":"s","cwd":"C:\\\\synthetic\\\\agent-usage"}}\n'
            '{"type":"token_count","event_id":"e1","payload":{"info":{"last_token_usage":{"total_tokens":1}}}}\n',
            encoding="utf-8",
        )
        ingest_codex_directory(self.conn, sessions)
        project = self.conn.execute("SELECT project_name FROM codex_turns WHERE event_id = 'e1'").fetchone()[0]
        self.assertEqual(project, "synthetic/agent-usage")


class TestQuotaAdapter(unittest.TestCase):
    def test_flatten_keeps_provider_window_and_source(self):
        payload = json.loads((FIXTURES / "usage-tray" / "snapshots.jsonl").read_text(encoding="utf-8").splitlines()[0])
        rows = flatten_snapshot(payload)
        self.assertTrue(rows)
        self.assertTrue(all(row["provider"] in {"claude", "codex"} for row in rows))
        self.assertTrue(all(row["window_name"] for row in rows))


class TestDashboardAgentData(unittest.TestCase):
    def test_dashboard_data_exposes_codex_quota_and_ingestion_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "usage.db"
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            init_db(conn)
            conn.execute(
                """
                INSERT INTO codex_turns
                    (source_path, event_id, session_id, timestamp, model,
                     input_tokens, cached_input_tokens, output_tokens,
                     reasoning_output_tokens, total_tokens, model_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("synthetic.jsonl", "e", "s", "2026-07-12T00:00:00Z", "gpt-5", 1, 0, 2, 0, 3, "thread_settings"),
            )
            conn.execute(
                """
                INSERT INTO quota_snapshots
                    (snapshot_id, captured_at, provider, source, window_name,
                     available, used_percent, remaining_percent, reset_at,
                     window_duration_mins, error_code, schema_version)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("q", "2026-07-12T00:00:00Z", "codex", "test", "five_hour", 1, 10, 90, None, 300, None, "test"),
            )
            conn.commit()
            conn.close()
            data = get_dashboard_data(path)
            self.assertEqual(data["codex_models"], ["gpt-5"])
            self.assertEqual(len(data["codex_daily_by_model"]), 1)
            self.assertEqual(data["codex_daily_by_model"][0]["project"], "unknown")
            self.assertEqual(len(data["quota_snapshots"]), 1)
            self.assertIn("ingestion_status", data)


if __name__ == "__main__":
    unittest.main()
