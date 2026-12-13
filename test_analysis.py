"""Проверка подготовки данных и ранговой корреляции."""

import unittest

import pandas as pd

from analysis import SOURCE, check_hypothesis, prepare


class AnalysisTest(unittest.TestCase):
    """Проверяет анализ дневных торгов."""

    def test_clean(self) -> None:
        """Проверяет удаление дубликатов, пропусков и ошибочных цен."""
        data = pd.read_csv(SOURCE).head(6)
        data.loc[3, "open"] = 0
        data.loc[4, "low"] = 10000
        data.loc[5, "begin"] = "ошибка"
        frame = prepare(pd.concat([data, data.iloc[:1], data]).iloc[::-1])
        self.assertEqual(len(frame), 3)
        self.assertTrue(frame["date"].is_monotonic_increasing)
        self.assertAlmostEqual(frame.loc[0, "spread"], 100 * 30.2 / 693.2)
        data.loc[0, "value"] = None
        with self.assertRaises(ValueError):
            prepare(data)

    def test_ranks(self) -> None:
        """Проверяет совпадающие ранги с повторяющимися значениями."""
        data = pd.DataFrame({"turnover": [2, 4, 4], "spread": [1, 3, 3]})
        rho, p = check_hypothesis(data)
        self.assertAlmostEqual(rho, 1)
        self.assertAlmostEqual(p, 1 / 3)
        data["spread"] = 5
        with self.assertRaises(ValueError):
            check_hypothesis(data)

    def test_sample(self) -> None:
        """Сверяет результат на сохранённой выборке."""
        frame = prepare(pd.read_csv(SOURCE))
        self.assertEqual(len(frame), 316)
        rho, p = check_hypothesis(frame)
        self.assertAlmostEqual(rho, 0.7531, places=4)
        self.assertAlmostEqual(p, 1 / 316)
