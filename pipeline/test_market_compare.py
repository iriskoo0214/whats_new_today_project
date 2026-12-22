"""시장/종목 영향 분류와 거래일 맞추기를 확인한다.

실행:  .venv/bin/python -m unittest discover -s pipeline -p 'test_*.py'
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market_compare import _pct_on, describe


class DescribeTest(unittest.TestCase):
    def kind(self, stock, index):
        return describe(stock, index, "코스피")["kind"]

    def test_kinds(self):
        self.assertEqual(self.kind(-3.4, -2.9), "market")
        self.assertEqual(self.kind(0.2, -0.1), "calm")
        self.assertEqual(self.kind(-6.0, -2.0), "both")
        self.assertEqual(self.kind(-3.0, 1.0), "stock")    # 반대로 움직임
        self.assertEqual(self.kind(-0.2, -3.0), "stock")   # 시장보다 버팀

    def test_direction_words(self):
        self.assertIn("더 내렸어요", describe(-6.0, -2.0, "코스피")["text"])
        self.assertIn("높아요", describe(-0.2, -3.0, "코스피")["text"])
        self.assertIn("낮아요", describe(-3.0, 1.0, "코스피")["text"])

    def test_same_day_only(self):
        closes = {date(2026, 12, 17): 100.0, date(2026, 12, 18): 98.0}
        self.assertAlmostEqual(_pct_on(closes, date(2026, 12, 18)), -2.0)
        self.assertIsNone(_pct_on(closes, date(2026, 12, 21)))
        self.assertIsNone(_pct_on(closes, date(2026, 12, 17)))


if __name__ == "__main__":
    unittest.main()
