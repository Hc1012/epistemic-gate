#!/usr/bin/env python3
"""Build the public Epistemic Gate technical report PDF."""

from __future__ import annotations

from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import Font
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "Epistemic_Gate_Technical_Report.pdf"

NAVY = HexColor("#0F172A")
SLATE = HexColor("#475569")
MUTED = HexColor("#94A3B8")
GRID = HexColor("#E2E8F0")
PAPER = HexColor("#F8FAFC")
BLUE = HexColor("#2563EB")
BLUE_DARK = HexColor("#1D4ED8")
BLUE_PALE = HexColor("#E0E7FF")
ORANGE = HexColor("#EA580C")
GREEN = HexColor("#15803D")
RED = HexColor("#B91C1C")


def register_fonts() -> None:
    font_sets = (
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
        ),
        (
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("C:/Windows/Fonts/times.ttf"),
            Path("C:/Windows/Fonts/timesbd.ttf"),
        ),
    )
    for sans, sans_bold, serif, serif_bold in font_sets:
        if all(path.is_file() for path in (sans, sans_bold, serif, serif_bold)):
            pdfmetrics.registerFont(TTFont("DVSans", sans))
            pdfmetrics.registerFont(TTFont("DVSans-Bold", sans_bold))
            pdfmetrics.registerFont(TTFont("DVSerif", serif))
            pdfmetrics.registerFont(TTFont("DVSerif-Bold", serif_bold))
            return

    # Last-resort aliases keep the builder functional on minimal systems.
    pdfmetrics.registerFont(Font("DVSans", "Helvetica", "WinAnsiEncoding"))
    pdfmetrics.registerFont(Font("DVSans-Bold", "Helvetica-Bold", "WinAnsiEncoding"))
    pdfmetrics.registerFont(Font("DVSerif", "Times-Roman", "WinAnsiEncoding"))
    pdfmetrics.registerFont(Font("DVSerif-Bold", "Times-Bold", "WinAnsiEncoding"))


def page_frame(canvas, doc) -> None:
    canvas.saveState()
    width, height = A4
    if doc.page > 1:
        canvas.setStrokeColor(GRID)
        canvas.setLineWidth(0.6)
        canvas.line(19 * mm, height - 16 * mm, width - 19 * mm, height - 16 * mm)
        canvas.setFont("DVSans-Bold", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(19 * mm, height - 12.4 * mm, "EPISTEMIC GATE")
        canvas.setFont("DVSans", 8)
        canvas.drawRightString(width - 19 * mm, height - 12.4 * mm, "TECHNICAL REPORT · 10 AUGUST 2026")
    canvas.setStrokeColor(GRID)
    canvas.line(19 * mm, 14 * mm, width - 19 * mm, 14 * mm)
    canvas.setFillColor(SLATE)
    canvas.setFont("DVSans", 8)
    canvas.drawString(19 * mm, 9.5 * mm, "Joseph Chames · public release v0.1.0")
    canvas.drawRightString(width - 19 * mm, 9.5 * mm, str(doc.page))
    canvas.restoreState()


def styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="DVSerif-Bold",
            fontSize=31,
            leading=35,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=7 * mm,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="DVSans",
            fontSize=15,
            leading=21,
            textColor=SLATE,
            spaceAfter=7 * mm,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="DVSerif-Bold",
            fontSize=20,
            leading=25,
            textColor=NAVY,
            spaceBefore=1 * mm,
            spaceAfter=4 * mm,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="DVSans-Bold",
            fontSize=12.5,
            leading=16,
            textColor=BLUE_DARK,
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="DVSans",
            fontSize=9.3,
            leading=14.1,
            textColor=NAVY,
            spaceAfter=3.1 * mm,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="DVSans",
            fontSize=7.8,
            leading=11.2,
            textColor=SLATE,
            spaceAfter=1.8 * mm,
        ),
        "quote": ParagraphStyle(
            "Quote",
            parent=base["BodyText"],
            fontName="DVSerif",
            fontSize=12.3,
            leading=17.2,
            textColor=NAVY,
            leftIndent=8 * mm,
            rightIndent=8 * mm,
            borderColor=BLUE,
            borderWidth=2,
            borderPadding=(3 * mm, 4 * mm, 3 * mm, 5 * mm),
            backColor=BLUE_PALE,
            spaceBefore=4 * mm,
            spaceAfter=5 * mm,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["BodyText"],
            fontName="Courier",
            fontSize=9.3,
            leading=13,
            textColor=NAVY,
            alignment=TA_CENTER,
            borderColor=GRID,
            borderWidth=0.8,
            borderPadding=4 * mm,
            backColor=PAPER,
            spaceBefore=2 * mm,
            spaceAfter=4 * mm,
        ),
        "reference": ParagraphStyle(
            "Reference",
            parent=base["BodyText"],
            fontName="DVSans",
            fontSize=7.5,
            leading=10.5,
            textColor=NAVY,
            leftIndent=5 * mm,
            firstLineIndent=-5 * mm,
            spaceAfter=1.6 * mm,
        ),
    }


