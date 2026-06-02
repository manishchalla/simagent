"""
SimAgent — Phase 3: Multi-Domain Physics Engine
Covers Mechanical, Civil, and Electrical engineering simulations.
All calculations use standard engineering formulas — no hardcoded results.
2026 | Free | No APIs
"""

import numpy as np
import os
import pandas as pd


# ── Material database (shared across domains) ──────────────────────────────────
def load_materials():
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'materials.csv')
    df = pd.read_csv(csv_path)
    return df.set_index('material').to_dict(orient='index')


# ══════════════════════════════════════════════════════════════════════════════
#  MECHANICAL ENGINEERING SIMULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def sim_shaft_torque(diameter_mm: float, length_mm: float,
                     torque_Nm: float, material: str) -> dict:
    """
    Solid circular shaft under torsion.
    Formulas: τ = T·c/J   |   φ = T·L / (G·J)
    G (shear modulus) ≈ E / (2*(1+ν))  ν≈0.3 for metals
    """
    db  = load_materials()
    if material not in db:
        raise ValueError(f"Unknown material: {material}")

    d   = diameter_mm / 1000.0
    L   = length_mm   / 1000.0
    E   = db[material]["E_GPa"] * 1e9
    G   = E / (2 * 1.3)                    # shear modulus (ν=0.3)

    J   = np.pi * d**4 / 32               # polar moment of inertia
    c   = d / 2                            # outer radius

    tau_max   = torque_Nm * c / J         # max shear stress (Pa)
    phi_deg   = np.degrees(torque_Nm * L / (G * J))   # angle of twist

    # Yield in shear ≈ 0.577 × yield tensile (von Mises)
    yield_shear_MPa = 0.577 * db[material]["yield_MPa"]
    safety_factor   = yield_shear_MPa / (tau_max / 1e6) if tau_max > 0 else 999.0

    # Fatigue life estimate (simplified S-N): Nf ∝ (Su/tau)^b, b≈-0.1
    Su_MPa = db[material]["yield_MPa"] * 1.25   # approx UTS
    Se_MPa = Su_MPa * 0.5                        # endurance limit
    if tau_max / 1e6 < Se_MPa:
        fatigue_life = "Infinite (below endurance limit)"
    else:
        Nf = int((Se_MPa / (tau_max / 1e6)) ** 10 * 1e6)
        fatigue_life = f"{Nf:,} cycles"

    mass_kg = (np.pi * (d/2)**2 * L) * db[material]["density_kg_m3"]
    cost    = mass_kg * db[material]["cost_per_kg_usd"] * 1.35

    return {
        "simulation":        "Shaft Under Torque",
        "domain":            "Mechanical",
        "shear_stress_MPa":  round(tau_max / 1e6, 2),
        "angle_of_twist_deg": round(phi_deg, 4),
        "safety_factor":     round(safety_factor, 2),
        "yield_shear_MPa":   round(yield_shear_MPa, 1),
        "fatigue_life":      fatigue_life,
        "mass_kg":           round(mass_kg, 3),
        "cost_usd":          round(cost, 2),
        "inputs": {
            "diameter_mm": diameter_mm, "length_mm": length_mm,
            "torque_Nm": torque_Nm, "material": material,
        },
        "rating": _mech_rating(safety_factor),
    }


