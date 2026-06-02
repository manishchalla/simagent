"""
SimAgent - Physics Engine
Phase 0: Structural + Wind + Cost Analysis
2026 | Free | No APIs | No LLM
"""

import numpy as np
import pandas as pd
import os


# ── Material Database ──────────────────────────────────────────────────────────
def load_materials():
    """Load material properties from CSV"""
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'materials.csv')
    df = pd.read_csv(csv_path)
    return df.set_index('material').to_dict(orient='index')


# ── Geometry Calculator ────────────────────────────────────────────────────────
def get_section_properties(diameter_mm: float):
    """
    Circular rod cross-section properties.
    diameter_mm: rod diameter in millimeters
    """
    d = diameter_mm / 1000.0  # mm → meters
    area   = np.pi * d**2 / 4
    I      = np.pi * d**4 / 64   # moment of inertia
    c      = d / 2               # distance to extreme fiber
    return {"area_m2": area, "I_m4": I, "c_m": c, "diameter_m": d}


# ── Structural Analysis (Euler-Bernoulli) ──────────────────────────────────────
def structural_analysis(span_m, point_load_N, diameter_mm, material, materials_db):
    """
    Simply supported beam with center point load.
    Returns stress, deflection, safety factor.
    """
    props          = materials_db[material]
    E              = props["E_GPa"] * 1e9
    yield_strength = props["yield_MPa"] * 1e6

    section = get_section_properties(diameter_mm)
    I, c    = section["I_m4"], section["c_m"]

    M_max       = point_load_N * span_m / 4
    sigma_max   = M_max * c / I
    delta_max   = (point_load_N * span_m**3) / (48 * E * I)
    safety_factor = yield_strength / sigma_max if sigma_max > 0 else 999.0

    return {
        "sigma_max_MPa":  round(sigma_max / 1e6, 3),
        "delta_max_mm":   round(delta_max * 1000, 4),
        "safety_factor":  round(safety_factor, 2),
        "M_max_Nm":       round(M_max, 2),
        "I_m4":           I,
    }


# ── Wind Load Analysis ─────────────────────────────────────────────────────────
def wind_analysis(span_m, diameter_mm, wind_speed_kmh, material, materials_db):
    """
    Wind pressure on cylindrical rod using drag formula.
    F_wind = 0.5 * rho * v^2 * Cd * A
    """
    rho_air        = 1.225          # kg/m³ sea-level air density
    Cd             = 1.2            # drag coefficient for cylinder
    v              = wind_speed_kmh / 3.6
    diameter_m     = diameter_mm / 1000.0
    projected_area = span_m * diameter_m

    F_wind = 0.5 * rho_air * v**2 * Cd * projected_area

    wind_struct = structural_analysis(
        span_m, F_wind, diameter_mm, material, materials_db
    )

    return {
        "wind_speed_kmh":    wind_speed_kmh,
        "wind_force_N":      round(F_wind, 2),
        "wind_stress_MPa":   round(wind_struct["sigma_max_MPa"], 3),
        "wind_deflection_mm": round(wind_struct["delta_max_mm"], 4),
        "wind_safety_factor": wind_struct["safety_factor"],
    }


# ── Combined Load Analysis ─────────────────────────────────────────────────────
def combined_analysis(span_m, point_load_N, diameter_mm, material,
                      wind_speed_kmh, materials_db):
    """Superposition of structural + wind loads (worst case)."""
    structural = structural_analysis(
        span_m, point_load_N, diameter_mm, material, materials_db
    )
    wind = wind_analysis(
        span_m, diameter_mm, wind_speed_kmh, material, materials_db
    )

    combined_stress = structural["sigma_max_MPa"] + wind["wind_stress_MPa"]
    yield_MPa       = materials_db[material]["yield_MPa"]
    combined_sf     = yield_MPa / combined_stress if combined_stress > 0 else 999.0

    return {
        "structural":             structural,
        "wind":                   wind,
        "combined_stress_MPa":    round(combined_stress, 2),
        "combined_safety_factor": round(combined_sf, 2),
    }


# ── Cost Calculator ────────────────────────────────────────────────────────────
def calculate_cost(span_m, diameter_mm, material, materials_db):
    """
    Manufacturing cost = volume × density × cost_per_kg + 35% fabrication overhead
    """
    d          = diameter_mm / 1000.0
    volume_m3  = np.pi * (d / 2)**2 * span_m
    props      = materials_db[material]
    mass_kg    = volume_m3 * props["density_kg_m3"]
    raw_cost   = mass_kg * props["cost_per_kg_usd"]
    total_cost = raw_cost * 1.35   # 35% fabrication overhead

    return {
        "volume_m3":      round(volume_m3, 6),
        "mass_kg":        round(mass_kg, 2),
        "raw_cost_usd":   round(raw_cost, 2),
        "total_cost_usd": round(total_cost, 2),
    }