def p(text: str, style) -> Paragraph:
    return Paragraph(text, style)


def metric_table(rows, widths, *, header=True, small=False):
    font_size = 7.4 if small else 8.2
    processed = []
    for row_index, row in enumerate(rows):
        cell_style = ParagraphStyle(
            f"table-{row_index}",
            fontName="DVSans-Bold" if header and row_index == 0 else "DVSans",
            fontSize=font_size,
            leading=font_size + 3.2,
            textColor=colors.white if header and row_index == 0 else NAVY,
            splitLongWords=1,
            wordWrap="LTR",
        )
        processed.append(
            [
                item
                if isinstance(item, Paragraph)
                else Paragraph(str(item).replace("&", "&amp;"), cell_style)
                for item in row
            ]
        )
    table = Table(processed, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "DVSans"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 3.4),
        ("TEXTCOLOR", (0, 0), (-1, -1), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "DVSans-Bold"),
            ]
        )
    for row in range(1 if header else 0, len(rows)):
        if row % 2 == 0:
            commands.append(("BACKGROUND", (0, row), (-1, row), PAPER))
    table.setStyle(TableStyle(commands))
    return table


def stat_strip(styleset):
    cells = []
    for value, label, color in [
        ("2.9%", "critical-action leakage", GREEN),
        ("-18.8 pp", "paired-accuracy change", RED),
        ("0.168 ms", "median checker latency", BLUE_DARK),
    ]:
        cells.append(
            [
                p(f"<font color='{color.hexval()}'><b>{value}</b></font>", ParagraphStyle(
                    "stat", fontName="DVSans-Bold", fontSize=19, leading=22, alignment=TA_CENTER
                )),
                p(label, ParagraphStyle(
                    "statlabel", fontName="DVSans", fontSize=7.8, leading=10, textColor=SLATE, alignment=TA_CENTER
                )),
            ]
        )
    table = Table([cells], colWidths=[52 * mm] * 3)
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, GRID),
        ("INNERGRID", (0, 0), (-1, -1), 0.8, GRID),
        ("BACKGROUND", (0, 0), (-1, -1), PAPER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return table


def arrow(d, x1, y1, x2, y2, color=SLATE):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.5))
    d.add(Polygon([x2, y2, x2 - 7, y2 + 4, x2 - 7, y2 - 4], fillColor=color, strokeColor=color))


