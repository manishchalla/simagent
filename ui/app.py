"""
SimAgent Phase 5 — Pareto Optimization + Design Comparison
Python 3.11 compatible. No backslashes in f-strings. No nested quotes in f-strings.
2026 | Glassmorphism | Free | No APIs
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from physics.domains import (
    sim_shaft_torque, sim_pressure_vessel, sim_heat_sink,
    sim_beam_column, sim_wind_building, sim_foundation,
    sim_cable_ampacity, sim_pcb_trace, sim_transformer,
    load_materials,
)
from agent.optimizer import run_optimization_agent, parse_goal, _meets_constraints, _score
from agent.pareto import pareto_shaft, pareto_beam, pareto_cable, compare_designs
from agent.compliance import run_compliance_check
from agent.report import generate_report
from agent.llm import groq_available, llm_reasoning, llm_parse_goal, llm_ask

# ── Colours ───────────────────────────────────────────────────────────────────
MECH  = "#f97316"
CIVIL = "#22c55e"
ELEC  = "#3b82f6"
DNGR  = "#ef4444"
WARN  = "#f59e0b"
GOOD  = "#22c55e"
XCEL  = "#38bdf8"
AGNT  = "#a855f7"

# ── Page ───────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SimAgent",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');
*,html,body{box-sizing:border-box;}
html,body,[class*="css"]{font-family:'Inter',system-ui,sans-serif;background:#080812;color:#e2e8f8;}
.stApp{background:linear-gradient(135deg,#080812 0%,#0d0d20 50%,#080815 100%);}
#MainMenu,footer,header{visibility:hidden;}
.block-container{padding:1.5rem 2rem 3rem;max-width:1600px;}
.stTabs [data-baseweb="tab-list"]{background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.08);border-radius:14px;padding:5px;gap:4px;}
.stTabs [data-baseweb="tab"]{border-radius:10px;color:#7080a0;font-weight:500;font-size:13px;padding:9px 22px;}
.stTabs [aria-selected="true"]{background:rgba(255,255,255,0.09)!important;color:#e2e8f8!important;font-weight:600;}
.kcard{background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.08);border-radius:14px;padding:18px 14px 14px;text-align:center;position:relative;overflow:hidden;}
.kcard::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;background:var(--acc,#ffffff22);}
.kcard-label{font-size:9px;font-weight:700;letter-spacing:2.5px;text-transform:uppercase;color:#5a6a8a;margin-bottom:10px;}
.kcard-val{font-size:30px;font-weight:800;line-height:1;font-family:'JetBrains Mono',monospace;}
.kcard-unit{font-size:10px;color:#5a6a8a;margin-top:4px;}
.bnr{border-radius:12px;padding:13px 18px;font-size:13px;font-weight:500;border:1px solid;margin:10px 0;}
.bd{background:#1a0606;border-color:#ef4444;color:#ef4444;}
.bw{background:#1a1006;border-color:#f59e0b;color:#f59e0b;}
.bg{background:#061a0c;border-color:#22c55e;color:#22c55e;}
.bp{background:#0e0618;border-color:#a855f7;color:#a855f7;}
.slbl{font-size:9px;font-weight:800;letter-spacing:3px;text-transform:uppercase;color:#3a4a6a;border-bottom:1px solid rgba(255,255,255,0.06);padding-bottom:7px;margin:20px 0 14px;}
.dbadge{display:inline-flex;align-items:center;gap:6px;padding:4px 14px 4px 10px;border-radius:20px;font-size:11px;font-weight:700;margin-bottom:16px;}
.rpill{display:inline-block;padding:5px 16px;border-radius:20px;font-size:11px;font-weight:700;}
.acard{background:rgba(168,85,247,0.05);border:1px solid rgba(168,85,247,0.2);border-radius:16px;padding:22px 24px;margin:10px 0;}
.acard-title{font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:#a855f7;margin-bottom:14px;}
.trace{background:rgba(0,0,0,0.4);border:1px solid rgba(255,255,255,0.07);border-radius:12px;padding:18px 22px;font-family:'JetBrains Mono',monospace;font-size:11.5px;line-height:1.95;color:#94a3c8;white-space:pre-wrap;}
.ts{color:#7dd3fc;font-weight:700;}
.tok{color:#86efac;}
.twn{color:#fcd34d;}
.tfl{color:#fca5a5;}
.trow{display:grid;grid-template-columns:2fr 1fr 1fr 1fr 1fr;gap:8px;padding:10px 14px;border-radius:10px;margin:4px 0;font-size:12px;align-items:center;}
.trow-h{background:rgba(255,255,255,0.04);font-weight:700;font-size:10px;letter-spacing:1px;color:#4a5a7a;}
.trow-d{background:rgba(255,255,255,0.025);}
.trow-best{background:rgba(168,85,247,0.08);border:1px solid rgba(168,85,247,0.2);}
.glass{background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.09);border-radius:16px;padding:20px;}
.cmp-card{background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);border-radius:14px;padding:18px;text-align:center;}
.cmp-winner{border-color:rgba(168,85,247,0.4);background:rgba(168,85,247,0.06);}
label,.stRadio label{color:#6070a0!important;font-size:12px!important;}
.stSelectbox label,.stSlider label,.stNumberInput label{color:#6070a0!important;}
.stTextInput input{background:rgba(255,255,255,0.05)!important;border:1px solid rgba(255,255,255,0.1)!important;border-radius:10px!important;color:#e2e8f8!important;}
.stButton>button{background:linear-gradient(135deg,#7c3aed,#a855f7)!important;color:white!important;border:none!important;border-radius:10px!important;font-weight:600!important;font-size:13px!important;padding:10px 24px!important;}
.stButton>button:hover{background:linear-gradient(135deg,#6d28d9,#9333ea)!important;box-shadow:0 8px 24px rgba(168,85,247,0.3)!important;}
hr{border-color:rgba(255,255,255,0.06);margin:16px 0;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────
def kpi(label, val, unit="", color="#e2e8f8", accent=None):
    acc = accent or color
    st.markdown(
        "<div class='kcard' style='--acc:" + acc + "33;'>"
        "<div class='kcard-label'>" + label + "</div>"
        "<div class='kcard-val' style='color:" + color + ";'>" + str(val) + "</div>"
        "<div class='kcard-unit'>" + unit + "</div></div>",
        unsafe_allow_html=True,
    )


def bnr(msg, kind="g"):
    css = {"g": "bg", "w": "bw", "d": "bd", "p": "bp"}.get(kind, "bg")
    st.markdown("<div class='bnr " + css + "'>" + msg + "</div>", unsafe_allow_html=True)


def slabel(t):
    st.markdown("<div class='slbl'>" + t + "</div>", unsafe_allow_html=True)


def badge(label, color, icon=""):
    st.markdown(
        "<span class='dbadge' style='background:" + color + "14;"
        "border:1px solid " + color + "44;color:" + color + ";'>"
        + icon + " " + label + "</span>",
        unsafe_allow_html=True,
    )


def pill(label, color):
    st.markdown(
        "<span class='rpill' style='background:" + color + "18;"
        "border:1px solid " + color + "44;color:" + color + ";'>"
        + label + "</span>",
        unsafe_allow_html=True,
    )


def sfc(sf):
    if sf is None: return "#5a6a8a"
    if sf < 1.0:   return DNGR
    if sf < 1.5:   return WARN
    if sf < 2.5:   return GOOD
    return XCEL


def _span(css_class, text):
    return "<span class='" + css_class + "'>" + str(text) + "</span>"


def render_trace(html):
    st.markdown("<div class='trace'>" + html + "</div>", unsafe_allow_html=True)



def render_compliance(result):
    """Run compliance check and render the full report. Python 3.11 safe."""
    report = run_compliance_check(result)
    icon   = report.overall_icon
    ovrl   = report.overall
    color  = report.overall_color
    n_pass = len(report.passed)
    n_warn = len(report.warnings)
    n_fail = len(report.failures)

    st.markdown(
        "<div style=\'background:" + color + "18;border:1px solid " + color + "44;"
        "border-radius:12px;padding:14px 20px;margin:12px 0;"
        "display:flex;align-items:center;justify-content:space-between;\'>"
        "<div><span style=\'font-size:18px;margin-right:10px;\'>" + icon + "</span>"
        "<span style=\'font-size:14px;font-weight:700;color:" + color + "\'>" + ovrl + "</span></div>"
        "<div style=\'display:flex;gap:16px;font-size:12px;\'>"
        "<span style=\'color:#86efac;\'>passed: " + str(n_pass) + "</span>"
        "<span style=\'color:#fcd34d;\'>warnings: " + str(n_warn) + "</span>"
        "<span style=\'color:#fca5a5;\'>failed: " + str(n_fail) + "</span>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    status_cfg = {
        "PASS": ("rgba(34,197,94,0.06)",  "rgba(34,197,94,0.2)",  "pass", "#86efac"),
        "WARN": ("rgba(245,158,11,0.06)", "rgba(245,158,11,0.2)", "warn", "#fcd34d"),
        "FAIL": ("rgba(239,68,68,0.06)",  "rgba(239,68,68,0.2)",  "fail", "#fca5a5"),
    }
    ico_map = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}

    for c in report.checks:
        bg, bord, _, tc = status_cfg.get(c.status, status_cfg["FAIL"])
        ico = ico_map.get(c.status, "❌")
        fix_html = ""
        if c.status != "PASS":
            fix_html = (
                "<div style=\'margin-top:6px;padding:6px 10px;"
                "background:rgba(0,0,0,0.2);border-radius:6px;"
                "font-size:11px;color:#94a3c8;\'>"
                "Fix: " + c.fix + "</div>"
            )
        st.markdown(
            "<div style=\'background:" + bg + ";border:1px solid " + bord + ";"
            "border-radius:10px;padding:12px 16px;margin:4px 0;\'>"
            "<div style=\'display:flex;gap:10px;\'>"
            "<span>" + ico + "</span>"
            "<div style=\'flex:1;\'>"
            "<div style=\'display:flex;justify-content:space-between;\'>"
            "<span style=\'font-size:11px;font-weight:700;color:#7090b0;\'>" + c.code + "</span>"
            "<span style=\'font-size:10px;font-family:JetBrains Mono,monospace;"
            "color:" + tc + ";background:rgba(0,0,0,0.3);padding:2px 8px;"
            "border-radius:4px;\'>" + c.status + "</span>"
            "</div>"
            "<div style=\'font-size:12px;color:#c8d8f0;margin-top:3px;\'>" + c.rule + "</div>"
            "<div style=\'font-size:11px;color:#6080a0;margin-top:4px;\'>"
            "Got: " + c.actual + " | Required: " + c.required
            + "</div>" + fix_html +
            "</div></div></div>",
            unsafe_allow_html=True,
        )

def _dark(fig, h=380):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,8,20,0.6)",
        font=dict(color="#8090b0", size=11, family="Inter"),
        height=h, margin=dict(l=8, r=8, t=44, b=8),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.05)",
                     zerolinecolor="rgba(255,255,255,0.08)",
                     tickfont=dict(color="#5a6a8a"))
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)",
                     zerolinecolor="rgba(255,255,255,0.08)",
                     tickfont=dict(color="#5a6a8a"))
    for ann in fig.layout.annotations:
        ann.font.color = "#8090b0"
        ann.font.size  = 12


# ══════════════════════════════════════════════════════════════════════════════
#  VISUALIZATIONS  (all Python 3.11 safe)
# ══════════════════════════════════════════════════════════════════════════════

def viz_shaft(r):
    inp = r["inputs"]
    L   = inp["length_mm"] / 1000
    tau = r["shear_stress_MPa"]
    phi = r["angle_of_twist_deg"]
    d   = inp["diameter_mm"] / 1000
    xs  = np.linspace(0, L, 80)
    theta = np.linspace(0, np.radians(max(abs(phi), 0.01)) * 10, 300)
    hx = np.linspace(0, L, 300)
    hy = (d / 2) * np.cos(theta)
    hz = (d / 2) * np.sin(theta)

    fig = make_subplots(1, 2,
        subplot_titles=("Shear Stress (MPa)", "Torsional Helix"),
        specs=[[{"type": "xy"}, {"type": "scene"}]])

    fig.add_trace(go.Scatter(x=xs, y=np.full_like(xs, tau),
        mode="lines", fill="tozeroy",
        line=dict(color=MECH, width=2.5),
        fillcolor="rgba(249,115,22,0.08)",
    ), row=1, col=1)
    fig.add_hline(y=r["yield_shear_MPa"], line_dash="dot",
        line_color="rgba(255,255,255,0.2)",
        annotation_text="Yield", annotation_font_color="#5a6a8a",
        row=1, col=1)
    fig.add_trace(go.Scatter3d(x=hx, y=hy, z=hz, mode="lines",
        line=dict(color=MECH, width=5),
    ), row=1, col=2)
    fig.update_layout(scene=dict(
        bgcolor="rgba(8,8,20,0.8)",
        xaxis=dict(title="L(m)", gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(title="Y",    gridcolor="rgba(255,255,255,0.05)"),
        zaxis=dict(title="Z",    gridcolor="rgba(255,255,255,0.05)"),
        camera=dict(eye=dict(x=1.4, y=1.4, z=0.7)),
    ))
    _dark(fig, 360)
    return fig


def viz_vessel(r):
    hoop  = r["hoop_stress_MPa"]
    axial = r["axial_stress_MPa"]
    sf    = r["safety_factor"]
    mat   = r["inputs"]["material"]
    ym    = load_materials().get(mat, {}).get("yield_MPa", 250)

    fig = make_subplots(1, 2,
        subplot_titles=("Stress vs Yield (MPa)", "Safety Factor"),
        specs=[[{"type": "xy"}, {"type": "indicator"}]])

    fig.add_trace(go.Bar(
        x=["Hoop", "Axial", "Yield"],
        y=[hoop, axial, ym],
        marker_color=[DNGR if hoop > ym else MECH,
                      DNGR if axial > ym else XCEL,
                      "rgba(255,255,255,0.08)"],
        text=[str(round(hoop, 1)), str(round(axial, 1)), str(ym)],
        textposition="outside", textfont=dict(color="#8090b0"),
    ), row=1, col=1)
    fig.add_trace(go.Indicator(
        mode="gauge+number", value=sf,
        gauge=dict(
            axis=dict(range=[0, max(6, sf * 1.2)], tickcolor="#5a6a8a"),
            bar=dict(color=sfc(sf)),
            bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)",
            steps=[dict(range=[0, 1],   color="rgba(239,68,68,0.12)"),
                   dict(range=[1, 2],   color="rgba(245,158,11,0.08)"),
                   dict(range=[2, 6],   color="rgba(34,197,94,0.06)")],
            threshold=dict(line=dict(color="rgba(255,255,255,0.3)", width=2), value=1.5),
        ),
        number=dict(font=dict(color=sfc(sf), size=40, family="JetBrains Mono")),
    ), row=1, col=2)
    _dark(fig, 340)
    return fig


def viz_heatsink(r):
    fins   = min(r["inputs"]["fin_count"], 14)
    base_T = r["inputs"]["base_temp_C"]
    rise   = r["temp_rise_C"]
    eta    = r["fin_efficiency_pct"]
    ids    = ["F" + str(i + 1) for i in range(fins)]
    temps  = [base_T + rise * (1 - 0.05 * abs(i - fins // 2) / max(fins // 2, 1))
              for i in range(fins)]
    cols   = [DNGR if t > 85 else (WARN if t > 70 else MECH) for t in temps]

    fig = make_subplots(1, 2, subplot_titles=("Fin Temperatures (C)", "Fin Efficiency"))
    fig.add_trace(go.Bar(x=ids, y=temps, marker_color=cols,
        text=[str(round(t)) + "C" for t in temps],
        textposition="outside", textfont=dict(color="#8090b0"),
    ), row=1, col=1)
    fig.add_hline(y=85, line_dash="dot", line_color=DNGR,
        annotation_text="85C limit", annotation_font_color=DNGR, row=1, col=1)
    fig.add_trace(go.Pie(
        labels=["Loss", "Effective"], values=[100 - eta, eta], hole=0.6,
        marker=dict(colors=[WARN, MECH], line=dict(color="rgba(0,0,0,0)", width=0)),
        textinfo="label+percent", textfont=dict(color="white", size=10),
    ), row=1, col=2)
    _dark(fig, 340)
    return fig


def viz_beam(r):
    L  = r["inputs"]["span_m"]
    P  = r["inputs"]["load_N"]
    lt = r["inputs"].get("load_type", "center")
    xs = np.linspace(0, L, 100)

    if lt == "udl":
        w = P / L
        M = w / 2 * xs * (L - xs)
        d = w * xs * (L ** 3 - 2 * L * xs ** 2 + xs ** 3) / 24
    else:
        M = np.where(xs <= L / 2, P / 2 * xs, P / 2 * (L - xs))
        d = np.where(xs <= L / 2,
                     P * xs * (3 * L ** 2 - 4 * xs ** 2),
                     P * (L - xs) * (3 * L ** 2 - 4 * (L - xs) ** 2)) / 48

    d_n = d / max(abs(d).max(), 1e-12) * r["deflection_mm"]

    fig = make_subplots(2, 1,
        subplot_titles=("Bending Moment (N m)", "Deflected Shape (mm x50)"),
        vertical_spacing=0.22)
    fig.add_trace(go.Scatter(x=xs, y=M, mode="lines", fill="tozeroy",
        line=dict(color=CIVIL, width=2.5),
        fillcolor="rgba(34,197,94,0.08)",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(x=xs, y=-d_n, mode="lines", fill="tozeroy",
        line=dict(color=WARN, width=2.5),
        fillcolor="rgba(245,158,11,0.08)",
    ), row=2, col=1)
    fig.add_hline(y=0, line_color="rgba(255,255,255,0.1)", row=2, col=1)
    _dark(fig, 420)
    return fig


def viz_wind(r):
    H  = r["inputs"]["height_m"]
    hs = np.linspace(0, H, 40)
    Kz = 0.70 + 0.30 * (hs / H) ** 0.25
    ps = r["design_pressure_Pa"] * Kz / 1000

    fig = make_subplots(1, 2, subplot_titles=("Wind Pressure (kPa)", "Structural Response"))
    fig.add_trace(go.Scatter(x=ps, y=hs, mode="lines", fill="tozerox",
        line=dict(color=CIVIL, width=2.5),
        fillcolor="rgba(34,197,94,0.08)",
    ), row=1, col=1)
    fig.add_trace(go.Bar(
        x=["Shear (kN)", "OT/10"],
        y=[r["base_shear_kN"], r["overturning_kNm"] / 10],
        marker_color=[CIVIL, WARN],
        text=[str(round(r["base_shear_kN"])), str(round(r["overturning_kNm"]))],
        textposition="outside", textfont=dict(color="#8090b0"),
    ), row=1, col=2)
    _dark(fig, 340)
    return fig


def viz_foundation(r):
    q  = r["bearing_pressure_kPa"]
    qa = r["allowable_kPa"]
    sf = r["safety_factor"]

    fig = make_subplots(1, 2,
        subplot_titles=("Bearing Pressure (kPa)", "Safety Factor"),
        specs=[[{"type": "xy"}, {"type": "indicator"}]])
    fig.add_trace(go.Bar(
        x=["Actual", "Allowable"], y=[q, qa],
        marker_color=[DNGR if q > qa else CIVIL, "rgba(255,255,255,0.08)"],
        text=[str(round(q, 1)), str(qa)],
        textposition="outside", textfont=dict(color="#8090b0"),
    ), row=1, col=1)
    fig.add_trace(go.Indicator(
        mode="gauge+number", value=sf,
        gauge=dict(
            axis=dict(range=[0, max(5, sf * 1.2)], tickcolor="#5a6a8a"),
            bar=dict(color=sfc(sf)),
            bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)",
            steps=[dict(range=[0, 1.5], color="rgba(239,68,68,0.1)"),
                   dict(range=[1.5, 3], color="rgba(34,197,94,0.06)")],
        ),
        number=dict(font=dict(color=sfc(sf), size=40, family="JetBrains Mono")),
    ), row=1, col=2)
    _dark(fig, 320)
    return fig


def viz_cable(r):
    L  = r["inputs"]["length_m"]
    Vd = r["voltage_drop_V"]
    I  = r["inputs"]["current_A"]
    Ir = r["rated_current_A"]
    xs = np.linspace(0, L, 80)
    pct = I / max(Ir, 0.01) * 100
    bc  = DNGR if pct > 100 else (WARN if pct > 80 else ELEC)

    fig = make_subplots(1, 2, subplot_titles=("Voltage Drop (V)", "Current Loading"))
    fig.add_trace(go.Scatter(x=xs, y=Vd * xs / L, mode="lines", fill="tozeroy",
        line=dict(color=ELEC, width=2.5),
        fillcolor="rgba(59,130,246,0.08)",
    ), row=1, col=1)
    fig.add_trace(go.Bar(
        x=["Load", "Rated"], y=[I, Ir],
        marker_color=[bc, "rgba(255,255,255,0.08)"],
        text=[str(round(I)) + "A", str(round(Ir)) + "A"],
        textposition="outside", textfont=dict(color="#8090b0"),
    ), row=1, col=2)
    _dark(fig, 340)
    return fig


def viz_pcb(r):
    inp  = r["inputs"]
    W    = inp["width_mm"]
    cu   = inp["copper_oz"]
    I    = inp["current_A"]
    Imax = r["max_current_A"]
    T    = r["trace_temp_C"]
    ws   = np.linspace(0.2, 5, 60)
    th   = cu * 35e-6
    Im   = [0.048 * (30 ** 0.44) * ((w / 1000 * th / 6.452e-10) ** 0.725) for w in ws]

    fig = make_subplots(1, 2,
        subplot_titles=("Max Current vs Width (IPC-2221)", "Trace Temperature"),
        specs=[[{"type": "xy"}, {"type": "indicator"}]])
    fig.add_trace(go.Scatter(x=ws, y=Im, mode="lines", fill="tozeroy",
        line=dict(color=ELEC, width=2.5),
        fillcolor="rgba(59,130,246,0.08)",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(x=[W], y=[Imax], mode="markers",
        marker=dict(size=12, color=WARN, symbol="diamond",
                    line=dict(color="white", width=1.5)),
    ), row=1, col=1)
    fig.add_hline(y=I, line_dash="dot", line_color=DNGR,
        annotation_text="Load " + str(round(I)) + "A",
        annotation_font_color=DNGR, row=1, col=1)
    fig.add_trace(go.Indicator(
        mode="gauge+number", value=T,
        gauge=dict(
            axis=dict(range=[0, 120], tickcolor="#5a6a8a"),
            bar=dict(color=DNGR if T > 85 else ELEC),
            bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)",
            steps=[dict(range=[0, 70],   color="rgba(59,130,246,0.06)"),
                   dict(range=[70, 85],  color="rgba(245,158,11,0.08)"),
                   dict(range=[85, 120], color="rgba(239,68,68,0.10)")],
            threshold=dict(line=dict(color=DNGR, width=2), value=85),
        ),
        number=dict(font=dict(color=DNGR if T > 85 else XCEL, size=36,
                              family="JetBrains Mono"), suffix="C"),
    ), row=1, col=2)
    _dark(fig, 340)
    return fig


def viz_transformer(r):
    fig = make_subplots(1, 2,
        subplot_titles=("Power Loss Breakdown", "Efficiency"),
        specs=[[{"type": "pie"}, {"type": "indicator"}]])
    fig.add_trace(go.Pie(
        labels=["Core", "Copper", "Output"],
        values=[r["core_loss_W"], r["copper_loss_W"], r["inputs"]["power_VA"]],
        hole=0.58,
        marker=dict(colors=[DNGR, WARN, ELEC],
                    line=dict(color="rgba(0,0,0,0)", width=0)),
        textinfo="label+percent", textfont=dict(color="white", size=10),
    ), row=1, col=1)
    eff = r["efficiency_pct"]
    fig.add_trace(go.Indicator(
        mode="gauge+number", value=eff,
        gauge=dict(
            axis=dict(range=[85, 100], tickcolor="#5a6a8a"),
            bar=dict(color=ELEC),
            bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)",
            threshold=dict(line=dict(color="white", width=2), value=95),
        ),
        number=dict(font=dict(color=XCEL, size=36, family="JetBrains Mono"), suffix="%"),
    ), row=1, col=2)
    _dark(fig, 320)
    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  PARETO CHART
# ══════════════════════════════════════════════════════════════════════════════

def viz_pareto(frontier, all_results, x_key, y_key, x_label, y_label, accent):
    """
    Scatter plot: all feasible designs (dim) + Pareto frontier (bright line).
    """
    def _get(r, key):
        if key == "cost":
            return r.get("cost_usd", r.get("cost_per_m_usd",
                   r.get("total_cost_usd", None)))
        return r.get(key, None)

    # All feasible (background scatter)
    ax = [_get(r, x_key) for r in all_results]
    ay = [_get(r, y_key) for r in all_results]
    al = [r.get("_label", "") for r in all_results]
    a_sf = [r.get("safety_factor", 1) for r in all_results]

    # Pareto frontier
    fx = [_get(r, x_key) for r in frontier]
    fy = [_get(r, y_key) for r in frontier]
    fl = [r.get("_label", "") for r in frontier]

    fig = go.Figure()

    # All feasible — grey scatter
    fig.add_trace(go.Scatter(
        x=ax, y=ay,
        mode="markers",
        marker=dict(
            size=6,
            color=[sfc(sf) for sf in a_sf],
            opacity=0.25,
            line=dict(width=0),
        ),
        text=al,
        hovertemplate="<b>%{text}</b><br>" + x_label + ": %{x:.2f}<br>" + y_label + ": %{y:.2f}<extra></extra>",
        name="All feasible",
    ))

    # Pareto frontier — bright line + markers
    fig.add_trace(go.Scatter(
        x=fx, y=fy,
        mode="lines+markers",
        line=dict(color=accent, width=2.5),
        marker=dict(size=10, color=accent,
                    line=dict(color="white", width=1.5)),
        text=fl,
        hovertemplate="<b>%{text}</b><br>" + x_label + ": %{x:.2f}<br>" + y_label + ": %{y:.2f}<extra></extra>",
        name="Pareto frontier",
    ))

    fig.update_layout(
        xaxis_title=x_label,
        yaxis_title=y_label,
        annotations=[dict(
            x=0.5, y=1.08, xref="paper", yref="paper",
            text="Pareto Frontier: Every point is optimal — no design is strictly better in both objectives",
            showarrow=False, font=dict(color="#5a6a8a", size=11),
        )],
    )
    _dark(fig, 420)
    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  COMPARISON TABLE  (side by side up to 4 designs)
# ══════════════════════════════════════════════════════════════════════════════

def show_comparison(designs):
    if len(designs) < 2:
        bnr("Add at least 2 designs to compare", "w")
        return

    metrics = [
        ("Safety Factor", "safety_factor", "higher"),
        ("Cost ($)",      "cost_usd",      "lower"),
        ("Mass (kg)",     "mass_kg",       "lower"),
        ("Rating",        "_rating_label", "none"),
    ]

    # Find winners
    def get_val(d, key):
        if key == "_rating_label":
            return d.get("rating", {}).get("label", "—")
        return d.get(key, d.get("cost_per_m_usd",
               d.get("total_cost_usd",
               d.get("mass_per_m_kg", None))))

    # Header row
    cols = st.columns(len(designs) + 1)
    with cols[0]:
        st.markdown("<div style='padding:10px 0;color:#5a6a8a;font-size:11px;"
                    "font-weight:700;letter-spacing:1px;'>METRIC</div>",
                    unsafe_allow_html=True)
    for i, d in enumerate(designs):
        with cols[i + 1]:
            st.markdown(
                "<div style='padding:10px;background:rgba(255,255,255,0.04);"
                "border-radius:10px;text-align:center;'>"
                "<div style='font-size:10px;color:#5a6a8a;margin-bottom:4px;'>Design " + str(i+1) + "</div>"
                "<div style='font-size:12px;font-weight:700;color:#e2e8f8;"
                "font-family:JetBrains Mono,monospace;'>" + d.get("_label", "—") + "</div>"
                "</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<hr>", unsafe_allow_html=True)

    for mname, mkey, direction in metrics:
        vals = [get_val(d, mkey) for d in designs]

        # Find winner index
        winner_i = None
        if direction == "higher":
            numeric = [(i, v) for i, v in enumerate(vals) if isinstance(v, (int, float))]
            if numeric:
                winner_i = max(numeric, key=lambda x: x[1])[0]
        elif direction == "lower":
            numeric = [(i, v) for i, v in enumerate(vals) if isinstance(v, (int, float))]
            if numeric:
                winner_i = min(numeric, key=lambda x: x[1])[0]

        row_cols = st.columns(len(designs) + 1)
        with row_cols[0]:
            st.markdown(
                "<div style='padding:12px 0;color:#6070a0;font-size:12px;'>"
                + mname + "</div>",
                unsafe_allow_html=True,
            )
        for i, v in enumerate(vals):
            is_winner = (i == winner_i)
            bg    = "rgba(168,85,247,0.1)" if is_winner else "rgba(255,255,255,0.02)"
            bord  = "rgba(168,85,247,0.3)" if is_winner else "rgba(255,255,255,0.06)"
            crown = " 🏆" if is_winner else ""
            if isinstance(v, float):
                disp = str(round(v, 2)) + crown
            elif v is None:
                disp = "—"
            else:
                disp = str(v) + crown

            with row_cols[i + 1]:
                st.markdown(
                    "<div style='padding:10px;background:" + bg + ";"
                    "border:1px solid " + bord + ";border-radius:8px;"
                    "text-align:center;margin:2px 0;'>"
                    "<div style='font-size:14px;font-weight:700;"
                    "font-family:JetBrains Mono,monospace;color:#e2e8f8;'>"
                    + disp + "</div></div>",
                    unsafe_allow_html=True,
                )


# ══════════════════════════════════════════════════════════════════════════════
#  REASONING  (Python 3.11 safe — no backslashes in f-strings)
# ══════════════════════════════════════════════════════════════════════════════

def quick_reasoning(r):
    sf   = r.get("safety_factor", r.get("efficiency_pct", 1))
    rat  = r.get("rating", {})
    dom  = r.get("domain", "")
    sim  = r.get("simulation", "")
    icon = rat.get("icon", "")
    lbl  = rat.get("label", "—")

    if lbl in ("Good", "Excellent", "Cool", "Code Compliant"):
        col = "tok"
    elif lbl in ("Acceptable", "Marginal", "Warm", "Fair", "Code Minimum"):
        col = "twn"
    else:
        col = "tfl"

    lines = [
        _span("ts", "▶ " + sim + " — " + dom),
        _span("ts", "STATUS") + "  " + _span(col, icon + " " + lbl),
    ]

    if dom == "Mechanical":
        if "shear_stress_MPa" in r:
            lines += [
                _span("ts", "ANALYSIS"),
                "  tau_max = " + str(r["shear_stress_MPa"]) + " MPa  |  tau_yield = " + str(round(r["yield_shear_MPa"])) + " MPa",
                "  Twist = " + str(r["angle_of_twist_deg"]) + " deg  |  Fatigue: " + str(r["fatigue_life"]),
            ]
        elif "hoop_stress_MPa" in r:
            tw = ("  " + _span("tok", "✅ Thin-wall valid") if r["thin_wall_valid"]
                  else "  " + _span("twn", "⚠️ Use thick-wall equations"))
            lines += [
                _span("ts", "ANALYSIS"),
                "  sigma_hoop = " + str(r["hoop_stress_MPa"]) + " MPa (governs)",
                "  Burst @ " + str(r["burst_pressure_MPa"]) + " MPa",
                tw,
            ]
        elif "junction_temp_C" in r:
            t = r["junction_temp_C"]
            tl = ("  " + _span("tfl", "❌ Exceeds 85C — increase cooling")
                  if t > 85 else "  " + _span("tok", "✅ Within thermal limit"))
            lines += [
                _span("ts", "THERMAL"),
                "  Tj = " + str(t) + " C  |  fin_eff = " + str(r["fin_efficiency_pct"]) + "%",
                tl,
            ]

    elif dom == "Civil":
        if "bending_stress_MPa" in r:
            sl = r["slenderness_ratio"]
            sl_note = ("  lambda = " + str(sl) + "  " + _span("twn", "⚠️ check buckling")
                       if sl > 120 else "  lambda = " + str(sl) + "  " + _span("tok", "OK"))
            lines += [
                _span("ts", "STRUCTURAL"),
                "  sigma = " + str(r["bending_stress_MPa"]) + " MPa  |  delta = " + str(r["deflection_mm"]) + " mm",
                sl_note,
            ]
        elif "base_shear_kN" in r:
            drift_ok = r["drift_ok"]
            if drift_ok:
                dn = "  " + _span("tok", "✅ Drift OK (" + str(r["drift_ratio"]) + ")")
            else:
                dn = "  " + _span("tfl", "❌ Drift " + str(round(r["drift_mm"])) + "mm exceeds h/400")
            lines += [
                _span("ts", "WIND LOADS"),
                "  V_base = " + str(round(r["base_shear_kN"])) + " kN  |  M_OT = " + str(round(r["overturning_kNm"])) + " kNm",
                dn,
            ]
        elif "bearing_pressure_kPa" in r:
            s = r["settlement_mm"]
            if s < 25:
                sn = "  " + _span("tok", "✅ Settlement " + str(s) + "mm < 25mm")
            else:
                sn = "  " + _span("tfl", "⚠️ Settlement " + str(s) + "mm — consider piles")
            lines += [
                _span("ts", "FOUNDATION"),
                "  q = " + str(r["bearing_pressure_kPa"]) + " kPa  |  q_allow = " + str(r["allowable_kPa"]) + " kPa",
                sn,
            ]

    elif dom == "Electrical":
        if "voltage_drop_pct" in r:
            vd = r["voltage_drop_pct"]
            vn = ("  " + _span("tok", "✅ VDrop within 5%")
                  if vd <= 5 else "  " + _span("tfl", "❌ VDrop >5% — upsize conductor"))
            lines += [
                _span("ts", "CABLE"),
                "  I_rated = " + str(r["rated_current_A"]) + " A  |  VDrop = " + str(vd) + "%",
                vn,
            ]
        elif "trace_temp_C" in r:
            tc = r["trace_temp_C"]
            tn = ("  " + _span("tfl", "❌ Overtemp — widen trace")
                  if tc > 85 else "  " + _span("tok", "✅ Thermal OK"))
            lines += [
                _span("ts", "PCB TRACE"),
                "  I_max = " + str(r["max_current_A"]) + " A  |  T = " + str(tc) + " C",
                tn,
            ]
        elif "efficiency_pct" in r:
            lines += [
                _span("ts", "TRANSFORMER"),
                "  eff = " + str(r["efficiency_pct"]) + "%  |  Vs = " + str(r["secondary_voltage_V"]) + " V",
                "  P_core = " + str(r["core_loss_W"]) + " W  |  P_cu = " + str(r["copper_loss_W"]) + " W",
            ]

    if sf < 1:
        rec = "🔴 Redesign — will fail."
    elif sf < 1.5:
        rec = "🟠 Marginal — increase section."
    elif sf < 2.5:
        rec = "🟢 Good design."
    else:
        rec = "🔵 Over-designed — consider reducing section."

    lines += [_span("ts", "RECOMMENDATION") + "  " + rec]
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
#  OPTIMIZATION RESULTS
# ══════════════════════════════════════════════════════════════════════════════

def show_opt_results(agent_result, sim_type):
    if not agent_result["best"]:
        bnr("⚠️ No feasible design found — try relaxing constraints", "w")
        return

    best = agent_result["best"]
    top5 = agent_result["top5"]
    n    = agent_result["all_feasible"]

    sf_b   = best.get("safety_factor", "—")
    cost_b = best.get("cost_usd", best.get("cost_per_m_usd", best.get("total_cost_usd", "—")))
    mass_b = best.get("mass_kg", best.get("mass_per_m_kg", "—"))
    rat    = best.get("rating", {})
    lbl_b  = best.get("_label", "—")

    bnr("✅ Agent found <strong>" + str(n) + "+ feasible designs</strong> — showing top " + str(len(top5)), "p")

    cost_str = ("$" + str(round(cost_b, 2))) if isinstance(cost_b, float) else str(cost_b)
    mass_str = (str(round(mass_b, 2)) + " kg") if isinstance(mass_b, float) else str(mass_b)
    sf_str   = str(round(sf_b, 2)) if isinstance(sf_b, float) else str(sf_b)

    st.markdown(
        "<div class='acard'>"
        "<div class='acard-title'>🏆 Recommended Design</div>"
        "<div style='font-size:22px;font-weight:800;color:#e2e8f8;"
        "font-family:JetBrains Mono,monospace;margin-bottom:12px;'>" + lbl_b + "</div>"
        "<div style='display:flex;gap:24px;flex-wrap:wrap;'>"
        "<span style='color:#a855f7;font-size:13px;'>" + rat.get("icon", "") + " " + rat.get("label", "") + "</span>"
        "<span style='color:#8090b0;font-size:13px;'>SF = <strong style='color:#e2e8f8;'>" + sf_str + "</strong></span>"
        "<span style='color:#8090b0;font-size:13px;'>Cost = <strong style='color:#e2e8f8;'>" + cost_str + "</strong></span>"
        "<span style='color:#8090b0;font-size:13px;'>Mass = <strong style='color:#e2e8f8;'>" + mass_str + "</strong></span>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='glass' style='margin:8px 0;'>"
        "<div style='font-size:10px;font-weight:700;letter-spacing:2px;color:#a855f7;margin-bottom:8px;'>AGENT INSIGHT</div>"
        "<div style='font-size:13px;color:#94a3c8;line-height:1.7;'>" + agent_result["tradeoff"] + "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    slabel("All feasible options — ranked by objective")
    st.markdown(
        "<div class='trow trow-h'><span>Design</span><span>Safety Factor</span>"
        "<span>Cost</span><span>Mass (kg)</span><span>Rating</span></div>",
        unsafe_allow_html=True,
    )

    for i, rv in enumerate(top5):
        sf_v   = rv.get("safety_factor", "—")
        cost_v = rv.get("cost_usd", rv.get("cost_per_m_usd", rv.get("total_cost_usd", "—")))
        mass_v = rv.get("mass_kg", rv.get("mass_per_m_kg", "—"))
        rat2   = rv.get("rating", {})
        css2   = "trow-best" if i == 0 else "trow-d"
        prefix = "🏆 " if i == 0 else ("#" + str(i + 1) + " ")
        c_str  = ("$" + str(round(cost_v, 2))) if isinstance(cost_v, float) else str(cost_v)
        m_str  = str(round(mass_v, 1)) if isinstance(mass_v, float) else str(mass_v)
        s_str  = str(round(sf_v, 2)) if isinstance(sf_v, float) else str(sf_v)
        s_col  = sfc(sf_v if isinstance(sf_v, float) else 1)
        fw     = "700" if i == 0 else "400"
        st.markdown(
            "<div class='trow " + css2 + "'>"
            "<span style='color:#c8d8f0;font-weight:" + fw + ";'>" + prefix + rv.get("_label", "") + "</span>"
            "<span style='color:" + s_col + ";font-family:JetBrains Mono,monospace;font-weight:600;'>" + s_str + "</span>"
            "<span style='color:#e2e8f8;font-family:JetBrains Mono,monospace;'>" + c_str + "</span>"
            "<span style='color:#8090b0;'>" + m_str + "</span>"
            "<span style='color:" + rat2.get("color", "#8090b0") + ";'>" + rat2.get("icon", "") + " " + rat2.get("label", "") + "</span>"
            "</div>",
            unsafe_allow_html=True,
        )

    slabel("Agent reasoning")
    render_trace(agent_result["reasoning"].replace("\n", "<br>"))

    # Export best result
    best = agent_result.get("best")
    if best:
        slabel("Export")
        try:
            pdf_bytes = generate_report(best)
            fname = best.get("simulation", "optimized").replace(" ","_") + "_optimized.pdf"
            st.download_button(
                label="⬇️ Download Optimized Design Report",
                data=pdf_bytes,
                file_name=fname,
                mime="application/pdf",
                key="dl_opt_" + str(hash(str(best.get("inputs",{})))),
            )
        except Exception as pdf_err:
            st.caption("PDF export unavailable: " + str(pdf_err))


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    mats = list(load_materials().keys())

    st.markdown(
        "<div style='display:flex;align-items:center;justify-content:space-between;padding:8px 0 20px;'>"
        "<div>"
        "<div style='font-size:28px;font-weight:800;letter-spacing:-1px;color:#e2e8f8;line-height:1;'>⚙️ SimAgent</div>"
        "<div style='font-size:10px;color:#3a4a6a;letter-spacing:3px;margin-top:4px;font-weight:700;'>ENGINEERING DESIGN OPTIMISATION · 2026</div>"
        "</div>"
        "<div style='font-size:11px;color:#3a4a6a;'>Free · No APIs · Open Source</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    tab_m, tab_c, tab_e, tab_cmp = st.tabs([
        "🔧  Mechanical",
        "🏛️  Civil",
        "⚡  Electrical",
        "📊  Compare",
    ])

    # ══════════════════════════════════════════════════════════════════════════
    #  MECHANICAL
    # ══════════════════════════════════════════════════════════════════════════
    with tab_m:
        badge("Mechanical Engineering", MECH, "🔧")
        sim  = st.radio("", ["Shaft Under Torque", "Pressure Vessel", "Heat Sink Thermal"],
                        horizontal=True, key="ms")
        mode = st.radio("", ["🔬 Explore", "🤖 Optimize", "📈 Pareto"],
                        horizontal=True, key="mmode")
        st.markdown("<hr>", unsafe_allow_html=True)

        if mode == "🔬 Explore":
            ctrl, vis = st.columns([1, 2.8])
            with ctrl:
                slabel("Parameters")
                if sim == "Shaft Under Torque":
                    mat = st.selectbox("Material", mats, key="sm")
                    dia = st.slider("Diameter (mm)", 10, 200, 50, 5, key="sd")
                    lng = st.slider("Length (mm)", 100, 5000, 500, 50, key="sl")
                    tq  = st.slider("Torque (N·m)", 1, 5000, 200, 10, key="st")
                    r   = sim_shaft_torque(dia, lng, tq, mat)
                elif sim == "Pressure Vessel":
                    mat  = st.selectbox("Material", mats, key="pm")
                    rad  = st.slider("Inner Radius (mm)", 50, 2000, 300, 25, key="pr")
                    wall = st.slider("Wall Thickness (mm)", 2, 100, 15, 1, key="pw")
                    prs  = st.slider("Pressure (MPa)", 0.1, 30.0, 5.0, 0.1, key="pp")
                    r    = sim_pressure_vessel(rad, wall, prs, mat)
                else:
                    mat  = st.selectbox("Material", ["Aluminum", "Steel", "Carbon Fiber"], key="hm")
                    pwr  = st.slider("Power (W)", 1, 500, 50, 5, key="hp")
                    fins = st.slider("Fin Count", 4, 60, 20, 2, key="hf")
                    fh   = st.slider("Fin Height (mm)", 5, 100, 30, 5, key="hh")
                    amb  = st.slider("Ambient (°C)", 15, 60, 25, 1, key="ha")
                    r    = sim_heat_sink(pwr, fins, fh, amb, mat)

                rt = r["rating"]
                st.markdown("<br>", unsafe_allow_html=True)
                pill(rt["icon"] + " " + rt["label"], rt["color"])

            with vis:
                slabel("Live KPIs")
                sf_v = r.get("safety_factor", 1)
                if sim == "Shaft Under Torque":
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Shear Stress", str(r["shear_stress_MPa"]), "MPa", MECH, MECH)
                    with c2: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c3: kpi("Twist Angle", str(round(r["angle_of_twist_deg"], 3)), "deg", XCEL, XCEL)
                    with c4: kpi("Cost", "$" + str(round(r["cost_usd"])), "USD", "#5a6a8a")
                    st.plotly_chart(viz_shaft(r), use_container_width=True)
                elif sim == "Pressure Vessel":
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Hoop Stress", str(r["hoop_stress_MPa"]), "MPa", MECH, MECH)
                    with c2: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c3: kpi("Burst P", str(r["burst_pressure_MPa"]), "MPa", XCEL, XCEL)
                    with c4: kpi("Deformation", str(round(r["radial_deform_mm"], 3)), "mm", "#5a6a8a")
                    if r.get("warning"): bnr(r["warning"], "w")
                    st.plotly_chart(viz_vessel(r), use_container_width=True)
                else:
                    t = r["junction_temp_C"]
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Temp Rise", str(r["temp_rise_C"]), "C", MECH, MECH)
                    with c2: kpi("Junction Temp", str(t), "C", DNGR if t > 85 else XCEL)
                    with c3: kpi("Fin Efficiency", str(r["fin_efficiency_pct"]), "%", GOOD, GOOD)
                    with c4: kpi("Total Area", str(r["total_area_cm2"]), "cm2", "#5a6a8a")
                    if r.get("warning"): bnr(r["warning"], "d")
                    st.plotly_chart(viz_heatsink(r), use_container_width=True)

                slabel("Code Compliance")
                render_compliance(r)
                slabel("AI Reasoning")
                if groq_available():
                    _rpt = run_compliance_check(r)
                    _llm_text = llm_reasoning(r, _rpt)
                    if _llm_text:
                        render_trace(_llm_text.replace("\n", "<br>"))
                    else:
                        render_trace(quick_reasoning(r).replace("\n", "<br>"))
                else:
                    render_trace(quick_reasoning(r).replace("\n", "<br>"))
                    st.caption("Add GROQ_API_KEY env var for AI-powered reasoning")
                slabel("Ask the AI")
                if groq_available():
                    _q = st.text_input("Ask anything about this design",
                                       placeholder="Why is my safety factor low? What happens if I double the diameter?",
                                       key="qa_" + r.get("simulation","x").replace(" ","_"))
                    if _q:
                        with st.spinner("Asking Groq..."):
                            _ans = llm_ask(_q, r)
                        render_trace(_ans.replace("\n","<br>"))
                else:
                    st.caption("Set GROQ_API_KEY to enable AI Q&A")
                with st.expander("Raw JSON"): st.json(r)
                slabel("Export")
                try:
                    pdf_bytes = generate_report(r)
                    fname = r.get("simulation","report").replace(" ","_") + "_report.pdf"
                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_bytes,
                        file_name=fname,
                        mime="application/pdf",
                        key="dl_" + r.get("simulation","x").replace(" ","_") + str(hash(str(r.get("inputs",{})))),
                    )
                except Exception as pdf_err:
                    st.caption("PDF export unavailable: " + str(pdf_err))

        elif mode == "🤖 Optimize":
            slabel("Tell the agent what you need")
            if sim == "Shaft Under Torque":
                bnr("💡 Example: cheapest shaft for 300 Nm torque, SF > 2.0, cost under $200", "p")
                goal   = st.text_input("Your goal", "cheapest shaft, SF > 2.0, cost under $200", key="g_shaft")
                tq_fix = st.slider("Torque N·m (fixed)", 1, 5000, 300, 10, key="otq")
                if st.button("🤖 Run Optimization Agent", key="obtn_shaft"):
                    if groq_available():
                        constraints = llm_parse_goal(goal, sim.lower())
                    else:
                        constraints = parse_goal(goal)
                    obj = constraints.pop("objective", "minimize_cost")
                    with st.spinner("Agent searching design space..."):
                        res = run_optimization_agent("shaft", {"torque_Nm": tq_fix}, constraints, obj)
                    show_opt_results(res, "shaft")

            elif sim == "Pressure Vessel":
                bnr("💡 Example: lightest vessel for 8 MPa, SF > 2.5", "p")
                goal    = st.text_input("Your goal", "lightest vessel, SF > 2.5", key="g_pv")
                prs_fix = st.slider("Pressure MPa (fixed)", 0.1, 30.0, 8.0, 0.1, key="oprs")
                rad_fix = st.slider("Radius mm (fixed)", 50, 2000, 300, 25, key="orad")
                if st.button("🤖 Run Optimization Agent", key="obtn_pv"):
                    if groq_available():
                        constraints = llm_parse_goal(goal, sim.lower())
                    else:
                        constraints = parse_goal(goal)
                    obj = constraints.pop("objective", "minimize_mass")
                    walls = np.arange(2, 80, 2)
                    results = []
                    for mat in mats:
                        for w in walls:
                            try:
                                r2 = sim_pressure_vessel(rad_fix, float(w), prs_fix, mat)
                                r2["cost_usd"] = r2["mass_per_m_kg"] * load_materials()[mat]["cost_per_kg_usd"] * 1.35
                                if _meets_constraints(r2, constraints):
                                    r2["_score"] = _score(r2, obj)
                                    r2["_label"] = mat + " wall=" + str(int(w)) + "mm"
                                    results.append(r2)
                            except Exception:
                                pass
                    results.sort(key=lambda x: x["_score"])
                    n_f = len(results)
                    show_opt_results({
                        "best": results[0] if results else None,
                        "top5": results[:5], "all_feasible": n_f,
                        "tradeoff": str(n_f) + " combinations found." if results else "None found.",
                        "reasoning": "Swept wall thickness 2-80mm x all materials.",
                    }, "pressure_vessel")

            else:
                bnr("💡 Minimize junction temperature across fin configurations", "p")
                pwr_fix = st.slider("Power W (fixed)", 1, 500, 100, 5, key="ohp")
                mat_fix = st.selectbox("Material", ["Aluminum", "Steel"], key="ohm")
                amb_fix = st.slider("Ambient C", 15, 60, 25, 1, key="oha")
                if st.button("🤖 Run Agent", key="obtn_hs"):
                    results = []
                    for fins in range(4, 61, 2):
                        for fh_v in range(10, 101, 5):
                            try:
                                r2 = sim_heat_sink(pwr_fix, fins, fh_v, amb_fix, mat_fix)
                                r2["cost_usd"] = fins * fh_v * 0.002
                                if r2["junction_temp_C"] < 85:
                                    r2["_score"] = r2["junction_temp_C"]
                                    r2["_label"] = str(fins) + " fins x " + str(fh_v) + "mm"
                                    results.append(r2)
                            except Exception:
                                pass
                    results.sort(key=lambda x: x["_score"])
                    bt = str(round(results[0]["junction_temp_C"], 1)) + "C" if results else "none"
                    show_opt_results({
                        "best": results[0] if results else None,
                        "top5": results[:5], "all_feasible": len(results),
                        "tradeoff": "Coolest design: " + bt if results else "No feasible design.",
                        "reasoning": "Searched fin count 4-60 x height 10-100mm.",
                    }, "heat_sink")

        else:  # PARETO
            slabel("Pareto Frontier — Cost vs Mass for all feasible designs")
            bnr("💡 The Pareto frontier shows designs where you cannot improve cost without increasing mass (or vice versa). These are all equally optimal — the choice depends on your priorities.", "p")

            if sim == "Shaft Under Torque":
                tq_p  = st.slider("Torque N·m", 1, 5000, 300, 10, key="ptq")
                sf_p  = st.slider("Minimum SF", 1.0, 4.0, 1.5, 0.1, key="psf")
                if st.button("📈 Generate Pareto Frontier", key="pareto_shaft"):
                    with st.spinner("Mapping design space..."):
                        frontier, all_r = pareto_shaft(tq_p, sf_min=sf_p)
                    c1, c2, c3 = st.columns(3)
                    with c1: kpi("All Feasible", str(len(all_r)), "designs", MECH, MECH)
                    with c2: kpi("Pareto Optimal", str(len(frontier)), "designs", AGNT, AGNT)
                    with c3: kpi("Dominated", str(len(all_r) - len(frontier)), "designs", "#5a6a8a")
                    st.plotly_chart(
                        viz_pareto(frontier, all_r, "cost", "mass_kg", "Cost ($)", "Mass (kg)", MECH),
                        use_container_width=True,
                    )
                    slabel("Pareto frontier designs")
                    for rv in frontier[:6]:
                        c = rv.get("cost_usd", 0)
                        m = rv.get("mass_kg", 0)
                        sf_v = rv.get("safety_factor", 0)
                        rat2 = rv.get("rating", {})
                        st.markdown(
                            "<div class='trow trow-d'>"
                            "<span style='color:#c8d8f0;'>" + rv.get("_label", "") + "</span>"
                            "<span style='color:" + sfc(sf_v) + ";font-family:JetBrains Mono,monospace;'>" + str(round(sf_v, 2)) + "</span>"
                            "<span style='color:#e2e8f8;font-family:JetBrains Mono,monospace;'>$" + str(round(c, 2)) + "</span>"
                            "<span style='color:#8090b0;'>" + str(round(m, 2)) + " kg</span>"
                            "<span style='color:" + rat2.get("color", "#5a6a8a") + ";'>" + rat2.get("icon", "") + " " + rat2.get("label", "") + "</span>"
                            "</div>",
                            unsafe_allow_html=True,
                        )
            else:
                bnr("Pareto analysis available for Shaft Under Torque in this version. More simulations coming in Phase 6.", "w")

    # ══════════════════════════════════════════════════════════════════════════
    #  CIVIL
    # ══════════════════════════════════════════════════════════════════════════
    with tab_c:
        badge("Civil Engineering", CIVIL, "🏛️")
        sim  = st.radio("", ["Beam / Column", "Wind on Building", "Foundation Bearing"],
                        horizontal=True, key="cs")
        mode = st.radio("", ["🔬 Explore", "🤖 Optimize", "📈 Pareto"],
                        horizontal=True, key="cmode")
        st.markdown("<hr>", unsafe_allow_html=True)

        if mode == "🔬 Explore":
            ctrl, vis = st.columns([1, 2.8])
            with ctrl:
                slabel("Parameters")
                if sim == "Beam / Column":
                    mat  = st.selectbox("Material", mats, key="cm")
                    span = st.slider("Span (m)", 1.0, 30.0, 6.0, 0.5, key="csp")
                    w    = st.slider("Width (mm)", 50, 600, 200, 10, key="cw")
                    h    = st.slider("Height (mm)", 100, 800, 400, 10, key="ch")
                    ld   = st.slider("Load (N)", 500, 200000, 5000, 500, key="cl")
                    lt   = st.selectbox("Load type", ["center", "udl"], key="clt")
                    r    = sim_beam_column(span, ld, w, h, mat, lt)
                elif sim == "Wind on Building":
                    hb  = st.slider("Height (m)", 5.0, 300.0, 30.0, 5.0, key="wh")
                    wb  = st.slider("Width (m)", 5.0, 100.0, 15.0, 2.5, key="ww")
                    wnd = st.slider("Wind (km/h)", 30, 300, 150, 10, key="wv")
                    exp = st.selectbox("Exposure", ["B", "C", "D"], key="we")
                    r   = sim_wind_building(hb, wb, wnd, exp)
                else:
                    fw   = st.slider("Footing Width (m)", 0.5, 10.0, 2.5, 0.25, key="fw")
                    fl   = st.slider("Footing Length (m)", 0.5, 10.0, 2.5, 0.25, key="fl")
                    cl   = st.slider("Column Load (kN)", 50, 5000, 800, 50, key="fcl")
                    soil = st.selectbox("Soil",
                           ["Soft Clay", "Stiff Clay", "Loose Sand", "Dense Sand", "Rock"], key="fs")
                    r    = sim_foundation(fw, fl, cl, soil)

                rt = r["rating"]
                st.markdown("<br>", unsafe_allow_html=True)
                pill(rt["icon"] + " " + rt["label"], rt["color"])

            with vis:
                slabel("Live KPIs")
                sf_v = r.get("safety_factor", 1)
                if sim == "Beam / Column":
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Bending Stress", str(r["bending_stress_MPa"]), "MPa", CIVIL, CIVIL)
                    with c2: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c3: kpi("Deflection", str(r["deflection_mm"]), "mm", WARN, WARN)
                    with c4: kpi("Buckling Load", str(r["buckling_load_kN"]), "kN", "#5a6a8a")
                    st.plotly_chart(viz_beam(r), use_container_width=True)
                elif sim == "Wind on Building":
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Design Press", str(round(r["design_pressure_Pa"])), "Pa", CIVIL, CIVIL)
                    with c2: kpi("Base Shear", str(round(r["base_shear_kN"])), "kN", WARN, WARN)
                    with c3: kpi("Overturning", str(round(r["overturning_kNm"])), "kNm", DNGR, DNGR)
                    with c4: kpi("Drift", str(round(r["drift_mm"], 1)), "mm",
                                 GOOD if r["drift_ok"] else DNGR)
                    if not r["drift_ok"]: bnr("❌ Drift exceeds h/400 — stiffen structure", "d")
                    st.plotly_chart(viz_wind(r), use_container_width=True)
                else:
                    s = r["settlement_mm"]
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Bearing Press", str(r["bearing_pressure_kPa"]), "kPa", CIVIL, CIVIL)
                    with c2: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c3: kpi("Allowable", str(r["allowable_kPa"]), "kPa", "#5a6a8a")
                    with c4: kpi("Settlement", str(s), "mm", DNGR if s > 25 else GOOD)
                    if s > 25: bnr("⚠️ Settlement > 25mm — consider pile foundation", "w")
                    st.plotly_chart(viz_foundation(r), use_container_width=True)

                slabel("Code Compliance")
                render_compliance(r)
                slabel("AI Reasoning")
                if groq_available():
                    _rpt = run_compliance_check(r)
                    _llm_text = llm_reasoning(r, _rpt)
                    if _llm_text:
                        render_trace(_llm_text.replace("\n", "<br>"))
                    else:
                        render_trace(quick_reasoning(r).replace("\n", "<br>"))
                else:
                    render_trace(quick_reasoning(r).replace("\n", "<br>"))
                    st.caption("Add GROQ_API_KEY env var for AI-powered reasoning")
                slabel("Ask the AI")
                if groq_available():
                    _q = st.text_input("Ask anything about this design",
                                       placeholder="Why is my safety factor low? What happens if I double the diameter?",
                                       key="qa_" + r.get("simulation","x").replace(" ","_"))
                    if _q:
                        with st.spinner("Asking Groq..."):
                            _ans = llm_ask(_q, r)
                        render_trace(_ans.replace("\n","<br>"))
                else:
                    st.caption("Set GROQ_API_KEY to enable AI Q&A")
                with st.expander("Raw JSON"): st.json(r)
                slabel("Export")
                try:
                    pdf_bytes = generate_report(r)
                    fname = r.get("simulation","report").replace(" ","_") + "_report.pdf"
                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_bytes,
                        file_name=fname,
                        mime="application/pdf",
                        key="dl_" + r.get("simulation","x").replace(" ","_") + str(hash(str(r.get("inputs",{})))),
                    )
                except Exception as pdf_err:
                    st.caption("PDF export unavailable: " + str(pdf_err))

        elif mode == "🤖 Optimize":
            slabel("Tell the agent what you need")
            if sim == "Beam / Column":
                bnr("💡 Example: lightest beam for 10000N load, 6m span, SF > 1.5", "p")
                goal     = st.text_input("Your goal", "lightest beam, SF > 1.5", key="g_beam")
                span_fix = st.slider("Span m (fixed)", 1.0, 20.0, 6.0, 0.5, key="ospan")
                load_fix = st.slider("Load N (fixed)", 500, 100000, 10000, 500, key="oload")
                lt_fix   = st.selectbox("Load type", ["center", "udl"], key="olt")
                if st.button("🤖 Run Optimization Agent", key="obtn_beam"):
                    if groq_available():
                        constraints = llm_parse_goal(goal, sim.lower())
                    else:
                        constraints = parse_goal(goal)
                    obj = constraints.pop("objective", "minimize_mass")
                    with st.spinner("Agent searching..."):
                        res = run_optimization_agent("beam",
                            {"span_m": span_fix, "load_N": load_fix, "load_type": lt_fix},
                            constraints, obj)
                    show_opt_results(res, "beam")
            elif sim == "Wind on Building":
                bnr("💡 Wind analysis is best explored interactively — use Explore mode", "p")
                st.info("Switch to Explore mode to analyse wind loads on your building.")
            else:
                bnr("💡 Example: minimum cost foundation for 1000 kN, Dense Sand, SF > 2.0", "p")
                goal     = st.text_input("Your goal", "minimum cost, SF > 2.0", key="g_found")
                load_fix = st.slider("Column Load kN (fixed)", 50, 5000, 1000, 50, key="ofcl")
                soil_fix = st.selectbox("Soil type",
                           ["Soft Clay", "Stiff Clay", "Loose Sand", "Dense Sand", "Rock"], key="ofs")
                if st.button("🤖 Run Optimization Agent", key="obtn_found"):
                    if groq_available():
                        constraints = llm_parse_goal(goal, sim.lower())
                    else:
                        constraints = parse_goal(goal)
                    obj = constraints.pop("objective", "minimize_cost")
                    with st.spinner("Agent searching..."):
                        res = run_optimization_agent("foundation",
                            {"column_load_kN": load_fix, "soil_type": soil_fix},
                            constraints, obj)
                    show_opt_results(res, "foundation")

        else:  # PARETO
            slabel("Pareto Frontier — Beam Design Space")
            bnr("💡 Find all Pareto-optimal beam designs: no section is better in BOTH cost AND mass simultaneously.", "p")
            span_p = st.slider("Span m", 1.0, 20.0, 6.0, 0.5, key="pspan")
            load_p = st.slider("Load N", 500, 100000, 10000, 500, key="pload")
            sf_p   = st.slider("Minimum SF", 1.0, 4.0, 1.5, 0.1, key="cpcsf")
            lt_p   = st.selectbox("Load type", ["center", "udl"], key="plt")
            if st.button("📈 Generate Pareto Frontier", key="pareto_beam"):
                with st.spinner("Mapping beam design space..."):
                    frontier, all_r = pareto_beam(span_p, load_p, lt_p, sf_min=sf_p)
                c1, c2, c3 = st.columns(3)
                with c1: kpi("All Feasible", str(len(all_r)), "designs", CIVIL, CIVIL)
                with c2: kpi("Pareto Optimal", str(len(frontier)), "designs", AGNT, AGNT)
                with c3: kpi("Dominated", str(len(all_r) - len(frontier)), "designs", "#5a6a8a")
                st.plotly_chart(
                    viz_pareto(frontier, all_r, "cost", "mass_kg", "Cost ($)", "Mass (kg)", CIVIL),
                    use_container_width=True,
                )
                slabel("Pareto frontier designs")
                for rv in frontier[:6]:
                    sf_v = rv.get("safety_factor", 0)
                    c_v  = rv.get("cost_usd", 0)
                    m_v  = rv.get("mass_kg", 0)
                    rat2 = rv.get("rating", {})
                    st.markdown(
                        "<div class='trow trow-d'>"
                        "<span style='color:#c8d8f0;'>" + rv.get("_label", "") + "</span>"
                        "<span style='color:" + sfc(sf_v) + ";font-family:JetBrains Mono,monospace;'>" + str(round(sf_v, 2)) + "</span>"
                        "<span style='color:#e2e8f8;font-family:JetBrains Mono,monospace;'>$" + str(round(c_v, 2)) + "</span>"
                        "<span style='color:#8090b0;'>" + str(round(m_v, 1)) + " kg</span>"
                        "<span style='color:" + rat2.get("color", "#5a6a8a") + ";'>" + rat2.get("icon", "") + " " + rat2.get("label", "") + "</span>"
                        "</div>",
                        unsafe_allow_html=True,
                    )

    # ══════════════════════════════════════════════════════════════════════════
    #  ELECTRICAL
    # ══════════════════════════════════════════════════════════════════════════
    with tab_e:
        badge("Electrical Engineering", ELEC, "⚡")
        sim  = st.radio("", ["Cable Ampacity", "PCB Trace Thermal", "Transformer Core"],
                        horizontal=True, key="es")
        mode = st.radio("", ["🔬 Explore", "🤖 Optimize"],
                        horizontal=True, key="emode")
        st.markdown("<hr>", unsafe_allow_html=True)

        if mode == "🔬 Explore":
            ctrl, vis = st.columns([1, 2.8])
            with ctrl:
                slabel("Parameters")
                if sim == "Cable Ampacity":
                    csz  = st.select_slider("Conductor mm2",
                           options=[1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120],
                           value=16, key="ecsz")
                    clen = st.slider("Length (m)", 1, 500, 50, 5, key="ecl")
                    cur  = st.slider("Current (A)", 1, 400, 63, 1, key="ecc")
                    amb  = st.slider("Ambient (C)", 10, 55, 30, 1, key="eca")
                    ins  = st.selectbox("Insulation", ["XLPE", "PVC", "EPR"], key="eci")
                    r    = sim_cable_ampacity(csz, clen, cur, amb, ins)
                elif sim == "PCB Trace Thermal":
                    tw   = st.slider("Trace Width (mm)", 0.1, 5.0, 2.0, 0.1, key="ptw")
                    cur  = st.slider("Current (A)", 0.1, 20.0, 5.0, 0.1, key="ptc")
                    cuoz = st.selectbox("Copper oz/ft2", [0.5, 1.0, 2.0, 3.0], index=1, key="ptz")
                    amb  = st.slider("Ambient (C)", 15, 85, 25, 5, key="pta")
                    tlen = st.slider("Trace Length (mm)", 5, 500, 100, 5, key="ptl")
                    r    = sim_pcb_trace(tw, cur, cuoz, amb, tlen)
                else:
                    pva  = st.slider("Power (VA)", 100, 100000, 5000, 100, key="tva")
                    frq  = st.selectbox("Frequency (Hz)", [50, 60], key="tfr")
                    pv   = st.slider("Primary V", 110, 11000, 230, 10, key="tpv")
                    tr   = st.slider("Turns Ratio", 0.1, 20.0, 10.0, 0.1, key="ttr")
                    cmat = st.selectbox("Core Material",
                           ["Silicon Steel", "Amorphous Metal", "Ferrite"], key="tcm")
                    r    = sim_transformer(pva, frq, pv, tr, cmat)

                rt = r["rating"]
                st.markdown("<br>", unsafe_allow_html=True)
                pill(rt["icon"] + " " + rt["label"], rt["color"])

            with vis:
                slabel("Live KPIs")
                if sim == "Cable Ampacity":
                    sf_v = r["safety_factor"]
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Rated Current", str(r["rated_current_A"]), "A", ELEC, ELEC)
                    with c2: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c3: kpi("Voltage Drop", str(r["voltage_drop_pct"]), "%",
                                 DNGR if r["voltage_drop_pct"] > 5 else GOOD)
                    with c4: kpi("Power Loss", str(r["power_loss_W"]), "W", WARN, WARN)
                    if r.get("warning"): bnr(r["warning"], "w")
                    st.plotly_chart(viz_cable(r), use_container_width=True)
                elif sim == "PCB Trace Thermal":
                    sf_v = r["safety_factor"]
                    t    = r["trace_temp_C"]
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Trace Temp", str(t), "C", DNGR if t > 85 else ELEC, ELEC)
                    with c2: kpi("Max Current", str(r["max_current_A"]), "A", GOOD, GOOD)
                    with c3: kpi("Safety Factor", str(sf_v), "", sfc(sf_v), sfc(sf_v))
                    with c4: kpi("Power Loss", str(r["power_loss_mW"]), "mW", WARN, WARN)
                    if r.get("warning"): bnr(r["warning"], "d")
                    st.plotly_chart(viz_pcb(r), use_container_width=True)
                else:
                    eff = r["efficiency_pct"]
                    c1, c2, c3, c4 = st.columns(4)
                    with c1: kpi("Efficiency", str(eff), "%", ELEC, ELEC)
                    with c2: kpi("Secondary V", str(r["secondary_voltage_V"]), "V", XCEL, XCEL)
                    with c3: kpi("Core Loss", str(r["core_loss_W"]), "W", WARN, WARN)
                    with c4: kpi("Copper Loss", str(r["copper_loss_W"]), "W", "#5a6a8a")
                    st.plotly_chart(viz_transformer(r), use_container_width=True)

                slabel("Code Compliance")
                render_compliance(r)
                slabel("AI Reasoning")
                if groq_available():
                    _rpt = run_compliance_check(r)
                    _llm_text = llm_reasoning(r, _rpt)
                    if _llm_text:
                        render_trace(_llm_text.replace("\n", "<br>"))
                    else:
                        render_trace(quick_reasoning(r).replace("\n", "<br>"))
                else:
                    render_trace(quick_reasoning(r).replace("\n", "<br>"))
                    st.caption("Add GROQ_API_KEY env var for AI-powered reasoning")
                slabel("Ask the AI")
                if groq_available():
                    _q = st.text_input("Ask anything about this design",
                                       placeholder="Why is my safety factor low? What happens if I double the diameter?",
                                       key="qa_" + r.get("simulation","x").replace(" ","_"))
                    if _q:
                        with st.spinner("Asking Groq..."):
                            _ans = llm_ask(_q, r)
                        render_trace(_ans.replace("\n","<br>"))
                else:
                    st.caption("Set GROQ_API_KEY to enable AI Q&A")
                with st.expander("Raw JSON"): st.json(r)
                slabel("Export")
                try:
                    pdf_bytes = generate_report(r)
                    fname = r.get("simulation","report").replace(" ","_") + "_report.pdf"
                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_bytes,
                        file_name=fname,
                        mime="application/pdf",
                        key="dl_" + r.get("simulation","x").replace(" ","_") + str(hash(str(r.get("inputs",{})))),
                    )
                except Exception as pdf_err:
                    st.caption("PDF export unavailable: " + str(pdf_err))

        else:  # OPTIMIZE
            slabel("Tell the agent what you need")
            if sim == "Cable Ampacity":
                bnr("💡 Example: minimum cost cable for 100A, 50m run, SF > 1.3", "p")
                goal    = st.text_input("Your goal", "minimum cost, SF > 1.3", key="g_cable")
                cur_fix = st.slider("Current A (fixed)", 1, 400, 100, 1, key="ocur")
                len_fix = st.slider("Length m (fixed)", 1, 500, 50, 5, key="olen")
                amb_fix = st.slider("Ambient C", 10, 55, 30, 1, key="oamb")
                if st.button("🤖 Run Optimization Agent", key="obtn_cable"):
                    if groq_available():
                        constraints = llm_parse_goal(goal, sim.lower())
                    else:
                        constraints = parse_goal(goal)
                    obj = constraints.pop("objective", "minimize_cost")
                    with st.spinner("Agent searching cable sizes..."):
                        res = run_optimization_agent("cable",
                            {"length_m": len_fix, "current_A": cur_fix, "ambient_C": amb_fix},
                            constraints, obj)
                    show_opt_results(res, "cable")
            else:
                bnr("💡 Use Explore mode for detailed PCB and Transformer analysis", "p")
                st.info("Switch to Explore mode for interactive analysis.")

    # ══════════════════════════════════════════════════════════════════════════
    #  COMPARE TAB
    # ══════════════════════════════════════════════════════════════════════════
    with tab_cmp:
        badge("Design Comparison", AGNT, "📊")
        bnr("💡 Compare specific designs side by side. Configure each design below, then click Compare.", "p")
        st.markdown("<hr>", unsafe_allow_html=True)

        slabel("Configure designs to compare")
        n_designs = st.radio("Number of designs", [2, 3, 4], horizontal=True, key="n_cmp")

        designs_to_compare = []
        cols_cfg = st.columns(n_designs)

        for i in range(n_designs):
            with cols_cfg[i]:
                st.markdown(
                    "<div style='background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);"
                    "border-radius:12px;padding:16px;margin-bottom:8px;'>"
                    "<div style='font-size:10px;font-weight:700;letter-spacing:2px;color:#5a6a8a;"
                    "margin-bottom:12px;'>DESIGN " + str(i + 1) + "</div>",
                    unsafe_allow_html=True,
                )
                d_type = st.selectbox("Simulation", ["Shaft", "Beam", "Cable"],
                                       key="dtype_" + str(i))
                d_mat  = st.selectbox("Material", mats, key="dmat_" + str(i))

                if d_type == "Shaft":
                    d_dia = st.slider("Diameter mm", 10, 150, 30 + i * 10, 5, key="ddia_" + str(i))
                    d_len = st.slider("Length mm", 100, 2000, 500, 50, key="dlen_" + str(i))
                    d_tq  = st.slider("Torque N·m", 1, 2000, 200, 10, key="dtq_" + str(i))
                    try:
                        dr = sim_shaft_torque(d_dia, d_len, d_tq, d_mat)
                        dr["_label"] = "D" + str(i+1) + ": " + d_mat + " dia=" + str(d_dia) + "mm"
                        designs_to_compare.append(dr)
                    except Exception:
                        pass
                elif d_type == "Beam":
                    d_span = st.slider("Span m", 1.0, 20.0, 6.0, 0.5, key="dspan_" + str(i))
                    d_load = st.slider("Load N", 500, 50000, 5000, 500, key="dload_" + str(i))
                    d_w    = st.slider("Width mm", 50, 400, 100 + i * 50, 25, key="dw_" + str(i))
                    d_h    = st.slider("Height mm", 100, 600, 200 + i * 50, 25, key="dh_" + str(i))
                    try:
                        dr = sim_beam_column(d_span, d_load, d_w, d_h, d_mat, "center")
                        dr["_label"] = "D" + str(i+1) + ": " + d_mat + " " + str(d_w) + "x" + str(d_h) + "mm"
                        designs_to_compare.append(dr)
                    except Exception:
                        pass
                else:  # Cable
                    d_sz  = st.select_slider("Size mm2", options=[1.5, 2.5, 4, 6, 10, 16, 25, 35, 50],
                                              value=[6, 10, 16, 25][i % 4], key="dsz_" + str(i))
                    d_len2 = st.slider("Length m", 1, 200, 50, 5, key="dclen_" + str(i))
                    d_cur  = st.slider("Current A", 1, 200, 40 + i * 10, 1, key="dcur_" + str(i))
                    try:
                        dr = sim_cable_ampacity(d_sz, d_len2, d_cur, 30, "XLPE")
                        dr["cost_usd"]  = d_sz * d_len2 * 0.08
                        dr["mass_kg"]   = d_sz * d_len2 * 8.9e-3
                        dr["_label"]    = "D" + str(i+1) + ": " + str(d_sz) + "mm2 " + str(d_len2) + "m"
                        designs_to_compare.append(dr)
                    except Exception:
                        pass

                st.markdown("</div>", unsafe_allow_html=True)

        if st.button("📊 Compare Designs", key="run_compare"):
            if len(designs_to_compare) >= 2:
                slabel("Side-by-side comparison")
                show_comparison(designs_to_compare)
            else:
                bnr("Could not compute all designs — check inputs", "w")


if __name__ == "__main__":
    main()
