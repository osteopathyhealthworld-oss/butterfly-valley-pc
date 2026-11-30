import unittest
from detect import diagnostics, MODELS, REVISIONS

class InspectorTests(unittest.TestCase):
    def test_stats(self):
        result = diagnostics("First sentence. Second one!")
        self.assertEqual(result["words"], 4)
        self.assertEqual(result["sentence_word_counts"], [2, 2])

    def test_pins(self):
        self.assertEqual(set(MODELS.values()), set(REVISIONS))
        self.assertTrue(all(len(v) == 40 for v in REVISIONS.values()))

if __name__ == "__main__":
    unittest.main()
