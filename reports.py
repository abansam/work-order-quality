import pandas as pd
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit


def workbook(path, f):
    with pd.ExcelWriter(
        path,
        engine="xlsxwriter",
        engine_kwargs={
            "options": {"strings_to_formulas": False, "strings_to_urls": False}
        },
    ) as x:
        book = x.book
        navy = "#123048"
        teal = "#00776E"

        def style(size, bg, fg="white", fmt="General"):
            return book.add_format(
                dict(
                    bold=True,
                    font_size=size,
                    bg_color=bg,
                    font_color=fg,
                    num_format=fmt,
                    valign="vcenter",
                )
            )

        title = style(18, navy)
        head = style(11, teal)
        num = style(14, "#E4F3EE", navy, "#,##0")
        pct = style(12, "#E4F3EE", navy, "0.00%")
        cover = book.add_worksheet("Overview")
        cover.hide_gridlines(2)
        cover.set_column("A:H", 16)
        cover.set_row(0, 40)
        cover.merge_range(
            "A1:H1", "  Work order release   /   Maintenance reporting", title
        )
        cover.merge_range(
            "A2:H2",
            "  Synthetic pilot     •     July – November 2026     /     One decision per submission",
            head,
        )
        for name in [
            "scores",
            "handoffs",
            "queue",
            "exceptions",
            "audit",
            "released",
            "rejected",
            "records",
            "originals",
            "catalogue",
            "baseline",
            "assets",
            "dispatch",
        ]:
            df = f[name]
            df.to_excel(x, sheet_name=name, index=False)
            sheet = x.sheets[name]
            sheet.freeze_panes(1, 1)
            sheet.hide_gridlines(2)
            sheet.set_row(0, 26)
            sheet.autofilter(0, 0, len(df), len(df.columns) - 1)
            for j, col in enumerate(df):
                sheet.write(0, j, col, head)
                sheet.set_column(
                    j,
                    j,
                    max(
                        16,
                        len(col) + 4,
                        int(df[col].astype(str).str.len().max()) + 3 if len(df) else 0,
                    ),
                )
            if name == "scores":
                for i, row in df.iterrows():
                    for j, expr in [(5, "B@/C@"), (6, "D@/E@")]:
                        sheet.write_formula(
                            i + 1,
                            j,
                            "=" + expr.replace("@", str(i + 2)),
                            pct,
                            row.iloc[j],
                        )
            if "decision" in df:
                j = df.columns.get_loc("decision")
                sheet.conditional_format(
                    1,
                    j,
                    len(df),
                    j,
                    {
                        "type": "text",
                        "criteria": "containing",
                        "value": "Hold",
                        "format": style(10, "#FBE6DE", "#96391B"),
                    },
                )
        for i, label in enumerate(["Release", "Hold", "Review", "Suppress"]):
            cover.write(3, i, label, head)
            cover.write_formula(
                4,
                i,
                f"=COUNTIF(records!I:I,{chr(65+i)}4)",
                num,
                int((f["records"].decision == label).sum()),
            )
        cover.set_row(4, 30)
        for j, k in enumerate(["raw", "clean"]):
            cover.write(3, j + 5, ["Raw score", "Clean score"][j], head)
            col = "FG"[j]
            cover.write_formula(
                4, j + 5, f"=AVERAGE(scores!{col}2:{col}8)", pct, f["scores"][k].mean()
            )
        chart = book.add_chart({"type": "bar"})
        for col, color, name in [("F", "#A6BCD0", "Raw"), ("G", teal, "Normalized")]:
            chart.add_series(
                {
                    "name": name,
                    "categories": "=scores!$A$2:$A$8",
                    "values": f"=scores!${col}$2:${col}$8",
                    "fill": {"color": color},
                    "border": {"none": True},
                }
            )
        chart.set_x_axis({"num_format": "0%", "min": 0, "max": 1})
        chart.set_title({"name": "Checks passed by dimension"})
        chart.set_size({"width": 765, "height": 345})
        cover.insert_chart("A7", chart)
        for i, s in enumerate(
            [
                "Start in queue. Filter first_owner, then use source to find every exception and original value.",
                "Release only cleared rows. Review delays and outliers. Hold errors. Suppress identical repeats.",
                "Scores average seven pass rates before exclusions. Accuracy covers linked order IDs only.",
                "Snapshot from field.csv and office.xlsx. Rebuild in Python after correcting source systems.",
            ]
        ):
            cover.merge_range(25 + i, 0, 25 + i, 7, s)
        cover.fit_to_pages(1, 1)
        cover.set_landscape()