def sim_pressure_vessel(radius_mm: float, wall_mm: float,
                        pressure_MPa: float, material: str) -> dict:
    """
    Thin-walled cylindrical pressure vessel.
    Hoop stress σ_h = p·r/t   |   Axial stress σ_a = p·r/(2t)
    Thin-wall valid when r/t > 10.
    """
    db  = load_materials()
    r   = radius_mm / 1000.0
    t   = wall_mm   / 1000.0
    p   = pressure_MPa * 1e6
    E   = db[material]["E_GPa"] * 1e9

    hoop_stress  = p * r / t                     # Pa — governs
    axial_stress = p * r / (2 * t)               # Pa
    radial_deform_mm = (p * r**2) / (E * t) * 1000  # mm

    yield_Pa      = db[material]["yield_MPa"] * 1e6
    safety_factor = yield_Pa / hoop_stress if hoop_stress > 0 else 999.0
    burst_pressure_MPa = pressure_MPa * safety_factor

    thin_wall_ok  = (r / t) > 10
    warning       = "" if thin_wall_ok else "⚠️ r/t < 10 — thick-wall equations required"

    mass_per_m_kg = 2 * np.pi * r * t * 1.0 * db[material]["density_kg_m3"]
    cost_per_m    = mass_per_m_kg * db[material]["cost_per_kg_usd"] * 1.35

    return {
        "simulation":           "Pressure Vessel",
        "domain":               "Mechanical",
        "hoop_stress_MPa":      round(hoop_stress  / 1e6, 2),
        "axial_stress_MPa":     round(axial_stress / 1e6, 2),
        "radial_deform_mm":     round(radial_deform_mm, 4),
        "safety_factor":        round(safety_factor, 2),
        "burst_pressure_MPa":   round(burst_pressure_MPa, 2),
        "thin_wall_valid":      thin_wall_ok,
        "warning":              warning,
        "mass_per_m_kg":        round(mass_per_m_kg, 3),
        "cost_per_m_usd":       round(cost_per_m, 2),
        "inputs": {
            "radius_mm": radius_mm, "wall_mm": wall_mm,
            "pressure_MPa": pressure_MPa, "material": material,
        },
        "rating": _mech_rating(safety_factor),
    }