# ── Hurricane Rating ───────────────────────────────────────────────────────────
def get_hurricane_rating(combined_safety_factor: float, wind_speed_kmh: float):
    """
    Saffir-Simpson scale mapped to structural safety factors.
    Cat | Wind (km/h) | Min SF
      1 | 119-153     | 1.5
      2 | 154-177     | 1.8
      3 | 178-208     | 2.2
      4 | 209-251     | 2.8
      5 | >252        | 3.5
    """
    sf = combined_safety_factor

    if sf < 1.0:
        return {"rating": "FAIL",       "category": 0, "color": "🔴",
                "description": "Structure fails — unsafe for any wind load"}
    elif sf < 1.5:
        return {"rating": "Marginal",   "category": 0, "color": "🟠",
                "description": "Below Cat 1 — redesign required"}
    elif sf < 1.8:
        return {"rating": "Category 1", "category": 1, "color": "🟡",
                "description": "Certified for 119–153 km/h winds"}
    elif sf < 2.2:
        return {"rating": "Category 2", "category": 2, "color": "🟡",
                "description": "Certified for 154–177 km/h winds"}
    elif sf < 2.8:
        return {"rating": "Category 3", "category": 3, "color": "🟢",
                "description": "Certified for 178–208 km/h winds"}
    elif sf < 3.5:
        return {"rating": "Category 4", "category": 4, "color": "🟢",
                "description": "Certified for 209–251 km/h winds"}
    else:
        return {"rating": "Category 5", "category": 5, "color": "🟢",
                "description": "Certified for 252+ km/h winds"}


# ── Master Entry Point ─────────────────────────────────────────────────────────
def run_full_analysis(span_m, point_load_N, diameter_mm, material, wind_speed_kmh):
    """
    Single function that runs everything.
    All future phases call this one function.
    """
    materials_db = load_materials()

    if material not in materials_db:
        available = list(materials_db.keys())
        raise ValueError(f"Material '{material}' not found. Available: {available}")

    combined = combined_analysis(
        span_m, point_load_N, diameter_mm, material, wind_speed_kmh, materials_db
    )
    cost   = calculate_cost(span_m, diameter_mm, material, materials_db)
    rating = get_hurricane_rating(combined["combined_safety_factor"], wind_speed_kmh)

    return {
        "inputs": {
            "span_m":         span_m,
            "point_load_N":   point_load_N,
            "diameter_mm":    diameter_mm,
            "material":       material,
            "wind_speed_kmh": wind_speed_kmh,
        },
        "structural":             combined["structural"],
        "wind":                   combined["wind"],
        "combined_stress_MPa":    combined["combined_stress_MPa"],
        "combined_safety_factor": combined["combined_safety_factor"],
        "cost":                   cost,
        "rating":                 rating,
    }


# ── Quick Terminal Demo ────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 58)
    print("  SimAgent Physics Engine — Phase 0")
    print("  2026 | Free | No APIs")
    print("=" * 58)

    cases = [
        ("Steel",        30,  120),
        ("Steel",        60,  120),
        ("Aluminum",     60,  120),
        ("Carbon Fiber", 40,  180),
    ]

    for mat, dia, wind in cases:
        r = run_full_analysis(5.0, 1000, dia, mat, wind)
        rt = r["rating"]
        print(f"\n{'─'*58}")
        print(f"  {mat} | ⌀{dia}mm | {wind} km/h wind")
        print(f"{'─'*58}")
        print(f"  Structural Stress  : {r['structural']['sigma_max_MPa']:.1f} MPa")
        print(f"  Wind Stress        : {r['wind']['wind_stress_MPa']:.2f} MPa")
        print(f"  Combined Stress    : {r['combined_stress_MPa']} MPa")
        print(f"  Safety Factor      : {r['combined_safety_factor']}")
        print(f"  Deflection         : {r['structural']['delta_max_mm']:.2f} mm")
        print(f"  Mass               : {r['cost']['mass_kg']} kg")
        print(f"  Total Cost         : ${r['cost']['total_cost_usd']:,.2f}")
        print(f"  Hurricane Rating   : {rt['color']} {rt['rating']}")
        print(f"  Certification      : {rt['description']}")

    print(f"\n{'='*58}")
    print("  ✅ Phase 0 complete")
    print("=" * 58)
