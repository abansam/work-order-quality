"""Rebuild a reporting snapshot in a staging directory."""

import sqlite3, logging, hashlib, json
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
from engine import ingest, normalize, check, compare, config
from reports import render


def build(folder=Path("data"), dest=Path("output")):
    c = config()
    f, sites, dispatch = ingest(folder)
    g, audit = normalize(f)
    prior, old, b = check(f, sites, dispatch, c)
    result, events, w = check(g, sites, dispatch, c)
    scores = compare(b, w)
    if scores.isna().any().any():
        raise ValueError("No comparable dispatch records")
    frames = {
        "originals": f,
        "records": result,
        "assets": sites.reset_index(),
        "dispatch": dispatch.reset_index(),
        "exceptions": events,
        "audit": audit,
        "scores": scores,
        "baseline": old,
        "catalogue": pd.DataFrame.from_dict(
            c["rules"],
            orient="index",
            columns=["dimension", "severity", "owner", "action"],
        )
        .rename_axis("rule")
        .reset_index(),
    }
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)
        db = sqlite3.connect(stage / "quality.sqlite")
        try:
            for table, df in frames.items():
                df.to_sql(table, db, index=False)
            db.executescript(Path("sql/controls.sql").read_text())
            if db.execute("SELECT COUNT(*) FROM unreconciled").fetchone()[0]:
                raise RuntimeError("Release control failed")
            for view in ["released", "queue", "handoffs"]:
                frames[view] = pd.read_sql_query("SELECT * FROM " + view, db)
        finally:
            db.close()
        frames["rejected"] = result[result.decision.isin(["Hold", "Suppress"])]
        for name in [
            "released",
            "rejected",
            "queue",
            "records",
            "exceptions",
            "audit",
            "scores",
            "handoffs",
        ]:
            frames[name].to_csv(stage / (name + ".csv"), index=False)
        inputs = [
            folder / x
            for x in ("field.csv", "office.xlsx", "assets.csv", "dispatch.csv")
        ] + [Path("rules.json"), Path("sql/controls.sql")]
        (stage / "inputs.json").write_text(
            json.dumps(
                {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
                indent=2,
            )
        )
        render(stage, frames)
        dest.mkdir(exist_ok=True)
        for p in stage.iterdir():
            p.replace(dest / p.name)
    logging.info(
        "Rows %d | edits %d | events %d | %s",
        len(f),
        len(audit),
        len(events),
        result.decision.value_counts().to_dict(),
    )
    return frames


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        build()
    except Exception:
        logging.exception("Batch failed")
        raise