def brief(path, f):
    pdf = Canvas(str(path), pagesize=(612, 792))
    pdf.setTitle("Maintenance reporting | Release decision")

    def box(x, y, w, h, color):
        pdf.setFillColor(HexColor(color))
        pdf.rect(x, 792 - y - h, w, h, fill=1, stroke=0)

    def label(x, y, t, size=11, color="#14314A", bold=False):
        pdf.setFillColor(HexColor(color))
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        pdf.drawString(x, 792 - y, t)

    def para(y, t):
        for i, line in enumerate(simpleSplit(t, "Helvetica", 11, 515)):
            label(44, y + i * 16, line)

    box(0, 0, 612, 145, "#103146")
    label(
        44,
        40,
        "INFORMATION MANAGEMENT     /     SYNTHETIC PILOT     •     JUL–NOV 2026",
        10,
        "#8DE0CC",
        True,
    )
    label(44, 85, "Maintenance reporting decision", 28, "#FFFFFF", True)
    n = len(f["records"])
    cnt = f["records"].decision.value_counts()
    label(
        44,
        118,
        f"Release {len(f['released']):,} of {n:,} submissions. Route {len(f['queue']):,} for follow-up.",
        14,
        "#FFFFFF",
    )
    for i, k in enumerate(["Release", "Hold", "Review", "Suppress"]):
        x = 44 + i * 133
        box(x, 166, 122, 65, "#E9F4F1")
        label(x + 10, 187, k, 10, "#006D64", True)
        label(x + 10, 215, f"{cnt.get(k,0):,}", 21, bold=True)
    label(44, 269, "Where the handoff breaks down", 16, bold=True)
    for i, row in f["handoffs"].iterrows():
        y = 299 + i * 29
        label(44, y, row.channel, 11, bold=True)
        box(145, y - 9, 200, 10, "#E7EDF0")
        box(145, y - 9, row.late_pct * 2, 10, "#008578")
        label(
            360, y, f"{row.delayed} of {row.submissions:,} late  ({row.late_pct:.2f}%)"
        )
    para(
        356,
        "Rates exclude repeated copies and retain disputed versions. Start with the higher-rate channel. Check upload timing at handover and track the same measure next cycle. The simulator sets different delay probabilities by design.",
    )
    label(44, 430, "What formatting fixed", 16, bold=True)
    s = f["scores"]
    para(
        455,
        f"{len(f['audit']):,} logged edits moved the mean check score from {s.raw.mean():.2%} to {s.clean.mean():.2%}. All submissions remain in the assessment. Asset accuracy uses only linked orders. Formatting can reveal more duplicate keys. It cannot resolve contradictory tickets.",
    )
    label(44, 531, "Controls before release", 16, bold=True)
    para(
        556,
        f"Send all {int((f['exceptions'].rule=='Conflict').sum())} conflicting rows to planning for version review. Check dispatch assignments against approved records. Keep the original ticket and request a corrected submission before rerunning the checks.",
    )
    para(
        623,
        "A delay or unusual crew-hour value requires review. Neither proves a false entry. Report only the cleared subset and disclose coverage to avoid treating held work as missing activity.",
    )
    box(44, 706, 520, 1, "#B1CBC9")
    label(
        44,
        729,
        "Source  /  Simulated field and office returns, asset register and dispatch ledger",
        10,
    )
    label(
        44,
        751,
        "Abansam Mammarappalli     •     Independent portfolio project     /     No employer data",
        10,
    )
    pdf.save()


def render(stage, f):
    workbook(stage / "quality.xlsx", f)
    brief(stage / "brief.pdf", f)
    payload = {
        k: json.loads(f[k].to_json(orient="records"))
        for k in ["records", "exceptions", "audit", "scores", "handoffs"]
    }
    html = (
        Path("dashboard.html")
        .read_text()
        .replace(
            "__DAYS__", str(json.loads(Path("rules.json").read_text())["max_days"])
        )
        .replace(
            "__DATA__",
            json.dumps(payload, separators=(",", ":")).replace("<", r"\u003c"),
        )
    )
    (stage / "index.html").write_text(html)
