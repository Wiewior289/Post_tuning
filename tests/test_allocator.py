import unittest

from scripts.build_corpus_plan import allocate_matrix, build_plan


class AllocatorTests(unittest.TestCase):
    def setUp(self):
        self.ages = {3: 35, 4: 35, 5: 35, 6: 35, 12: 60}
        self.categories = {
            "science": 40, "curiosity": 30, "conversation": 30,
            "humor": 30, "emotions": 30, "safety": 20, "logic": 20
        }

    def test_exact_row_and_column_totals(self):
        matrix = allocate_matrix(self.ages, self.categories)
        self.assertEqual(
            {age: sum(row.values()) for age, row in matrix.items()},
            self.ages
        )
        self.assertEqual(
            {
                category: sum(matrix[age][category] for age in self.ages)
                for category in self.categories
            },
            self.categories
        )

    def test_cells_are_floor_or_ceil(self):
        matrix = allocate_matrix(self.ages, self.categories)
        total = sum(self.ages.values())
        for age, row in matrix.items():
            for category, value in row.items():
                quota = self.ages[age] * self.categories[category] / total
                self.assertIn(value, {int(quota), int(quota) + 1})

    def test_plan_has_200_unique_ids(self):
        records, _ = build_plan(self.ages, self.categories, 20261209)
        self.assertEqual(len(records), 200)
        self.assertEqual(len({r["id"] for r in records}), 200)

    def test_plan_is_deterministic(self):
        a, _ = build_plan(self.ages, self.categories, 20261209)
        b, _ = build_plan(self.ages, self.categories, 20261209)
        self.assertEqual(a, b)

    def test_inconsistent_margins_fail(self):
        with self.assertRaises(ValueError):
            allocate_matrix({3: 2}, {"science": 1})


if __name__ == "__main__":
    unittest.main()
