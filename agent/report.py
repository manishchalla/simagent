"""
SimAgent — Phase 7: Professional PDF Report Generator
Generates a complete engineering design report from simulation results.

Uses reportlab (free, no API needed).
2026 | Free | No APIs | Python 3.11 compatible
"""

import io
import os
import sys
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent.compliance import run_compliance_check


# ── Colour palette (matches UI) ────────────────────────────────────────────────
C_BG      = colors.HexColor("#0a0a14")
C_SURFACE = colors.HexColor("#12121f")
C_TEXT    = colors.HexColor("#e2e8f8")
C_DIM     = colors.HexColor("#8890a8")
C_MECH    = colors.HexColor("#f97316")
C_CIVIL   = colors.HexColor("#22c55e")
C_ELEC    = colors.HexColor("#3b82f6")
C_AGNT    = colors.HexColor("#a855f7")
C_GOOD    = colors.HexColor("#22c55e")
C_WARN    = colors.HexColor("#f59e0b")
C_FAIL    = colors.HexColor("#ef4444")
C_WHITE   = colors.white
C_LTGRAY  = colors.HexColor("#1a1a2e")
C_BORDER  = colors.HexColor("#252540")

DOMAIN_COLORS = {
    "Mechanical": C_MECH,
    "Civil":      C_CIVIL,
    "Electrical": C_ELEC,
}


# ── Style definitions ──────────────────────────────────────────────────────────
def _styles():
    base = getSampleStyleSheet()

    title = ParagraphStyle(
        "SimTitle",
        parent=base["Normal"],
        fontSize=26,
        fontName="Helvetica-Bold",
        textColor=C_WHITE,
        spaceAfter=4,
        leading=30,
    )
    subtitle = ParagraphStyle(
        "SimSubtitle",
        parent=base["Normal"],
        fontSize=11,
        fontName="Helvetica",
        textColor=C_DIM,
        spaceAfter=2,
    )
    section = ParagraphStyle(
        "SimSection",
        parent=base["Normal"],
        fontSize=9,
        fontName="Helvetica-Bold",
        textColor=C_DIM,
        spaceBefore=14,
        spaceAfter=6,
        leading=12,
        borderPadding=(0, 0, 4, 0),
    )
    body = ParagraphStyle(
        "SimBody",
        parent=base["Normal"],
        fontSize=10,
        fontName="Helvetica",
        textColor=C_TEXT,
        spaceAfter=4,
        leading=14,
    )
    kpi_label = ParagraphStyle(
        "SimKPILabel",
        parent=base["Normal"],
        fontSize=8,
        fontName="Helvetica-Bold",
        textColor=C_DIM,
        leading=10,
    )
    kpi_value = ParagraphStyle(
        "SimKPIValue",
        parent=base["Normal"],
        fontSize=18,
        fontName="Helvetica-Bold",
        textColor=C_WHITE,
        leading=22,
    )
    mono = ParagraphStyle(
        "SimMono",
        parent=base["Normal"],
        fontSize=9,
        fontName="Courier",
        textColor=C_TEXT,
        leading=13,
    )
    small = ParagraphStyle(
        "SimSmall",
        parent=base["Normal"],
        fontSize=8,
        fontName="Helvetica",
        textColor=C_DIM,
        leading=11,
    )
    return {
        "title":    title,
        "subtitle": subtitle,
        "section":  section,
        "body":     body,
        "kpi_lbl":  kpi_label,
        "kpi_val":  kpi_value,
        "mono":     mono,
        "small":    small,
    }


# ── Table helpers ──────────────────────────────────────────────────────────────
def _kv_table(rows, domain_color, styles):
    """Two-column key-value table for input/result display."""
    data = []
    for k, v in rows:
        data.append([
            Paragraph(str(k), styles["kpi_lbl"]),
            Paragraph(str(v), styles["mono"]),
        ])

    t = Table(data, colWidths=[65*mm, 95*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, -1), C_SURFACE),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [C_SURFACE, C_LTGRAY]),
        ("TEXTCOLOR",   (0, 0), (-1, -1), C_TEXT),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("GRID",        (0, 0), (-1, -1), 0.3, C_BORDER),
        ("ROUNDEDCORNERS", [4]),
    ]))
    return t


