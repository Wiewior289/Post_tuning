import json
import tempfile
import unittest
from pathlib import Path

from scripts.export_generation_prompts import build_prompt, read_jsonl

PROFILES = {
    "3": {"system_prompt": "Profil trzylatka.", "style": "krótko"},
    "4": {"system_prompt": "Profil czterolatka.", "style": "prosto"},
    "5": {"system_prompt": "Profil pięciolatka.", "style": "przykłady"},
    "6": {"system_prompt": "Profil sześciolatka.", "style": "myślenie"},
    "12": {"system_prompt": "Profil dwunastolatka.", "style": "partnersko"},
}
CARD = {
    "id": "PLAN-0001", "age": 5, "category": "science",
    "topic": "powstawanie tęczy", "task_type": "wyjaśnij zjawisko",
    "age_guidance": "Proste wyjaśnienia."
}

class PromptExportTests(unittest.TestCase):
    def test_prompt_contains_age_profile_and_task(self):
        prompt = build_prompt(CARD, PROFILES)
        self.assertIn("Profil pięciolatka.", prompt)
        self.assertIn("powstawanie tęczy", prompt)
        self.assertIn("Nie wymyślaj faktów", prompt)

    def test_jsonl_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.jsonl"
            path.write_text(
                json.dumps({"id": "A"}, ensure_ascii=False) + "\n",
                encoding="utf-8"
            )
            self.assertEqual(read_jsonl(path), [{"id": "A"}])

if __name__ == "__main__":
    unittest.main()
