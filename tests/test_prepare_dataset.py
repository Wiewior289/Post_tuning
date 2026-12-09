import unittest

from scripts.prepare_dataset import build_text, split_records, validate_records

PROMPTS = {age: f"prompt {age}" for age in (3, 4, 5, 6, 12)}


def sample():
    return {
        "id": "KIDS-0001",
        "age": 5,
        "category": "science",
        "messages": [
            {"role": "user", "content": "Dlaczego pada deszcz?"},
            {"role": "assistant", "content": "Woda w chmurach łączy się w krople."}
        ]
    }


class DatasetTests(unittest.TestCase):
    def test_valid_record(self):
        validate_records([sample()])

    def test_wrong_role_order_fails(self):
        record = sample()
        record["messages"][0]["role"] = "assistant"
        with self.assertRaises(ValueError):
            validate_records([record])

    def test_unknown_age_fails(self):
        record = sample()
        record["age"] = 7
        with self.assertRaises(ValueError):
            validate_records([record])

    def test_formatter_returns_assistant_span_and_eos(self):
        text, spans, eos = build_text(sample(), PROMPTS)
        start, end = spans[0]
        self.assertEqual(
            text[start:end],
            sample()["messages"][1]["content"]
        )
        self.assertEqual(text[eos[0]:eos[1]], "</s>")

    def test_small_age_groups_remain_in_train(self):
        train, validation, test = split_records([sample()])
        self.assertEqual(len(train), 1)
        self.assertEqual(validation, [])
        self.assertEqual(test, [])


if __name__ == "__main__":
    unittest.main()