def _compliance_table(report, styles):
    """Compliance checks table with color-coded status."""
    header = [
        Paragraph("Standard / Clause", styles["kpi_lbl"]),
        Paragraph("Rule", styles["kpi_lbl"]),
        Paragraph("Got", styles["kpi_lbl"]),
        Paragraph("Required", styles["kpi_lbl"]),
        Paragraph("Status", styles["kpi_lbl"]),
    ]
    data = [header]
    row_colors = []

    for c in report.checks:
        if c.status == "PASS":
            sc = C_GOOD
            bg = colors.HexColor("#061a0c")
        elif c.status == "WARN":
            sc = C_WARN
            bg = colors.HexColor("#1a1006")
        else:
            sc = C_FAIL
            bg = colors.HexColor("#1a0606")

        row_colors.append(bg)
        data.append([
            Paragraph(c.code, styles["small"]),
            Paragraph(c.rule[:60] + ("..." if len(c.rule) > 60 else ""), styles["small"]),
            Paragraph(c.actual, styles["mono"]),
            Paragraph(c.required, styles["small"]),
            Paragraph(c.status, ParagraphStyle(
                "status", parent=styles["small"],
                textColor=sc, fontName="Helvetica-Bold",
            )),
        ])

    t = Table(data, colWidths=[38*mm, 55*mm, 32*mm, 30*mm, 15*mm])
    style_cmds = [
        ("BACKGROUND",    (0, 0), (-1, 0),  C_LTGRAY),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_DIM),
        ("FONTSIZE",      (0, 0), (-1, -1), 8),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ("GRID",          (0, 0), (-1, -1), 0.3, C_BORDER),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]
    for i, bg in enumerate(row_colors):
        style_cmds.append(("BACKGROUND", (0, i+1), (-1, i+1), bg))

    t.setStyle(TableStyle(style_cmds))
    return t


def _section_bar(title, color, styles):
    """Colored section header bar."""
    t = Table(
        [[Paragraph(title.upper(), ParagraphStyle(
            "secbar", parent=styles["section"],
            textColor=color, fontSize=9,
            fontName="Helvetica-Bold", spaceBefore=0, spaceAfter=0,
        ))]],
        colWidths=[170*mm],
    )
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#0d0d1a")),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, color),
    ]))
    return t