def sim_heat_sink(power_W: float, fin_count: int,
                  fin_height_mm: float, base_temp_C: float,
                  material: str) -> dict:
    """
    Simplified heat sink thermal analysis.
    Thermal resistance Rth = 1 / (h·A_total)
    h (convection coeff) ≈ 25 W/m²K (natural), 80 W/m²K (forced)
    ΔT = P × Rth
    """
    # Thermal conductivity (W/mK) — add to material db mapping
    k_map = {"Steel": 50, "Aluminum": 205, "Titanium": 22, "Carbon Fiber": 120}
    k     = k_map.get(material, 50)
    h     = 80.0              # W/m²K forced convection (fan assumed)

    fin_h = fin_height_mm / 1000.0
    fin_w = 0.002             # 2mm fin thickness (fixed reasonable value)
    fin_L = 0.100             # 100mm fin length (fixed)

    # Fin efficiency
    m      = np.sqrt(2 * h / (k * fin_w))
    eta_f  = np.tanh(m * fin_h) / (m * fin_h) if m * fin_h > 0 else 1.0

    # Total heat transfer area
    A_fin  = 2 * fin_h * fin_L          # both sides of one fin
    A_base = fin_L * (fin_count * (fin_w + 0.003))  # base between fins
    A_total = (fin_count * A_fin * eta_f) + A_base

    Rth          = 1.0 / (h * A_total)          # °C/W
    delta_T      = power_W * Rth                # °C rise
    junction_T   = base_temp_C + delta_T        # final junction temp

    max_temp_C   = 85.0                         # typical electronics limit
    safety_factor = max_temp_C / junction_T if junction_T > 0 else 999.0

    return {
        "simulation":         "Heat Sink Thermal",
        "domain":             "Mechanical",
        "thermal_resistance": round(Rth, 4),
        "temp_rise_C":        round(delta_T, 2),
        "junction_temp_C":    round(junction_T, 2),
        "fin_efficiency_pct": round(eta_f * 100, 1),
        "total_area_cm2":     round(A_total * 10000, 2),
        "safety_factor":      round(safety_factor, 2),
        "warning":            "⚠️ Junction temp exceeds 85°C limit!" if junction_T > 85 else "",
        "inputs": {
            "power_W": power_W, "fin_count": fin_count,
            "fin_height_mm": fin_height_mm, "base_temp_C": base_temp_C,
            "material": material,
        },
        "rating": _thermal_rating(junction_T),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  CIVIL ENGINEERING SIMULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def sim_beam_column(span_m: float, load_N: float,
                    width_mm: float, height_mm: float,
                    material: str, load_type: str = "center") -> dict:
    """
    Rectangular beam/column — Euler-Bernoulli.
    load_type: 'center' | 'udl' (uniformly distributed load)
    """
    db  = load_materials()
    E   = db[material]["E_GPa"] * 1e9
    fy  = db[material]["yield_MPa"] * 1e6
    b   = width_mm  / 1000.0
    h   = height_mm / 1000.0

    I   = b * h**3 / 12
    c   = h / 2
    A   = b * h

    if load_type == "udl":
        w       = load_N / span_m                        # N/m
        M_max   = w * span_m**2 / 8
        delta   = (5 * w * span_m**4) / (384 * E * I)
    else:
        M_max   = load_N * span_m / 4
        delta   = (load_N * span_m**3) / (48 * E * I)

    sigma_max     = M_max * c / I
    safety_factor = fy / sigma_max if sigma_max > 0 else 999.0

    # Euler buckling (column mode)
    Pcr  = (np.pi**2 * E * I) / span_m**2
    slenderness = span_m / np.sqrt(I / A)

    mass_kg  = A * span_m * db[material]["density_kg_m3"]
    cost_usd = mass_kg * db[material]["cost_per_kg_usd"] * 1.35

    return {
        "simulation":        "Beam / Column",
        "domain":            "Civil",
        "bending_stress_MPa": round(sigma_max / 1e6, 2),
        "deflection_mm":      round(delta * 1000, 3),
        "safety_factor":      round(safety_factor, 2),
        "buckling_load_kN":   round(Pcr / 1000, 1),
        "slenderness_ratio":  round(slenderness, 1),
        "mass_kg":            round(mass_kg, 2),
        "cost_usd":           round(cost_usd, 2),
        "inputs": {
            "span_m": span_m, "load_N": load_N,
            "width_mm": width_mm, "height_mm": height_mm,
            "material": material, "load_type": load_type,
        },
        "rating": _civil_rating(safety_factor),
    }


def sim_wind_building(height_m: float, width_m: float,
                      wind_speed_kmh: float, exposure: str = "B") -> dict:
    """
    Wind load on a rectangular building (ASCE 7 simplified).
    Exposure B = suburban, C = open terrain, D = coastal.
    Base shear, overturning moment, drift estimate.
    """
    rho   = 1.225          # kg/m³ air
    v     = wind_speed_kmh / 3.6

    # Exposure factor Kz (simplified)
    Kz_map = {"B": 0.70, "C": 0.85, "D": 1.03}
    Kz     = Kz_map.get(exposure, 0.85)

    Cp     = 0.8           # windward pressure coeff
    G      = 0.85          # gust factor

    # Design wind pressure
    qz     = 0.5 * rho * v**2 * Kz   # Pa
    p_net  = qz * G * Cp              # net design pressure (Pa)

    # Forces
    A_wall      = height_m * width_m
    base_shear  = p_net * A_wall            # N (total lateral force)
    overturning = base_shear * height_m / 2 # N·m (at base)

    # Drift (approximate: assume concrete frame, stiffness ∝ width³)
    EI_approx   = 30e9 * (width_m * 0.3**3 / 12)  # simplified concrete
    drift_mm    = (base_shear * height_m**3) / (3 * EI_approx) * 1000

    drift_ratio = (drift_mm / 1000) / height_m
    drift_limit = 1 / 400.0           # ASCE limit h/400
    drift_ok    = drift_ratio < drift_limit

    return {
        "simulation":          "Wind on Building",
        "domain":              "Civil",
        "design_pressure_Pa":  round(p_net, 1),
        "base_shear_kN":       round(base_shear / 1000, 1),
        "overturning_kNm":     round(overturning / 1000, 1),
        "drift_mm":            round(drift_mm, 1),
        "drift_ratio":         f"h/{int(1/drift_ratio)}" if drift_ratio > 0 else "—",
        "drift_ok":            drift_ok,
        "wind_category":       _wind_category(wind_speed_kmh),
        "inputs": {
            "height_m": height_m, "width_m": width_m,
            "wind_speed_kmh": wind_speed_kmh, "exposure": exposure,
        },
        "rating": _wind_building_rating(drift_ok, wind_speed_kmh),
    }


def sim_foundation(footing_width_m: float, footing_length_m: float,
                   column_load_kN: float, soil_type: str) -> dict:
    """
    Shallow footing bearing pressure check.
    Soil bearing capacity from standard geotechnical tables.
    """
    qa_map = {               # allowable bearing capacity kPa
        "Soft Clay":    50,
        "Stiff Clay":  150,
        "Loose Sand":  100,
        "Dense Sand":  300,
        "Rock":       1000,
    }
    qa = qa_map.get(soil_type, 150)   # kPa

    A         = footing_width_m * footing_length_m   # m²
    q_actual  = (column_load_kN * 1000) / (A * 1000) # kPa
    safety_factor = qa / q_actual if q_actual > 0 else 999.0

    # Settlement estimate (simplified elastic)
    Es_map = {"Soft Clay": 5e6, "Stiff Clay": 20e6,
              "Loose Sand": 15e6, "Dense Sand": 50e6, "Rock": 500e6}
    Es      = Es_map.get(soil_type, 20e6)
    nu      = 0.35
    Iw      = 0.82    # influence factor for flexible footing
    settlement_mm = (q_actual * 1000 * footing_width_m *
                     (1 - nu**2) * Iw / Es) * 1000

    return {
        "simulation":        "Foundation Bearing",
        "domain":            "Civil",
        "bearing_pressure_kPa": round(q_actual, 1),
        "allowable_kPa":     qa,
        "safety_factor":     round(safety_factor, 2),
        "settlement_mm":     round(settlement_mm, 1),
        "footing_area_m2":   round(A, 2),
        "inputs": {
            "footing_width_m": footing_width_m,
            "footing_length_m": footing_length_m,
            "column_load_kN": column_load_kN,
            "soil_type": soil_type,
        },
        "rating": _civil_rating(safety_factor),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  ELECTRICAL ENGINEERING SIMULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def sim_cable_ampacity(conductor_mm2: float, length_m: float,
                       current_A: float, ambient_C: float,
                       insulation: str = "XLPE") -> dict:
    """
    Cable current capacity (ampacity) per IEC 60364.
    Max conductor temp: PVC=70°C, XLPE=90°C, EPR=90°C.
    Resistivity of copper ρ = 1.72e-8 Ω·m (annealed).
    """
    max_temp = {"PVC": 70, "XLPE": 90, "EPR": 90}.get(insulation, 90)

    # Resistivity copper at 20°C, corrected to max_temp
    rho_20   = 1.72e-8
    alpha    = 0.00393          # temperature coefficient copper
    rho_T    = rho_20 * (1 + alpha * (max_temp - 20))

    A        = conductor_mm2 * 1e-6  # m²
    R_per_m  = rho_T / A             # Ω/m
    R_total  = R_per_m * length_m    # Ω

    # Power loss
    P_loss_W     = current_A**2 * R_total
    V_drop_V     = current_A * R_total
    V_drop_pct   = V_drop_V / 230.0 * 100   # % of 230V supply

    # Thermal: I²R = heat dissipated, temp rise ≈ proportional (simplified)
    # Ampacity from IEC table (simplified empirical)
    I_max = 6 * (conductor_mm2 ** 0.625)  # simplified IEC ampacity formula
    derating = max(0.5, (max_temp - ambient_C) / (max_temp - 30))
    I_rated  = I_max * derating

    safety_factor = I_rated / current_A if current_A > 0 else 999.0
    temp_rise_C   = (current_A / I_rated)**2 * (max_temp - ambient_C)
    conductor_T   = ambient_C + temp_rise_C

    return {
        "simulation":       "Cable Ampacity",
        "domain":           "Electrical",
        "resistance_ohm":   round(R_total, 4),
        "power_loss_W":     round(P_loss_W, 2),
        "voltage_drop_V":   round(V_drop_V, 3),
        "voltage_drop_pct": round(V_drop_pct, 2),
        "rated_current_A":  round(I_rated, 1),
        "conductor_temp_C": round(conductor_T, 1),
        "safety_factor":    round(safety_factor, 2),
        "warning":          "⚠️ Voltage drop > 5% — upsize cable!" if V_drop_pct > 5 else
                            ("⚠️ Overloaded! Current exceeds rating!" if safety_factor < 1.0 else ""),
        "inputs": {
            "conductor_mm2": conductor_mm2, "length_m": length_m,
            "current_A": current_A, "ambient_C": ambient_C,
            "insulation": insulation,
        },
        "rating": _elec_rating(safety_factor, V_drop_pct),
    }


def sim_pcb_trace(width_mm: float, current_A: float,
                  copper_oz: float, ambient_C: float,
                  trace_length_mm: float) -> dict:
    """
    PCB copper trace thermal analysis per IPC-2221.
    Max trace temp: typically 85°C (electronics grade).
    copper_oz: copper weight in oz/ft² (1oz = 35µm thickness).
    """
    thickness_m  = copper_oz * 35e-6    # µm → m
    width_m      = width_mm  / 1000.0
    length_m     = trace_length_mm / 1000.0

    A            = width_m * thickness_m
    rho_cu       = 1.72e-8              # Ω·m copper
    R_total      = rho_cu * length_m / A

    P_loss_W     = current_A**2 * R_total
    V_drop_mV    = current_A * R_total * 1000

    # IPC-2221 max current (simplified): I = k * ΔT^0.44 * A_mil^0.725
    # Convert to SI: A_mil² = A_m² / (6.452e-10)
    A_mil2       = A / 6.452e-10
    delta_T_max  = 30.0                          # °C allowed rise
    I_max_IPC    = 0.048 * (delta_T_max**0.44) * (A_mil2**0.725)

    temp_rise_C  = (current_A / I_max_IPC)**2 * delta_T_max if I_max_IPC > 0 else 999
    trace_temp_C = ambient_C + temp_rise_C
    safety_factor = I_max_IPC / current_A if current_A > 0 else 999.0

    return {
        "simulation":       "PCB Trace Thermal",
        "domain":           "Electrical",
        "trace_resistance_mohm": round(R_total * 1000, 3),
        "power_loss_mW":    round(P_loss_W * 1000, 2),
        "voltage_drop_mV":  round(V_drop_mV, 2),
        "max_current_A":    round(I_max_IPC, 2),
        "temp_rise_C":      round(temp_rise_C, 1),
        "trace_temp_C":     round(trace_temp_C, 1),
        "safety_factor":    round(safety_factor, 2),
        "warning":          "⚠️ Trace may burn — reduce current or widen trace!" if trace_temp_C > 85 else "",
        "inputs": {
            "width_mm": width_mm, "current_A": current_A,
            "copper_oz": copper_oz, "ambient_C": ambient_C,
            "trace_length_mm": trace_length_mm,
        },
        "rating": _elec_rating(safety_factor, 0),
    }


def sim_transformer(power_VA: float, frequency_Hz: float,
                    primary_V: float, turns_ratio: float,
                    core_material: str = "Silicon Steel") -> dict:
    """
    Basic transformer core and efficiency analysis.
    Core materials: Silicon Steel, Amorphous Metal, Ferrite.
    Steinmetz equation: Pcore = k * f^α * B^β * Volume
    """
    secondary_V   = primary_V / turns_ratio
    secondary_A   = power_VA / secondary_V if secondary_V > 0 else 0

    # Core loss coefficients (Steinmetz)
    core_params = {
        "Silicon Steel":  {"k": 0.041,  "alpha": 1.7, "beta": 2.0, "mu_r": 5000},
        "Amorphous Metal":{"k": 0.0062, "alpha": 1.5, "beta": 1.9, "mu_r": 10000},
        "Ferrite":        {"k": 0.015,  "alpha": 1.3, "beta": 2.5, "mu_r": 2500},
    }
    cp    = core_params.get(core_material, core_params["Silicon Steel"])

    # Flux density (design target)
    B_max = 1.2 if core_material != "Ferrite" else 0.3   # Tesla

    # Core volume estimate (simplified)
    vol_m3 = (power_VA / 1000) * 5e-5   # rough empirical

    P_core_W    = cp["k"] * (frequency_Hz**cp["alpha"]) * (B_max**cp["beta"]) * vol_m3
    P_copper_W  = power_VA * 0.02       # 2% copper loss (typical)
    P_total_W   = P_core_W + P_copper_W

    efficiency_pct = power_VA / (power_VA + P_total_W) * 100
    regulation_pct = (P_copper_W / power_VA) * 100

    return {
        "simulation":         "Transformer Core",
        "domain":             "Electrical",
        "secondary_voltage_V": round(secondary_V, 1),
        "secondary_current_A": round(secondary_A, 2),
        "core_loss_W":         round(P_core_W, 2),
        "copper_loss_W":       round(P_copper_W, 2),
        "efficiency_pct":      round(efficiency_pct, 2),
        "regulation_pct":      round(regulation_pct, 2),
        "flux_density_T":      B_max,
        "inputs": {
            "power_VA": power_VA, "frequency_Hz": frequency_Hz,
            "primary_V": primary_V, "turns_ratio": turns_ratio,
            "core_material": core_material,
        },
        "rating": _transformer_rating(efficiency_pct),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  RATING HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _mech_rating(sf: float) -> dict:
    if sf < 1.0:
        return {"label": "FAIL",       "color": "#ff3333", "icon": "🔴"}
    elif sf < 1.5:
        return {"label": "Marginal",   "color": "#ff8800", "icon": "🟠"}
    elif sf < 2.0:
        return {"label": "Acceptable", "color": "#ffcc00", "icon": "🟡"}
    elif sf < 3.0:
        return {"label": "Good",       "color": "#44cc44", "icon": "🟢"}
    else:
        return {"label": "Excellent",  "color": "#00aaff", "icon": "🔵"}


def _civil_rating(sf: float) -> dict:
    if sf < 1.0:
        return {"label": "UNSAFE",      "color": "#ff3333", "icon": "🔴"}
    elif sf < 1.5:
        return {"label": "Under-designed","color": "#ff8800","icon": "🟠"}
    elif sf < 2.0:
        return {"label": "Code Minimum","color": "#ffcc00", "icon": "🟡"}
    elif sf < 3.0:
        return {"label": "Code Compliant","color": "#44cc44","icon": "🟢"}
    else:
        return {"label": "Over-designed","color": "#00aaff", "icon": "🔵"}


def _thermal_rating(temp_C: float) -> dict:
    if temp_C > 125:
        return {"label": "Critical",   "color": "#ff3333", "icon": "🔴"}
    elif temp_C > 85:
        return {"label": "Too Hot",    "color": "#ff8800", "icon": "🟠"}
    elif temp_C > 70:
        return {"label": "Warm",       "color": "#ffcc00", "icon": "🟡"}
    elif temp_C > 50:
        return {"label": "Normal",     "color": "#44cc44", "icon": "🟢"}
    else:
        return {"label": "Cool",       "color": "#00aaff", "icon": "🔵"}


def _elec_rating(sf: float, vdrop_pct: float) -> dict:
    if sf < 1.0:
        return {"label": "Overloaded", "color": "#ff3333", "icon": "🔴"}
    elif sf < 1.25 or vdrop_pct > 5:
        return {"label": "Marginal",   "color": "#ff8800", "icon": "🟠"}
    elif sf < 1.5:
        return {"label": "Acceptable", "color": "#ffcc00", "icon": "🟡"}
    elif sf < 2.5:
        return {"label": "Good",       "color": "#44cc44", "icon": "🟢"}
    else:
        return {"label": "Excellent",  "color": "#00aaff", "icon": "🔵"}


def _transformer_rating(eff_pct: float) -> dict:
    if eff_pct < 90:
        return {"label": "Poor",       "color": "#ff3333", "icon": "🔴"}
    elif eff_pct < 95:
        return {"label": "Fair",       "color": "#ffcc00", "icon": "🟡"}
    elif eff_pct < 98:
        return {"label": "Good",       "color": "#44cc44", "icon": "🟢"}
    else:
        return {"label": "Excellent",  "color": "#00aaff", "icon": "🔵"}


def _wind_category(kmh: float) -> str:
    if kmh < 119: return "Below Hurricane"
    elif kmh < 154: return "Category 1"
    elif kmh < 178: return "Category 2"
    elif kmh < 209: return "Category 3"
    elif kmh < 252: return "Category 4"
    else: return "Category 5"


def _wind_building_rating(drift_ok: bool, wind_kmh: float) -> dict:
    if not drift_ok:
        return {"label": "Drift Exceeded","color": "#ff3333", "icon": "🔴"}
    elif wind_kmh > 200:
        return {"label": "Extreme Wind",  "color": "#44cc44", "icon": "🟢"}
    elif wind_kmh > 150:
        return {"label": "High Wind",     "color": "#44cc44", "icon": "🟢"}
    else:
        return {"label": "Standard Wind", "color": "#00aaff", "icon": "🔵"}


# ── Quick CLI test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  SimAgent — Phase 3 Domain Physics Engine")
    print("=" * 60)

    print("\n🔧 MECHANICAL")
    r = sim_shaft_torque(50, 500, 200, "Steel")
    print(f"  Shaft: τ={r['shear_stress_MPa']} MPa | SF={r['safety_factor']} | {r['fatigue_life']}")

    r = sim_pressure_vessel(300, 15, 5.0, "Steel")
    print(f"  Vessel: σ_hoop={r['hoop_stress_MPa']} MPa | SF={r['safety_factor']}")

    r = sim_heat_sink(50, 20, 30, 25, "Aluminum")
    print(f"  Heat Sink: ΔT={r['temp_rise_C']}°C | Tj={r['junction_temp_C']}°C | {r['rating']['icon']} {r['rating']['label']}")

    print("\n🏛️ CIVIL")
    r = sim_beam_column(6, 5000, 200, 400, "Steel", "center")
    print(f"  Beam: σ={r['bending_stress_MPa']} MPa | δ={r['deflection_mm']} mm | SF={r['safety_factor']}")

    r = sim_wind_building(30, 15, 150, "C")
    print(f"  Wind: V={r['base_shear_kN']} kN | M={r['overturning_kNm']} kNm | drift={r['drift_mm']} mm")

    r = sim_foundation(2.5, 2.5, 800, "Dense Sand")
    print(f"  Foundation: q={r['bearing_pressure_kPa']} kPa | SF={r['safety_factor']} | settle={r['settlement_mm']} mm")

    print("\n⚡ ELECTRICAL")
    r = sim_cable_ampacity(16, 50, 63, 30, "XLPE")
    print(f"  Cable: R={r['resistance_ohm']} Ω | VDrop={r['voltage_drop_pct']}% | SF={r['safety_factor']}")

    r = sim_pcb_trace(2.0, 5, 1.0, 25, 100)
    print(f"  PCB Trace: Imax={r['max_current_A']} A | T={r['trace_temp_C']}°C | SF={r['safety_factor']}")

    r = sim_transformer(5000, 50, 230, 10, "Silicon Steel")
    print(f"  Transformer: η={r['efficiency_pct']}% | Pcore={r['core_loss_W']} W | {r['rating']['icon']} {r['rating']['label']}")

    print("\n✅ Phase 3 domain physics engine complete")
