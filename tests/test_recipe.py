import json, unittest
from pathlib import Path
from recipe import bounds, validate


class Recipes(unittest.TestCase):
    def test_aliases(self):
        data = {
            "parts": [{"shape": "cube", "size": float("nan"), "color": "#abc"}] * 30
        }
        parts = validate(data)["parts"]
        self.assertEqual(len(parts), 24)
        self.assertEqual(parts[0]["shape"], "box")
        self.assertEqual(parts[0]["color"], "#aabbcc")
        json.dumps(parts, allow_nan=False)

    def test_examples(self):
        for path in Path("examples").glob("*.json"):
            model = validate(json.loads(path.read_text()))
            lo, hi = bounds(model["parts"])
            self.assertLessEqual(max(b - a for a, b in zip(lo, hi)), 0.501)
            self.assertAlmostEqual(lo[1], 0, places=3)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            validate({"parts": [{"shape": "unknown"}]})