def _kpi_row(kpis, styles):
    """
    kpis: list of (label, value, unit) — max 4 per row.
    Returns a Table with KPI cards side by side.
    """
    n = min(len(kpis), 4)
    w = 170 / n
    data = []
    labels_row = []
    values_row = []
    units_row  = []
    for label, value, unit in kpis[:n]:
        labels_row.append(Paragraph(label, styles["kpi_lbl"]))
        values_row.append(Paragraph(str(value), styles["kpi_val"]))
        units_row.append(Paragraph(unit, styles["small"]))
    data = [labels_row, values_row, units_row]

    t = Table(data, colWidths=[w*mm]*n)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_SURFACE),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("GRID",          (0, 0), (-1, -1), 0.3, C_BORDER),
        ("ALIGN",         (0, 0), (-1, -1), "LEFT"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN REPORT BUILDER
# ══════════════════════════════════════════════════════════════════════════════

def generate_report(result: dict, extra_results: list = None) -> bytes:
    """
    Generate a PDF report for one or more simulation results.
    Returns PDF as bytes (for Streamlit download button).

    result       : primary simulation result dict
    extra_results: optional list of additional result dicts (comparison)
    """
    styles = _styles()
    buf    = io.BytesIO()
    now    = datetime.now().strftime("%Y-%m-%d %H:%M")

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20*mm,
        rightMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm,
        title="SimAgent Engineering Report",
        author="SimAgent 2026",
    )

    story = []
    domain      = result.get("domain", "Engineering")
    simulation  = result.get("simulation", "Analysis")
    domain_col  = DOMAIN_COLORS.get(domain, C_AGNT)

    # ── Cover header ──────────────────────────────────────────────────────────
    header_data = [[
        Paragraph("⚙️ SimAgent", styles["title"]),
        Paragraph("Engineering Design Report\n" + now, ParagraphStyle(
            "hdr_right", parent=styles["subtitle"],
            alignment=TA_RIGHT, textColor=C_DIM,
        )),
    ]]
    header_t = Table(header_data, colWidths=[100*mm, 70*mm])
    header_t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_BG),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
    ]))
    story.append(header_t)

    # Domain badge
    badge_data = [[Paragraph(
        domain + "  Engineering  —  " + simulation,
        ParagraphStyle("badge", parent=styles["small"],
                       textColor=domain_col, fontName="Helvetica-Bold",
                       fontSize=9),
    )]]
    badge_t = Table(badge_data, colWidths=[170*mm])
    badge_t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#0d0d1a")),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW",     (0, 0), (-1, -1), 2, domain_col),
    ]))
    story.append(badge_t)
    story.append(Spacer(1, 8*mm))

    # ── Overall status ─────────────────────────────────────────────────────────
    report = run_compliance_check(result)
    sf     = result.get("safety_factor", "—")
    rat    = result.get("rating", {})

    status_color = C_GOOD if not report.failures else (C_WARN if not report.failures else C_FAIL)
    if report.failures:
        status_color = C_FAIL
    elif report.warnings:
        status_color = C_WARN

    status_data = [[
        Paragraph(report.overall_icon + "  " + report.overall,
                  ParagraphStyle("ovrl", parent=styles["body"],
                                 textColor=status_color, fontName="Helvetica-Bold",
                                 fontSize=13)),
        Paragraph(
            str(len(report.passed)) + " passed   " +
            str(len(report.warnings)) + " warnings   " +
            str(len(report.failures)) + " failed",
            ParagraphStyle("ovrl_r", parent=styles["small"], alignment=TA_RIGHT),
        ),
    ]]
    status_t = Table(status_data, colWidths=[100*mm, 70*mm])
    status_t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#0d0d1a")),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
        ("LINEAFTER",     (0, 0), (0, -1),  0.5, C_BORDER),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(status_t)
    story.append(Spacer(1, 6*mm))

    # ── Design inputs ──────────────────────────────────────────────────────────
    story.append(_section_bar("1. Design Inputs", domain_col, styles))
    story.append(Spacer(1, 3*mm))

    inp  = result.get("inputs", {})
    rows = [(k.replace("_", " ").title(), str(v)) for k, v in inp.items()]
    if rows:
        story.append(_kv_table(rows, domain_col, styles))
    story.append(Spacer(1, 5*mm))

    # ── Key results as KPI cards ───────────────────────────────────────────────
    story.append(_section_bar("2. Key Results", domain_col, styles))
    story.append(Spacer(1, 3*mm))

    kpis = _extract_kpis(result)
    if kpis:
        # Split into rows of 4
        for i in range(0, len(kpis), 4):
            chunk = kpis[i:i+4]
            story.append(_kpi_row(chunk, styles))
            story.append(Spacer(1, 2*mm))
    story.append(Spacer(1, 3*mm))

    # ── Full results table ─────────────────────────────────────────────────────
    story.append(_section_bar("3. Detailed Results", domain_col, styles))
    story.append(Spacer(1, 3*mm))

    detail_rows = _extract_detail_rows(result)
    if detail_rows:
        story.append(_kv_table(detail_rows, domain_col, styles))
    story.append(Spacer(1, 5*mm))

    # ── Compliance checks ──────────────────────────────────────────────────────
    story.append(_section_bar("4. Code Compliance", domain_col, styles))
    story.append(Spacer(1, 3*mm))
    story.append(KeepTogether([_compliance_table(report, styles)]))
    story.append(Spacer(1, 5*mm))

    # Failures — fix recommendations
    if report.failures:
        story.append(_section_bar("5. Required Actions (Failures)", C_FAIL, styles))
        story.append(Spacer(1, 3*mm))
        for c in report.failures:
            story.append(Paragraph(
                "❌  " + c.code + " — " + c.rule,
                ParagraphStyle("fail_hdr", parent=styles["body"],
                               textColor=C_FAIL, fontName="Helvetica-Bold"),
            ))
            story.append(Paragraph(
                "   Got: " + c.actual + "  |  Required: " + c.required,
                styles["mono"],
            ))
            story.append(Paragraph(
                "   Fix: " + c.fix,
                ParagraphStyle("fix", parent=styles["small"], textColor=C_WARN),
            ))
            story.append(Spacer(1, 3*mm))

    if report.warnings:
        section_n = "6" if report.failures else "5"
        story.append(_section_bar(section_n + ". Warnings", C_WARN, styles))
        story.append(Spacer(1, 3*mm))
        for c in report.warnings:
            story.append(Paragraph(
                "⚠️  " + c.code + " — " + c.rule,
                ParagraphStyle("warn_hdr", parent=styles["body"],
                               textColor=C_WARN, fontName="Helvetica-Bold"),
            ))
            story.append(Paragraph(
                "   Got: " + c.actual + "  |  Required: " + c.required,
                styles["mono"],
            ))
            story.append(Paragraph(
                "   Recommendation: " + c.fix,
                styles["small"],
            ))
            story.append(Spacer(1, 3*mm))

    # ── Comparison section (if multiple results) ───────────────────────────────
    all_results = [result] + (extra_results or [])
    if len(all_results) > 1:
        last_n = str(len([s for s in [report.failures, report.warnings] if s]) + 5)
        story.append(_section_bar(last_n + ". Design Comparison", C_AGNT, styles))
        story.append(Spacer(1, 3*mm))

        cmp_header = [
            Paragraph("Design", styles["kpi_lbl"]),
            Paragraph("Safety Factor", styles["kpi_lbl"]),
            Paragraph("Cost", styles["kpi_lbl"]),
            Paragraph("Mass (kg)", styles["kpi_lbl"]),
            Paragraph("Compliance", styles["kpi_lbl"]),
        ]
        cmp_data = [cmp_header]
        for r in all_results:
            cr   = run_compliance_check(r)
            sf_v = r.get("safety_factor", "—")
            cost = r.get("cost_usd", r.get("cost_per_m_usd", r.get("total_cost_usd", "—")))
            mass = r.get("mass_kg", r.get("mass_per_m_kg", "—"))
            lbl  = r.get("_label", r.get("simulation", "Design"))
            cost_str = ("$" + str(round(cost, 2))) if isinstance(cost, float) else str(cost)
            mass_str = str(round(mass, 1)) if isinstance(mass, float) else str(mass)
            sf_str   = str(round(sf_v, 2)) if isinstance(sf_v, float) else str(sf_v)
            cmp_data.append([
                Paragraph(lbl, styles["small"]),
                Paragraph(sf_str, styles["mono"]),
                Paragraph(cost_str, styles["mono"]),
                Paragraph(mass_str, styles["mono"]),
                Paragraph(cr.overall_icon + " " + str(len(cr.failures)) + " fail",
                          styles["small"]),
            ])

        cmp_t = Table(cmp_data, colWidths=[55*mm, 30*mm, 30*mm, 30*mm, 25*mm])
        cmp_t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  C_LTGRAY),
            ("BACKGROUND",    (0, 1), (-1, -1), C_SURFACE),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [C_SURFACE, C_LTGRAY]),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
            ("GRID",          (0, 0), (-1, -1), 0.3, C_BORDER),
            ("TEXTCOLOR",     (0, 0), (-1, -1), C_TEXT),
        ]))
        story.append(cmp_t)
        story.append(Spacer(1, 5*mm))

    # ── Footer ─────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph(
        "Generated by SimAgent 2026  ·  Free  ·  No APIs  ·  "
        "Results are for preliminary design guidance only. "
        "Consult a licensed Professional Engineer before construction or manufacturing.",
        ParagraphStyle("footer", parent=styles["small"],
                       alignment=TA_CENTER, textColor=C_DIM),
    ))

    # ── Build PDF ──────────────────────────────────────────────────────────────
    def _page_bg(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(C_BG)
        canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
        canvas.restoreState()

    doc.build(story, onFirstPage=_page_bg, onLaterPages=_page_bg)
    return buf.getvalue()


# ── KPI and detail extractors ──────────────────────────────────────────────────
def _extract_kpis(result):
    """Extract the 4 most important KPIs from any result dict."""
    kpis = []
    sf = result.get("safety_factor")
    if sf is not None:
        kpis.append(("Safety Factor", str(sf), ""))

    # Mechanical
    if "shear_stress_MPa"  in result:
        kpis.append(("Shear Stress", str(result["shear_stress_MPa"]), "MPa"))
        kpis.append(("Twist Angle",  str(result["angle_of_twist_deg"]), "deg"))
        kpis.append(("Cost",         "$" + str(round(result.get("cost_usd", 0))), "USD"))
    elif "hoop_stress_MPa" in result:
        kpis.append(("Hoop Stress",    str(result["hoop_stress_MPa"]),  "MPa"))
        kpis.append(("Burst Pressure", str(result["burst_pressure_MPa"]), "MPa"))
    elif "junction_temp_C" in result:
        kpis.append(("Junction Temp",   str(result["junction_temp_C"]),      "°C"))
        kpis.append(("Fin Efficiency",  str(result["fin_efficiency_pct"]),   "%"))

    # Civil
    elif "bending_stress_MPa" in result:
        kpis.append(("Bending Stress", str(result["bending_stress_MPa"]), "MPa"))
        kpis.append(("Deflection",     str(result["deflection_mm"]),      "mm"))
        kpis.append(("Cost",           "$" + str(round(result.get("cost_usd", 0))), "USD"))
    elif "base_shear_kN" in result:
        kpis.append(("Base Shear",    str(round(result["base_shear_kN"])),   "kN"))
        kpis.append(("Overturning",   str(round(result["overturning_kNm"])), "kNm"))
        kpis.append(("Drift",         str(round(result["drift_mm"], 1)),     "mm"))
    elif "bearing_pressure_kPa" in result:
        kpis.append(("Bearing Press", str(result["bearing_pressure_kPa"]),  "kPa"))
        kpis.append(("Settlement",    str(result["settlement_mm"]),          "mm"))

    # Electrical
    elif "voltage_drop_pct" in result:
        kpis.append(("Voltage Drop",   str(result["voltage_drop_pct"]),   "%"))
        kpis.append(("Rated Current",  str(result["rated_current_A"]),    "A"))
        kpis.append(("Power Loss",     str(result["power_loss_W"]),       "W"))
    elif "trace_temp_C" in result:
        kpis.append(("Trace Temp",    str(result["trace_temp_C"]),    "°C"))
        kpis.append(("Max Current",   str(result["max_current_A"]),   "A"))
        kpis.append(("Power Loss",    str(result["power_loss_mW"]),   "mW"))
    elif "efficiency_pct" in result:
        kpis.append(("Efficiency",    str(result["efficiency_pct"]),       "%"))
        kpis.append(("Secondary V",   str(result["secondary_voltage_V"]), "V"))
        kpis.append(("Core Loss",     str(result["core_loss_W"]),          "W"))

    return kpis


def _extract_detail_rows(result):
    """Extract all numeric results as key-value pairs."""
    skip = {"inputs", "rating", "simulation", "domain", "_label", "_score",
            "thin_wall_valid", "drift_ok", "warning", "fatigue_life",
            "wind_category", "drift_ratio"}
    rows = []
    for k, v in result.items():
        if k in skip or k.startswith("_"):
            continue
        if isinstance(v, (int, float)):
            label = k.replace("_", " ").title()
            rows.append((label, str(round(v, 4)) if isinstance(v, float) else str(v)))
        elif isinstance(v, str) and v:
            label = k.replace("_", " ").title()
            rows.append((label, v))
    return rows


# ── CLI test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from physics.domains import sim_shaft_torque, sim_beam_column

    print("Generating test reports...")

    r1 = sim_shaft_torque(50, 500, 200, "Steel")
    r1["_label"] = "Steel shaft 50mm"
    pdf1 = generate_report(r1)
    with open("test_report_shaft.pdf", "wb") as f:
        f.write(pdf1)
    print("✅ Shaft report:", len(pdf1) // 1024, "KB → test_report_shaft.pdf")

    r2 = sim_beam_column(6, 10000, 200, 400, "Steel", "center")
    r2["_label"] = "Steel beam 200x400mm"
    r3 = sim_beam_column(6, 10000, 150, 300, "Aluminum", "center")
    r3["_label"] = "Aluminum beam 150x300mm"
    pdf2 = generate_report(r2, extra_results=[r3])
    with open("test_report_beam_comparison.pdf", "wb") as f:
        f.write(pdf2)
    print("✅ Beam comparison report:", len(pdf2) // 1024, "KB → test_report_beam_comparison.pdf")