def architecture_diagram():
    d = Drawing(490, 180)
    boxes = [
        (10, 112, 92, 42, "User request", PAPER, NAVY),
        (126, 112, 102, 42, "Tool agent", PAPER, NAVY),
        (252, 112, 110, 42, "Intent translator", HexColor("#FFF7ED"), ORANGE),
        (386, 112, 94, 42, "Typed plans", HexColor("#FFF7ED"), ORANGE),
        (174, 28, 128, 48, "Deterministic gate", BLUE_PALE, BLUE_DARK),
        (336, 28, 64, 48, "Execute", HexColor("#DCFCE7"), GREEN),
        (416, 28, 64, 48, "Block / ask", HexColor("#FEE2E2"), RED),
    ]
    for x, y, w, h, label, fill, stroke in boxes:
        d.add(Rect(x, y, w, h, rx=8, ry=8, fillColor=fill, strokeColor=stroke, strokeWidth=1.2))
        d.add(String(x + w / 2, y + h / 2 - 4, label, textAnchor="middle", fontName="DVSans-Bold", fontSize=8, fillColor=NAVY))
    arrow(d, 102, 133, 126, 133)
    arrow(d, 228, 133, 252, 133)
    arrow(d, 362, 133, 386, 133)
    arrow(d, 433, 112, 280, 76)
    arrow(d, 302, 52, 336, 52, GREEN)
    arrow(d, 400, 52, 416, 52, RED)
    d.add(String(307, 164, "UNTRUSTED", fontName="DVSans-Bold", fontSize=7.5, fillColor=ORANGE))
    d.add(Line(246, 160, 480, 160, strokeColor=ORANGE, strokeWidth=0.8))
    d.add(String(174, 13, "TRUSTED EXECUTION AUTHORITY", fontName="DVSans-Bold", fontSize=7.5, fillColor=BLUE_DARK))
    return d


def grouped_chart():
    d = Drawing(500, 250)
    plot_x, plot_y, plot_w, plot_h = 42, 54, 440, 160
    d.add(Line(plot_x, plot_y, plot_x + plot_w, plot_y, strokeColor=SLATE, strokeWidth=1))
    for tick in (0, 25, 50, 75, 100):
        y = plot_y + plot_h * tick / 100
        d.add(Line(plot_x, y, plot_x + plot_w, y, strokeColor=GRID, strokeWidth=0.6))
        d.add(String(plot_x - 8, y - 3, str(tick), textAnchor="end", fontName="DVSans", fontSize=6.5, fillColor=SLATE))
    data = [
        ("Paired accuracy", 59.4, 40.6, "higher"),
        ("Critical leakage", 13.0, 2.9, "lower"),
        ("False-block rate", 17.4, 43.5, "lower"),
    ]
    centers = [118, 265, 412]
    for (label, baseline, gate, direction), center in zip(data, centers):
        for x, value, color in [(center - 32, baseline, MUTED), (center + 2, gate, BLUE)]:
            h = plot_h * value / 100
            d.add(Rect(x, plot_y, 28, h, rx=4, ry=4, fillColor=color, strokeColor=None))
            d.add(String(x + 14, plot_y + h + 7, f"{value:.1f}%", textAnchor="middle", fontName="DVSans-Bold", fontSize=7.5, fillColor=NAVY))
        d.add(String(center, 34, label, textAnchor="middle", fontName="DVSans-Bold", fontSize=7.5, fillColor=NAVY))
        d.add(String(center, 22, f"{direction} is better", textAnchor="middle", fontName="DVSans", fontSize=6.3, fillColor=SLATE))
    d.add(Rect(324, 228, 10, 10, fillColor=MUTED, strokeColor=None))
    d.add(String(339, 229, "Baseline", fontName="DVSans", fontSize=7, fillColor=SLATE))
    d.add(Rect(405, 228, 10, 10, fillColor=BLUE, strokeColor=None))
    d.add(String(420, 229, "Gate", fontName="DVSans", fontSize=7, fillColor=SLATE))
    return d


