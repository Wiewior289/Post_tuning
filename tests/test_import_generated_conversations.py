import json
import tempfile
import unittest
from pathlib import Path

from scripts.import_generated_conversations import (
    build_record, load_plan, validate_messages, validate_timestamp
)


class ImporterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plan = self.root / "plan.jsonl"
        self.plan.write_text(json.dumps({
            "id": "PLAN-0001", "age": 5, "category": "science", "status": "planned"
        }) + "\n", encoding="utf-8")
        self.messages = [
            {"role": "user", "content": "Dlaczego pada deszcz?"},
            {"role": "assistant", "content": "Woda paruje i tworzy chmury."},
            {"role": "user", "content": "A skąd bierze się woda?"},
            {"role": "assistant", "content": "Z mórz, jezior i rzek."},
            {"role": "user", "content": "Czy deszcz wraca do morza?"},
            {"role": "assistant", "content": "Tak, między innymi rzekami."},
        ]

    def test_load_plan(self):
        self.assertIn("PLAN-0001", load_plan(self.plan))

    def test_valid_three_turns(self):
        validate_messages(self.messages, "test")

    def test_reject_too_few_turns(self):
        with self.assertRaises(ValueError):
            validate_messages(self.messages[:4], "test")

    def test_reject_wrong_role_order(self):
        bad = [dict(x) for x in self.messages]
        bad[2]["role"] = "assistant"
        with self.assertRaises(ValueError):
            validate_messages(bad, "test")

    def test_reject_extra_message_fields(self):
        bad = [dict(x) for x in self.messages]
        bad[0]["age"] = 5
        with self.assertRaises(ValueError):
            validate_messages(bad, "test")

    def test_reject_empty_content(self):
        bad = [dict(x) for x in self.messages]
        bad[1]["content"] = " "
        with self.assertRaises(ValueError):
            validate_messages(bad, "test")

    def test_timestamp_requires_timezone(self):
        with self.assertRaises(ValueError):
            validate_timestamp("2026-12-13T12:00:00")

    def test_timestamp_accepts_utc(self):
        self.assertEqual(validate_timestamp("2026-12-13T12:00:00Z"), "2026-12-13T12:00:00Z")

    def test_record_is_never_approved(self):
        record = build_record(
            "PLAN-0001", self.messages,
            {"age": 5, "category": "science"},
            "OpenAI", "GPT", "apt3-kids-generation-v1.1", "2026-12-13T12:00:00Z"
        )
        self.assertEqual(record["id"], "KIDS-0001")
        self.assertEqual(record["status"], "generated")
        self.assertFalse(record["review"]["approved"])
        self.assertIsNone(record["review"]["safety"])
        self.assertEqual(record["provenance"]["plan_id"], "PLAN-0001")


if __name__ == "__main__":
    unittest.main()
