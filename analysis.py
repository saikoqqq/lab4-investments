"""Исследование оборота и размаха цены акций Татнефти за 2025 год."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
SOURCE = ROOT / "data" / "tatn_2025.csv"
FIELDS = ["open", "high", "low", "close", "value", "volume"]


def prepare(data: pd.DataFrame) -> pd.DataFrame:
    """Отбирает корректные дневные свечи и вычисляет размах в процентах."""
    frame = data[["begin"] + FIELDS].copy()
    frame["date"] = pd.to_datetime(frame.pop("begin"), format="ISO8601",
                                   errors="coerce")
    for field in FIELDS:
        frame[field] = pd.to_numeric(frame[field], errors="coerce")
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    frame = frame[frame["date"].dt.year == 2025]
    frame = frame[(frame[FIELDS] > 0).all(axis=1)]
    for field in ["open", "close"]:
        frame = frame[frame[field].between(frame["low"], frame["high"])]
    frame["date"] = frame["date"].dt.normalize()
    frame = frame.drop_duplicates("date").sort_values("date")
    if len(frame) < 3:
        raise ValueError("Недостаточно данных.")
    frame["spread"] = 100 * (frame["high"] - frame["low"]) / frame["open"]
    frame["turnover"] = frame["value"] / 1_000_000
    return frame.reset_index(drop=True)


def check_hypothesis(frame: pd.DataFrame) -> tuple[float, float]:
    """Проверяет положительную связь методом циклических сдвигов.

    Выход: ранговая корреляция Спирмена и одностороннее p-значение.
    """
    x = frame["turnover"].rank()
    y = frame["spread"].rank()
    if x.nunique() < 2 or y.nunique() < 2:
        raise ValueError("Для постоянного ряда корреляция не определена.")
    observed = x.corr(y)
    # Нулевой сдвиг соответствует исходным парам наблюдений.
    count = 0
    for shift in range(len(frame)):
        shifted = pd.Series(np.roll(y, shift), index=x.index)
        if x.corr(shifted) >= observed:
            count += 1
    return observed, count / len(frame)


def draw(frame: pd.DataFrame, output: Path) -> None:
    """Строит график цены закрытия и диаграмму рассеяния."""
    output.mkdir(exist_ok=True)
    for name in ["price", "spread"]:
        fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
        if name == "price":
            ax.plot(frame["date"], frame["close"], color="#16568a")
            ax.set_title("Татнефть (TATN) за 2025 год")
            ax.set_ylabel("Цена закрытия, руб.")
            ax.tick_params(axis="x", rotation=25)
        else:
            ax.scatter(frame["turnover"], frame["spread"], s=22,
                       color="#00786c", alpha=0.65)
            ax.set_title("Оборот и дневной размах цены TATN")
            ax.set_xlabel("Оборот, млн руб.")
            ax.set_ylabel("Размах к цене открытия, %")
        ax.set_axisbelow(True)
        ax.grid(alpha=0.25)
        fig.savefig(output / f"{name}.png", dpi=180)
        plt.close(fig)


def main() -> None:
    """Загружает выборку, выводит статистику и сохраняет графики."""
    try:
        data = pd.read_csv(SOURCE)
        frame = prepare(data)
        rho, p = check_hypothesis(frame)
        print(f"Строк до очистки — {len(data)}, после — {len(frame)}.")
        print(frame[["turnover", "spread", "close"]].describe().round(3))
        print(f"Коэффициент Спирмена = {rho:.4f}, p = {p:.5f}")
        if p < 0.05:
            print("Отвергаем H0 на уровне значимости 0,05.")
        else:
            print("Нет оснований отвергать H0 на уровне 0,05.")
        draw(frame, ROOT / "docs")
    except (OSError, KeyError, ValueError) as error:
        print(f"Проверьте файл данных и каталог графиков. {error}")


if __name__ == "__main__":
    main()