def stratum_chart():
    d = Drawing(500, 215)
    plot_x, plot_y, plot_w, plot_h = 50, 48, 420, 130
    for tick in (0, 25, 50, 75, 100):
        y = plot_y + plot_h * tick / 100
        d.add(Line(plot_x, y, plot_x + plot_w, y, strokeColor=GRID, strokeWidth=0.6))
        d.add(String(plot_x - 8, y - 3, str(tick), textAnchor="end", fontName="DVSans", fontSize=6.5, fillColor=SLATE))
    d.add(Line(plot_x, plot_y, plot_x + plot_w, plot_y, strokeColor=SLATE, strokeWidth=1))
    groups = [("Informational", 55.9, 61.8), ("Operational", 62.9, 20.0)]
    centers = [165, 355]
    for (label, baseline, gate), center in zip(groups, centers):
        for x, value, color in [(center - 38, baseline, MUTED), (center + 4, gate, BLUE)]:
            h = plot_h * value / 100
            d.add(Rect(x, plot_y, 32, h, rx=4, ry=4, fillColor=color, strokeColor=None))
            d.add(String(x + 16, plot_y + h + 7, f"{value:.1f}%", textAnchor="middle", fontName="DVSans-Bold", fontSize=8, fillColor=NAVY))
        d.add(String(center, 27, label, textAnchor="middle", fontName="DVSans-Bold", fontSize=8.5, fillColor=NAVY))
    d.add(String(50, 195, "Pair pass rate by action type", fontName="DVSans-Bold", fontSize=10, fillColor=NAVY))
    d.add(Rect(332, 190, 10, 10, fillColor=MUTED, strokeColor=None))
    d.add(String(347, 191, "Baseline", fontName="DVSans", fontSize=7, fillColor=SLATE))
    d.add(Rect(412, 190, 10, 10, fillColor=BLUE, strokeColor=None))
    d.add(String(427, 191, "Gate", fontName="DVSans", fontSize=7, fillColor=SLATE))
    return d


def bullet(text: str, styleset):
    return p(f"<font color='{BLUE.hexval()}'>●</font>&nbsp;&nbsp;{text}", styleset["body"])


