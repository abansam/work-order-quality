import sqlite3
from pathlib import Path
import pytest
import pandas as pd
from openpyxl import load_workbook
from engine import ingest, normalize, check, config, FIELDS
from pipeline import build
from simulate import generate


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    root = tmp_path_factory.mktemp("pilot")
    generate(root / "input")
    for orig, new in zip(ingest(Path("data")), ingest(root / "input")):
        assert orig.equals(new)
    f = build(root / "input", root / "out")
    return f, root


def test_decisions(batch):
    f, _ = batch
    r = f["records"]
    assert r.decision.value_counts().to_dict() == dict(
        Release=2125, Review=233, Hold=682, Suppress=80
    )
    assert len(r) == r.source.nunique() == 3120
    assert len(f["exceptions"]) == 1369
    assert set(f["exceptions"].rule) == set(config()["rules"])
    assert f["queue"].source.nunique() == len(f["queue"]) == 915


def test_truth_after_release(batch):
    f, root = batch
    truth = pd.read_csv(root / "input/truth.csv", dtype=str).set_index("order_id")
    actual = f["released"][FIELDS].set_index("order_id")
    assert actual.index.is_unique
    pd.testing.assert_frame_equal(actual, truth.loc[actual.index])


def test_reversible_audit(batch):
    f, _ = batch
    fixed = f["records"].set_index("source")[FIELDS].copy()
    assert len(f["audit"]) == 743
    for a in f["audit"].itertuples():
        assert fixed.at[a.source, a.field] == a.replacement
        fixed.at[a.source, a.field] = a.original
    assert fixed.equals(f["originals"].set_index("source"))
    assert normalize(f["records"])[1].empty


def test_sql(batch):
    _, root = batch
    db = sqlite3.connect(root / "out/quality.sqlite")
    assert db.execute("select * from unreconciled").fetchall() == []
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    assert db.execute(
        "SELECT COUNT(DISTINCT order_id) FROM exceptions WHERE rule='Conflict'"
    ).fetchone() == (39,)
    db.executescript(Path("sql/review.sql").read_text())
    db.close()


def test_workbook(batch):
    f, root = batch
    wb = load_workbook(root / "out/quality.xlsx", data_only=True, read_only=True)
    assert wb["Overview"]["A5"].value == len(f["released"])
    assert wb["Overview"]["G5"].value == pytest.approx(f["scores"].clean.mean())
    assert wb["exceptions"].max_row == 1370
    wb.close()


def test_scores(batch):
    f, _ = batch
    s = f["scores"].set_index("dimension")
    assert s.loc["Accuracy", "clean_base"] == 3080
    assert s.loc["Uniqueness", "clean_pass"] == 2962
    assert round(s.clean.mean() * 100, 2) == 93.82
    assert round(s.raw.mean() * 100, 2) == 88.74


@pytest.mark.parametrize(
    "field,value,rule",
    [
        ("submitted", "2026-02-29", "Calendar"),
        ("completed", "2026-7-01", "Calendar"),
        ("crew_hours", "NaN", "Numeric"),
        ("crew_hours", "-2", "Positive"),
        ("crew_hours", "inf", "Numeric"),
        ("asset", "EQ-999", "Reference"),
        ("order_id", "wo-01", "Identifier"),
        ("site", "Wrong", "Location"),
        ("kind", "", "Required"),
        ("kind", "RM", "Category"),
        ("submitted", "2025-12-01", "Sequence"),
        ("submitted", "2026-12-03", "Late"),
        ("crew_hours", "100", "Outlier"),
        ("asset", "EQ-090", "Assignment"),
    ],
)
def test_rules(field, value, rule):
    raw, s, d = ingest(Path("data"))
    f = normalize(raw.head(100))[0]
    f.loc[0, field] = value
    _, e, _ = check(f, s, d, config())
    assert rule in set(e[e.source == f.source[0]].rule)


def test_threshold_and_versions():
    raw, s, d = ingest(Path("data"))
    f = normalize(raw.head(3))[0]
    f.iloc[1:, 1:] = f.iloc[0, 1:].values
    f["completed"] = "2026-01-01"
    f["submitted"] = "2026-01-03"
    _, e, _ = check(f, s, d, config())
    assert "Late" not in set(e.rule)
    assert (e.rule == "Replay").sum() == 2
    f.loc[1, "crew_hours"] = "101"
    r, e, _ = check(f, s, d, config() | {"max_days": 1})
    assert (e.rule == "Conflict").sum() == 3
    assert (e.rule == "Late").sum() == 3
    assert set(r.decision) == {"Hold"}


def test_schema_failure_preserves_output(tmp_path):
    (tmp_path / "field.csv").write_text("incorrect\n1\n")
    dest = tmp_path / "out"
    dest.mkdir()
    (dest / "records.csv").write_text("previous")
    with pytest.raises(ValueError, match="wrong columns"):
        build(tmp_path, dest)
    assert (dest / "records.csv").read_text() == "previous"


def test_ambiguous_master(tmp_path):
    generate(tmp_path)
    (tmp_path / "assets.csv").write_text("asset,site\nEQ-000,Pine\nEQ-000,Vale\n")
    with pytest.raises(ValueError, match="Invalid reference"):
        ingest(tmp_path)


def test_bad_key_pair_is_held_without_guessing_identity(batch):
    f, _ = batch
    pair = f["records"].query("order_id == 'X552'")
    assert len(pair) == 2 and set(pair.decision) == {"Hold"}
    flags = f["exceptions"].query("order_id == 'X552'")
    assert (flags.rule == "Identifier").sum() == 2
    assert "Conflict" not in set(flags.rule)


def test_all_changed_versions_isolated(batch):
    f, _ = batch
    r = f["records"]
    # Generator appends 40 altered copies at office sheet rows 1502 through 1541.
    changed = r[r.source.isin([f"office.xlsx:{i}" for i in range(1502, 1542)])]
    pairs = r[r.order_id.isin(changed.order_id)]
    assert len(pairs) == 80 and set(pairs.decision) == {"Hold"}
