"""
SimAgent — Phase 1: 3D Visualization Engine
Generates interactive HTML files showing:
  - Stress distribution heatmap (3D surface)
  - Deflection curve (3D surface)
  - Wind pressure overlay (arrows on beam)
  - Hot zones in RED when stress is high
  - KPI dashboard in title

Run: python physics/visualizer.py
Outputs: outputs/viz_<material>_<diameter>mm.html
2026 | Plotly 6.6.0 | Free | No APIs
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from physics.engine import run_full_analysis, get_section_properties


# ── Colour helpers ─────────────────────────────────────────────────────────────
def _stress_color(ratio: float) -> str:
    """ratio = sigma / yield  → 0..1+.  Returns a CSS hex colour."""
    r = min(ratio, 1.0)
    red   = int(255 * r)
    blue  = int(255 * (1.0 - r))
    return f"rgb({red},0,{blue})"


# ── Build stress surface data ──────────────────────────────────────────────────
def _stress_surface(span_m, diameter_mm, sigma_max_MPa, yield_MPa):
    """
    Stress varies linearly through the cross-section height (bending).
    Along the span it peaks at mid-span for a center-loaded beam.
    Returns X, Y, Z arrays and a surfacecolor array.
    """
    nx, nz   = 40, 20
    xs       = np.linspace(0, span_m, nx)
    d        = diameter_mm / 1000.0
    zs       = np.linspace(-d / 2, d / 2, nz)

    X, Z     = np.meshgrid(xs, zs)

    # Bending stress profile:
    #  sigma(x, z) = sigma_max * (z / c) * shape(x)
    #  shape(x)    = 4*(x/L)*(1-x/L)   peaks at mid-span
    c         = d / 2
    shape_x   = 4 * (xs / span_m) * (1 - xs / span_m)    # (nx,)
    shape_mat = np.tile(shape_x, (nz, 1))                  # (nz, nx)
    z_ratio   = (Z / c)                                    # -1 … +1

    Stress    = sigma_max_MPa * z_ratio * shape_mat        # signed MPa

    # Y = 0 plane (front face of beam slice)
    Y = np.zeros_like(X)

    return X, Y, Z, Stress


# ── Build deflection surface ───────────────────────────────────────────────────
def _deflection_surface(span_m, diameter_mm, delta_max_mm, scale=50):
    """
    Deflection is parabolic for a centre-loaded simply-supported beam.
    We exaggerate by `scale` so it's visible.
    """
    nx, ny   = 40, 10
    xs       = np.linspace(0, span_m, nx)
    d        = diameter_mm / 1000.0
    ys       = np.linspace(-d / 2, d / 2, ny)

    X, Y     = np.meshgrid(xs, ys)

    # Deflection shape: w(x) = delta_max * 4*(x/L)*(1-x/L)
    w_x      = delta_max_mm * 4 * (xs / span_m) * (1 - xs / span_m)
    W        = np.tile(w_x, (ny, 1)) * scale   # exaggerated

    return X, Y, W


# ── Wind arrows ────────────────────────────────────────────────────────────────
def _wind_arrows(span_m, diameter_mm, wind_force_N):
    """Return a list of Scatter3d traces showing wind pressure arrows."""
    d          = diameter_mm / 1000.0
    n_arrows   = 6
    xs         = np.linspace(span_m * 0.1, span_m * 0.9, n_arrows)
    arrow_len  = min(d * 3, 0.3)   # scale with section size

    traces = []
    for x in xs:
        # Shaft of the arrow (line)
        traces.append(go.Scatter3d(
            x=[x - arrow_len, x],
            y=[d, d],
            z=[0, 0],
            mode="lines",
            line=dict(color="cyan", width=4),
            showlegend=False,
            hovertemplate=f"Wind force: {wind_force_N:.0f} N<extra></extra>",
        ))
        # Tip of the arrow (diamond marker)
        traces.append(go.Scatter3d(
            x=[x],
            y=[d],
            z=[0],
            mode="markers",
            marker=dict(size=5, color="cyan", symbol="diamond"),
            showlegend=False,
            hovertemplate=f"Wind force: {wind_force_N:.0f} N<extra></extra>",
        ))
    return traces


# ── Master visualiser ──────────────────────────────────────────────────────────
def build_visualization(result: dict, output_dir: str = "outputs") -> str:
    """
    Takes a run_full_analysis() result dict.
    Returns the path to the saved HTML file.
    """
    inp      = result["inputs"]
    span     = inp["span_m"]
    dia      = inp["diameter_mm"]
    mat      = inp["material"]
    wind_kmh = inp["wind_speed_kmh"]

    sig_max  = result["structural"]["sigma_max_MPa"]
    delta    = result["structural"]["delta_max_mm"]
    sf       = result["combined_safety_factor"]
    cost     = result["cost"]["total_cost_usd"]
    rating   = result["rating"]
    wind_N   = result["wind"]["wind_force_N"]
    yield_MPa = sig_max * sf   # back-calculate yield

    # ── Subplot layout ─────────────────────────────────────────────────────────
    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "scene"}, {"type": "scene"}]],
        subplot_titles=(
            f"📊 Stress Distribution  (max {sig_max:.1f} MPa)",
            f"🔧 Deflection + Wind  (max {delta:.2f} mm × 50 scale)",
        ),
        horizontal_spacing=0.05,
    )

    # ── LEFT: stress surface ───────────────────────────────────────────────────
    X, Y, Z, Stress = _stress_surface(span, dia, sig_max, yield_MPa)

    # Hot-zone mask: |stress| > 80% of max → surfaces go bright red
    hot_threshold = 0.80 * sig_max
    hot_mask      = np.abs(Stress) > hot_threshold

    fig.add_trace(
        go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=Stress,
            colorscale=[
                [0.0,  "blue"],
                [0.4,  "royalblue"],
                [0.5,  "white"],
                [0.7,  "orange"],
                [0.85, "red"],
                [1.0,  "darkred"],
            ],
            cmin=-sig_max,
            cmax= sig_max,
            colorbar=dict(
                title=dict(text="Stress (MPa)", side="right"),
                x=0.44,
                thickness=15,
            ),
            name="Stress",
            hovertemplate=(
                "x: %{x:.2f} m<br>"
                "z: %{z:.3f} m<br>"
                "Stress: %{surfacecolor:.1f} MPa<extra></extra>"
            ),
        ),
        row=1, col=1,
    )

    # Hot-zone overlay (semi-transparent red layer at extreme fibres)
    d_m = dia / 1000.0
    for z_extreme in [d_m / 2, -d_m / 2]:
        xs_hot = np.linspace(0.35 * span, 0.65 * span, 10)
        ys_hot = np.linspace(-d_m * 0.1, d_m * 0.1, 4)
        Xh, Yh = np.meshgrid(xs_hot, ys_hot)
        Zh = np.full_like(Xh, z_extreme)
        fig.add_trace(
            go.Surface(
                x=Xh, y=Yh, z=Zh,
                colorscale=[[0, "rgba(255,0,0,0.55)"], [1, "rgba(255,0,0,0.55)"]],
                showscale=False,
                name="🔴 Hot Zone",
                hovertemplate="⚠️ High stress zone<extra></extra>",
            ),
            row=1, col=1,
        )

    # ── RIGHT: deflection + wind ───────────────────────────────────────────────
    Xd, Yd, Wd = _deflection_surface(span, dia, delta)

    fig.add_trace(
        go.Surface(
            x=Xd, y=Yd, z=Wd,
            colorscale="Viridis",
            colorbar=dict(
                title=dict(text="Deflection ×50 (mm)", side="right"),
                x=1.0,
                thickness=15,
            ),
            opacity=0.85,
            name="Deflection",
            hovertemplate="x: %{x:.2f} m<br>Deflection: %{z:.1f} mm (scaled)<extra></extra>",
        ),
        row=1, col=2,
    )

    # Wind arrows on right panel
    for trace in _wind_arrows(span, dia, wind_N):
        fig.add_trace(trace, row=1, col=2)

    # ── Safety factor colour band in title ────────────────────────────────────
    sf_colour = "#00cc44" if sf >= 2.2 else ("#ffaa00" if sf >= 1.5 else "#ff3333")
    rating_str = f"{rating['color']} {rating['rating']}"

    # ── Layout ────────────────────────────────────────────────────────────────
    fig.update_layout(
        title=dict(
            text=(
                f"🏗️  SimAgent — {mat}  ⌀{dia} mm  |  Span {span} m  |  "
                f"Wind {wind_kmh} km/h<br>"
                f"<sup>"
                f"<span style='color:{sf_colour}'>Safety Factor: {sf}</span>  ·  "
                f"Combined Stress: {result['combined_stress_MPa']} MPa  ·  "
                f"Cost: ${cost:,.2f}  ·  "
                f"Hurricane: {rating_str}  ·  "
                f"Mass: {result['cost']['mass_kg']} kg"
                f"</sup>"
            ),
            font=dict(size=17),
            x=0.5,
            xanchor="center",
        ),
        scene=dict(
            xaxis_title="Span (m)",
            yaxis_title="Width (m)",
            zaxis_title="Height (m)",
            aspectmode="manual",
            aspectratio=dict(x=2.5, y=0.5, z=0.5),
            camera=dict(eye=dict(x=1.6, y=1.4, z=0.9)),
            bgcolor="rgb(15,15,25)",
        ),
        scene2=dict(
            xaxis_title="Span (m)",
            yaxis_title="Width (m)",
            zaxis_title="Deflection ×50",
            aspectmode="manual",
            aspectratio=dict(x=2.5, y=0.5, z=1.0),
            camera=dict(eye=dict(x=1.6, y=1.4, z=0.9)),
            bgcolor="rgb(15,15,25)",
        ),
        paper_bgcolor="rgb(18,18,30)",
        plot_bgcolor ="rgb(18,18,30)",
        font=dict(color="white", family="Inter, Arial, sans-serif"),
        width=1500,
        height=720,
        margin=dict(l=20, r=20, t=110, b=20),
    )

    # ── Save ───────────────────────────────────────────────────────────────────
    os.makedirs(output_dir, exist_ok=True)
    filename = f"viz_{mat.replace(' ', '_')}_{dia}mm.html"
    filepath = os.path.join(output_dir, filename)
    fig.write_html(filepath, include_plotlyjs="cdn")
    return filepath


# ── CLI demo ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 58)
    print("  SimAgent — Phase 1: 3D Visualizer")
    print("  2026 | Plotly 6.6 | Free | No APIs")
    print("=" * 58)

    cases = [
        ("Steel",        30,  120),
        ("Steel",        60,  120),
        ("Aluminum",     60,  150),
        ("Carbon Fiber", 40,  180),
    ]

    out_dir = os.path.join(os.path.dirname(__file__), '..', 'outputs')

    for mat, dia, wind in cases:
        result = run_full_analysis(5.0, 10000, dia, mat, wind)
        path   = build_visualization(result, out_dir)
        rt     = result["rating"]
        print(f"\n  {mat} ⌀{dia}mm | {wind} km/h")
        print(f"  SF={result['combined_safety_factor']} | "
              f"Cost=${result['cost']['total_cost_usd']:,.2f} | "
              f"{rt['color']} {rt['rating']}")
        print(f"  → {path}")

    print(f"\n{'='*58}")
    print("  ✅ Phase 1 complete — open HTML files in browser")
    print("=" * 58)