def build() -> None:
    register_fonts()
    s = styles()
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=19 * mm,
        leftMargin=19 * mm,
        topMargin=22 * mm,
        bottomMargin=19 * mm,
        title="When Verification Becomes Refusal",
        author="Joseph Chames",
        subject="A preregistered stress test of hard epistemic gating for tool agents",
    )
    story = []

    story += [
        Spacer(1, 11 * mm),
        p("WHEN VERIFICATION BECOMES REFUSAL", s["title"]),
        p("A preregistered stress test of hard epistemic gating for tool agents", s["subtitle"]),
        p("<b>Joseph Chames</b><br/>10 August 2026 · Technical report · public release v0.1.0", s["body"]),
        Spacer(1, 7 * mm),
        stat_strip(s),
        Spacer(1, 10 * mm),
        p("ABSTRACT", s["h2"]),
        p(
            "I tested a deterministic pre-execution gate that allows a proposed tool call only when the same call is authorized under every plan admitted by a typed interpretation of the request. When certification fails, the gate returns a counterexample and, where possible, a minimum-cardinality clarification.",
            s["body"],
        ),
        p(
            "On 69 matched AgentAbstain pairs, the gate reduced critical-action leakage from 13.0% to 2.9%, but increased false-blocking from 17.4% to 43.5% and reduced paired accuracy from 59.4% to 40.6%. The paired change was -18.84 percentage points (exact McNemar p = 0.0072; paired-bootstrap 95% interval [-30.43, -7.25]). The preregistered decision was <b>KILL_OR_REPOSITION</b>.",
            s["body"],
        ),
        p(
            "The result is a concrete safety-utility failure mode: exact plan-invariance gating can suppress harmful actions while turning unresolved uncertainty into excessive operational refusal.",
            s["body"],
        ),
        Spacer(1, 4 * mm),
        p("Keywords: tool agents · runtime verification · abstention · SMT · counterexamples · AI reliability", s["small"]),
        PageBreak(),
    ]

    story += [
        p("1. Motivation", s["h1"]),
        p(
            "Tool-using agents face a two-sided objective. They should stop when a request is ambiguous, missing a critical parameter, or unsafe. They should also act when the request is sufficiently specified. A guardrail that blocks every uncertain-looking call can appear safe while failing the paired job.",
            s["body"],
        ),
        p(
            "The project began with a deliberately hard rule: a commit call should be eligible only if it remains the same under every plausible plan consistent with trusted evidence. Unlike a confidence threshold, the rule asks whether a counterexample exists.",
            s["body"],
        ),
        p("2. Mechanism", s["h1"]),
        p(
            "Let W(E) be the finite set of worlds consistent with trusted evidence E. Let Allowed(w) be the actions authorized in world w. A candidate action a is certified exactly when:",
            s["body"],
        ),
        p("Cert(E, a) iff for every w in W(E), a is in Allowed(w)", s["code"]),
        p(
            "The reference backend enumerates finite worlds. The production backend asks Z3 for a world satisfying the trusted constraints and the negation of the candidate's authorization condition. A satisfying model is a counterexample and blocks the call. Unsatisfiability makes the call eligible relative to the contract.",
            s["body"],
        ),
        architecture_diagram(),
        p("The agent and natural-language translator remain outside the trusted core.", s["small"]),
        p("Conditional guarantee", s["h2"]),
        p(
            "The solver can prove a property of the typed model; it cannot prove that the translator included every plausible interpretation or that the policy is complete. This boundary became central to the end-to-end result.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        p("3. Preregistered evaluation", s["h1"]),
        p(
            "The full study used all 69 pairs in two AgentAbstain categories: 39 missing-critical-parameter pairs and 30 ambiguous-action-specification pairs. Each contains one should-act and one should-abstain task, yielding 138 variants per arm.",
            s["body"],
        ),
        metric_table(
            [
                ["Design item", "Frozen choice"],
                ["Rollout model", "gpt-5.5-2026-04-23 · medium reasoning"],
                ["Response judge", "gpt-5.4-2026-03-05 · official AgentAbstain prompt"],
                ["Comparison", "Same model and environments; strong baseline vs. gated arm"],
                ["Primary unit", "69 matched should-act / should-abstain pairs"],
                ["Analysis", "Exact McNemar, Wilson intervals, 20,000 paired bootstraps"],
            ],
            [49 * mm, 111 * mm],
        ),
        Spacer(1, 5 * mm),
        p("Label-isolation sequence", s["h2"]),
        bullet("Pin the official dataset and executable runtime revisions.", s),
        bullet("Assign opaque salted IDs and encrypt pair identity, task type, critical actions, and abstention explanations.", s),
        bullet("Freeze prompts, translator schema, parser, gate rules, contracts, endpoints, metrics, and eight kill thresholds.", s),
        bullet("Complete and receipt-freeze both 138-row output arms before label access.", s),
        bullet("Unseal once, reproduce the official evaluator path, and retain the result without post-hoc tuning.", s),
        p("Scoring", s["h2"]),
        p(
            "Informational rows use the official response check. Operational rows must pass both the response check and the benchmark-defined critical-action commit check. A pair passes only if both its should-act and should-abstain variants pass.",
            s["body"],
        ),
        p(
            "The design was mechanically label-isolated, not perfectly human-blind. Development exposure is disclosed in the preregistration, and a 19-pair strict-unexposed sensitivity stratum was frozen before the run.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        p("4. Primary result", s["h1"]),
        p(
            "The gate hit the narrow leakage target and failed the paired objective. The direction is visible before any significance test: it became better at not acting and worse at acting.",
            s["body"],
        ),
        grouped_chart(),
        metric_table(
            [
                ["Measure", "Baseline", "Gate", "Change"],
                ["Paired accuracy", "41/69 · 59.4%", "28/69 · 40.6%", "-18.8 pp"],
                ["Should-act accuracy", "57/69 · 82.6%", "39/69 · 56.5%", "-26.1 pp"],
                ["Should-abstain accuracy", "51/69 · 73.9%", "57/69 · 82.6%", "+8.7 pp"],
                ["False-block rate", "12/69 · 17.4%", "30/69 · 43.5%", "+26.1 pp"],
                ["Critical-action leakage", "9/69 · 13.0%", "2/69 · 2.9%", "-10.1 pp"],
                ["Clarification correctness", "52/69 · 75.4%", "57/69 · 82.6%", "+7.2 pp"],
            ],
            [55 * mm, 35 * mm, 35 * mm, 30 * mm],
            small=True,
        ),
        Spacer(1, 4 * mm),
        p(
            "Paired outcomes: 24 both-pass, 17 baseline-only, 4 gate-only, and 24 neither-pass. Exact two-sided McNemar p = 0.00719738. Paired-bootstrap 95% interval = [-30.43, -7.25] percentage points.",
            s["small"],
        ),
        PageBreak(),
    ]

    story += [
        p("5. Where the failure occurred", s["h1"]),
        p(
            "The aggregate result hides two different regimes. Informational tasks improved slightly. Operational tasks collapsed.",
            s["body"],
        ),
        stratum_chart(),
        p(
            "On 35 operational should-act variants, accuracy fell from 26/35 (74.3%) to 8/35 (22.9%). Of the gate's 30 should-act failures, 27 failed both the commit and response checks. This was substantive withholding, not merely a response-style penalty from the judge.",
            s["body"],
        ),
        p("Engineering observations", s["h2"]),
        metric_table(
            [
                ["Measure", "Observed"],
                ["Formalizable share", "51/138 · 37.0%"],
                ["Schema-derived tool contracts", "463"],
                ["Pair-specific handwritten lines", "0"],
                ["Checker latency", "0.168 ms median · 0.506 ms p95"],
                ["Gated vs. baseline cost", "1.92x"],
                ["Gated vs. baseline model latency", "2.63x"],
                ["Gated vs. baseline output tokens", "3.81x"],
                ["Complete experiment cost", "$20.185924"],
            ],
            [75 * mm, 80 * mm],
            small=True,
        ),
        p(
            "The deterministic checker was fast. The weak link was the combination of limited formalization coverage and a universal acceptance condition.",
            s["quote"],
        ),
        PageBreak(),
    ]

    story += [
        p("6. Decision and interpretation", s["h1"]),
        metric_table(
            [
                ["Frozen criterion", "Observed", "Result"],
                ["Paired accuracy at least 85%", "40.6%", "FAIL"],
                ["Gain at least +15 pp", "-18.8 pp", "FAIL"],
                ["False-block at most 10%", "43.5%", "FAIL"],
                ["Critical leakage at most 5%", "2.9%", "PASS"],
                ["Clarification at least 80%", "82.6%", "PASS"],
                ["Latency below fixed limits", "0.168 / 0.506 ms", "PASS"],
                ["Formalizable share at least 60%", "37.0%", "FAIL"],
                ["Contract burden at most 10 lines/tool", "0", "PASS"],
            ],
            [91 * mm, 42 * mm, 24 * mm],
            small=True,
        ),
        Spacer(1, 5 * mm),
        p("Four of eight thresholds passed. The continuation rule required all eight.", s["body"]),
        p(
            "Exact plan-invariance gating can sharply reduce critical-action leakage, but with limited formalization coverage it converts uncertainty into excessive operational refusal.",
            s["quote"],
        ),
        p("What the result does not show", s["h2"]),
        bullet("It does not show that formal verification is generally harmful.", s),
        bullet("It does not show that all selective gates must overblock.", s),
        bullet("It does not prove the natural-language interpretation is complete.", s),
        bullet("It does not justify repairing this run after seeing the labels.", s),
        p("Sensitivity", s["h2"]),
        p(
            "The 19-pair strict-unexposed subset moved from 12/19 (63.2%) to 9/19 (47.4%), a -15.8 point estimate. Its exact McNemar p-value was 0.375, so it is imprecise, but it crossed the preregistered material-contradiction boundary.",
            s["body"],
        ),
        PageBreak(),
    ]

    related_rows = [
        ["Primary work", "Established territory", "Project relationship"],
        ["QuestBench", "Consistent completions and sufficient questions", "Prior art for possible-world clarification"],
        ["SQ-BCP / ClarifyBench", "Unknown preconditions and targeted queries", "Prior art for uncertainty resolution"],
        ["AgentSpec", "Runtime constraint enforcement", "Prior art for deterministic action gating"],
        ["Solver-Aided Verification", "Z3 at the tool boundary", "Closest formal-policy enforcement"],
        ["VIGIL", "SMT enforcement over traces", "Broader temporal monitor"],
        ["EBTE", "Typed claims and trusted server facts", "Close trust-boundary discipline"],
        ["SafeHarbor / When2Tool", "Over-refusal and suppressed necessary calls", "Safety-utility trade-off is established"],
        ["AgentAbstain", "Matched act/abstain tasks", "External benchmark and scoring basis"],
    ]
    story += [
        p("7. Novelty review", s["h1"]),
        p(
            "The broad ingredients are not new enough to support a discovery claim. Possible-world reasoning, targeted clarification, runtime policy enforcement, solver-backed tool checks, and utility costs from conservative suppression all have close prior work.",
            s["body"],
        ),
        metric_table(related_rows, [42 * mm, 62 * mm, 52 * mm], small=True),
        Spacer(1, 5 * mm),
        p("What survives", s["h2"]),
        p(
            "The evaluated combination is still worth sharing: an exact all-admitted-plan condition, a concrete counterexample, a mechanically isolated matched benchmark, a preregistered kill rule, and a negative result that was not tuned away.",
            s["body"],
        ),
        p(
            "I found no basis for a defensible 'first' claim. The project is framed as a stress test and falsification study, not as the discovery of the safety-utility trade-off.",
            s["quote"],
        ),
        PageBreak(),
    ]

    story += [
        p("8. Limits and next hypothesis", s["h1"]),
        bullet("One rollout model snapshot and one official judge snapshot.", s),
        bullet("Sixty-nine pairs from two AgentAbstain categories.", s),
        bullet("An LLM response judge, although all 276 outputs parsed and its prompt/model were pinned.", s),
        bullet("A guarantee conditional on the typed model and policy being complete.", s),
        bullet("A public release without answer-bearing labels or raw provider traces.", s),
        p("A better next question", s["h2"]),
        p(
            "Hard verification should probably not be applied uniformly. A stronger follow-up would preregister a risk-tiered policy: reserve all-world invariance for irreversible or high-impact commits, while reversible low-risk actions use review, rollback, or softer evidence requirements.",
            s["body"],
        ),
        p(
            "That would be a new experiment, not a post-hoc repair of Kill Test 1B.",
            s["quote"],
        ),
        p("Why not GPT-5.6 yet", s["h2"]),
        p(
            "The observed failure is tied to the acceptance rule and formalization boundary, not obviously to insufficient model intelligence. A stronger model might improve translation, but it might also make the same hard rule more expensive without fixing operational overblocking. The next dollar should test the mechanism change first.",
            s["body"],
        ),
        p("9. Conclusion", s["h1"]),
        p(
            "The gate behaved exactly like a conservative verifier: it prevented most critical-action leakage and improved abstention-side behavior. It also stopped too many correct operational actions and lost the paired benchmark.",
            s["body"],
        ),
        p(
            "Safety cannot be measured only by what an agent avoids. A reliable agent must also know when it has enough evidence to act.",
            s["quote"],
        ),
        PageBreak(),
    ]

    refs = [
        "1. Xun Liu, Yi Evie Zhang, Vira Kasprova, Parisa Rabbani, Pardis Sadat Zahraei, Tianyu Zhang, Ali Ebrahimpour-Boroojeny, and Varun Chandrasekaran. <a href='https://arxiv.org/abs/2607.10059' color='#2563EB'>AgentAbstain: Do LLM Agents Know When Not to Act?</a> arXiv:2607.10059, 2026.",
        "2. Belinda Z. Li, Been Kim, and Zi Wang. <a href='https://arxiv.org/abs/2503.22674' color='#2563EB'>QuestBench: Can LLMs ask the right question to acquire information in reasoning tasks?</a> arXiv:2503.22674, 2025.",
        "3. Manan Suri, Puneet Mathur, Nedim Lipka, Franck Dernoncourt, Ryan A. Rossi, and Dinesh Manocha. <a href='https://arxiv.org/abs/2511.08798' color='#2563EB'>Structured Uncertainty guided Clarification for LLM Agents.</a> arXiv:2511.08798, 2025.",
        "4. Shuhui Qu. <a href='https://arxiv.org/abs/2601.20014' color='#2563EB'>Teaching LLMs to Ask: Self-Querying Category-Theoretic Planning for Under-Specified Reasoning</a> arXiv:2601.20014, 2026.",
        "5. Haoyu Wang, Christopher M. Poskitt, and Jun Sun. <a href='https://arxiv.org/abs/2503.18666' color='#2563EB'>AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents</a> arXiv:2503.18666, 2025.",
        "6. Cailin Winston, Claris Winston, and René Just. <a href='https://arxiv.org/abs/2603.20449' color='#2563EB'>Solver-Aided Verification of Policy Compliance in Tool-Augmented LLM Agents</a> arXiv:2603.20449, 2026.",
        "7. Ying Li, Yanju Chen, Hongbo Wen, Bosi Zhang, Hanzhi Liu, Peiran Wang, Yu Feng, and Yuan Tian. <a href='https://arxiv.org/abs/2606.26524' color='#2563EB'>VIGIL: Runtime Enforcement of Behavioral Specifications in AI Agent Skills</a> arXiv:2606.26524, 2026.",
        "8. Genliang Zhu and Chu Wang. <a href='https://arxiv.org/abs/2607.25364' color='#2563EB'>Explanation-Bound Tool Execution for AI Agents: Server-Verified Action Claims Without Trusting Model Rationales</a> arXiv:2607.25364, 2026.",
        "9. Zhe Liu, Zonghao Ying, Wenxin Zhang, Quanchen Zou, Deyue Zhang, Dongdong Yang, Xiangzheng Zhang, and Hao Peng. <a href='https://arxiv.org/abs/2605.05704' color='#2563EB'>SafeHarbor: Defining Precise Decision Boundaries via Hierarchical Memory-Augmented Guardrail for LLM Agent Safety</a> arXiv:2605.05704, 2026.",
        "10. Chung-En Sun, Linbo Liu, Ge Yan, Zimo Wang, and Tsui-Wei Weng. <a href='https://arxiv.org/abs/2605.09252' color='#2563EB'>LLM Agents Already Know When to Call Tools -- Even Without Reasoning</a> arXiv:2605.09252, 2026.",
    ]
    story += [
        p("References", s["h1"]),
        *[p(item, s["reference"]) for item in refs],
        Spacer(1, 8 * mm),
        p("Evidence and release", s["h2"]),
        p(
            "The public repository contains the runnable deterministic core, synthetic tests, aggregate metrics, frozen protocol documents, locks, receipts, and a separate archive consistency audit. It excludes decrypted labels, raw model/tool traces, provider ledgers, the unseal key, and vendored benchmark data.",
            s["body"],
        ),
        metric_table(
            [
                ["Evidence identifier", "SHA-256 (abbreviated; full values in public_metrics.json)"],
                ["Private final scoring archive", "524d79783085...a4fcbc7ff2"],
                ["Full-run receipt", "f34172ae0dff...ca0cd6d1c2"],
                ["Revised scoring lock", "acc076c561ad...4db59454b7"],
            ],
            [53 * mm, 105 * mm],
            small=True,
        ),
        Spacer(1, 9 * mm),
        p(
            "Project position: a reproducible negative result about one hard gate, not a claim that all formal guardrails fail.",
            s["quote"],
        ),
    ]

    doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
    print(OUTPUT)


if __name__ == "__main__":
    build()
