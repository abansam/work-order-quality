"""Build the fictional dispatch register before mutating field returns."""

from random import Random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd


def generate(folder=Path("data")):
    folder.mkdir(exist_ok=True, parents=True)
    rng = Random(2718)
    assets = {f"EQ-{i:03}": ["Pine", "Vale", "Ridge"][i % 3] for i in range(90)}
    rows = []
    for i in range(3000):
        eq = rng.choice(list(assets))
        day = date(2026, 7, 1) + timedelta(days=rng.randrange(145))
        rows.append(
            [
                f"WO-{i:05}",
                eq,
                assets[eq],
                rng.choice(["PM", "CM"]),
                str(day),
                str(day + timedelta(days=rng.randrange(3))),
                rng.randint(2, 9),
            ]
        )
    raw = pd.DataFrame(
        rows, columns="order_id asset site kind completed submitted crew_hours".split()
    )
    raw.to_csv(folder / "truth.csv", index=False)
    raw[["order_id", "asset"]].to_csv(folder / "dispatch.csv", index=False)
    pd.DataFrame(assets.items(), columns=["asset", "site"]).to_csv(
        folder / "assets.csv", index=False
    )
    for i, r in raw.iterrows():

        def chance(p):
            return rng.random() < p

        if chance(0.03):
            raw.at[i, "asset"] = f"EQ-{(int(r.asset[-3:])+3)%90:03}"
        if chance(0.02):
            raw.at[i, "asset"] = "EQ-999"
        if chance(0.014):
            raw.at[i, "order_id"] = f"X{i}"
        if chance(0.035):
            raw.at[i, "site"] = "Vale" if r.site != "Vale" else "Pine"
        if chance(0.04):
            raw.at[i, "kind"] = ""
        elif chance(0.018):
            raw.at[i, "kind"] = "XX"
        if chance(0.022):
            raw.at[i, "completed"] = "2026-02-30"
        if chance(0.11 if i % 2 else 0.02):
            raw.at[i, "submitted"] = str(
                date.fromisoformat(r.completed) + timedelta(days=6)
            )
        elif chance(0.02):
            raw.at[i, "submitted"] = "2026-05-01"
        if chance(0.017):
            raw.at[i, "crew_hours"] = 0
        elif chance(0.025):
            raw.at[i, "crew_hours"] = 36
    raw.crew_hours = raw.crew_hours.astype(str)
    raw.loc[rng.sample(range(len(raw)), 45), "crew_hours"] = "n/a"
    for col in ["order_id", "asset", "site", "kind"]:
        for i in rng.sample(range(len(raw)), 180):
            if raw.at[i, col]:
                raw.at[i, col] = " " + raw.at[i, col].lower() + " "
    copies = raw.loc[rng.sample(range(3000), 120)].copy()
    copies.iloc[:40, -1] = "12"
    raw.iloc[::2].to_csv(folder / "field.csv", index=False)
    pd.concat([raw.iloc[1::2], copies]).to_excel(folder / "office.xlsx", index=False)


if __name__ == "__main__":
    generate()
