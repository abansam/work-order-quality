"""Row-level decisions. The simulation truth file is never loaded here."""

from pathlib import Path
import json
import pandas as pd
import numpy as np

FIELDS = "order_id asset site kind completed submitted crew_hours".split()
CODES = FIELDS[:4]


def config():
    return json.loads(Path("rules.json").read_text())


def ingest(folder):
    parts = []
    for name, reader in [("field.csv", pd.read_csv), ("office.xlsx", pd.read_excel)]:
        frame = reader(folder / name, dtype=str, keep_default_na=False)
        if list(frame) != FIELDS or frame.empty:
            raise ValueError(f"{name}: wrong columns or empty batch")
        frame.insert(0, "source", [f"{name}:{i+2}" for i in range(len(frame))])
        parts.append(frame)

    def lookup(name, cols):
        f = pd.read_csv(folder / name, dtype=str, keep_default_na=False)
        if (
            list(f) != cols
            or f.empty
            or (f == "").any().any()
            or f.iloc[:, 0].duplicated().any()
        ):
            raise ValueError("Invalid reference: " + name)
        return f.set_index(cols[0])[cols[1]]

    sites = lookup("assets.csv", ["asset", "site"])
    dispatch = lookup("dispatch.csv", ["order_id", "asset"])
    if not dispatch.isin(sites.index).all():
        raise ValueError("Unregistered dispatch asset")
    return pd.concat(parts, ignore_index=True), sites, dispatch


def normalize(raw):
    clean = raw.copy()
    log = []
    for col in CODES:
        v = raw[col].str.strip()
        clean[col] = v.str.title() if col == "site" else v.str.upper()
        for i in raw.index[raw[col] != clean[col]]:
            log.append(
                [
                    raw.source[i],
                    col,
                    raw[col][i],
                    clean[col][i],
                    "Trim and normalize case",
                ]
            )
    return clean, pd.DataFrame(
        log, columns=["source", "field", "original", "replacement", "operation"]
    )


def check(f, sites, dispatch, c):
    flags = {}
    flags["Required"] = f[FIELDS].apply(lambda s: s.str.strip().eq("")).any(axis=1)
    flags["Identifier"] = ~(
        f.order_id.str.fullmatch(c["order_pattern"])
        & f.asset.str.fullmatch(c["asset_pattern"])
    )

    def date(s):
        return pd.to_datetime(
            s.where(s.str.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}")),
            format="%Y-%m-%d",
            errors="coerce",
        )

    end, posted = map(date, [f.completed, f.submitted])
    flags["Calendar"] = end.isna() | posted.isna()
    hours = pd.to_numeric(f.crew_hours, errors="coerce")
    flags["Numeric"] = ~np.isfinite(hours)
    flags["Positive"] = hours.le(0)
    flags["Category"] = ~f.kind.isin(c["kinds"])
    known = f.asset.isin(sites.index)
    linked = f.order_id.isin(dispatch.index)
    flags["Reference"] = ~(known & linked)
    flags["Location"] = known & f.site.ne(f.asset.map(sites))
    flags["Sequence"] = posted < end
    flags["Assignment"] = linked & f.asset.ne(f.order_id.map(dispatch))
    flags["Late"] = (posted - end).dt.days.gt(c["max_days"])
    q1, q3 = hours[np.isfinite(hours) & hours.gt(0)].quantile([0.25, 0.75])
    flags["Outlier"] = hours.gt(q3 + c["iqr_multiplier"] * (q3 - q1)) & np.isfinite(
        hours
    )
    keyed = f.order_id.str.fullmatch(c["order_pattern"])
    versions = f.drop_duplicates(FIELDS).order_id.value_counts()
    flags["Conflict"] = keyed & f.order_id.map(versions).gt(1)
    flags["Replay"] = keyed & ~flags["Conflict"] & f.duplicated(FIELDS)
    spec = c["rules"]
    if flags.keys() != spec.keys():
        raise ValueError("Rule catalogue mismatch")
    masks = pd.DataFrame(flags)
    state = pd.Series("Release", index=f.index)
    for level in ["Review", "Hold", "Suppress"]:
        state[masks[[k for k in spec if spec[k][1] == level]].any(axis=1)] = level
    result = f.assign(decision=state)
    events = [
        [f.source[i], f.order_id[i], k, *spec[k], state[i]]
        for k in flags
        for i in f.index[masks[k]]
    ]
    issues = pd.DataFrame(
        events,
        columns="source order_id rule dimension severity owner action decision".split(),
    )
    scores = {}
    for dim in dict.fromkeys(x[0] for x in spec.values()):
        eligible = linked if dim == "Accuracy" else pd.Series(True, index=f.index)
        passed = ~masks[[k for k in flags if spec[k][0] == dim]].any(axis=1)
        scores[dim] = (int((eligible & passed).sum()), int(eligible.sum()))
    return result, issues, scores


def compare(before, after):
    scores = pd.DataFrame(
        [[k, *before[k], *after[k]] for k in before],
        columns="dimension raw_pass raw_base clean_pass clean_base".split(),
    )
    for stage in ["raw", "clean"]:
        scores[stage] = scores[stage + "_pass"] / scores[stage + "_base"].replace(
            0, np.nan
        )
    return scores
