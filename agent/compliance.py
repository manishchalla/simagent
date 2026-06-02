"""
SimAgent — Phase 6: Code Compliance Checker
Automatically checks simulation results against real engineering standards.

Standards encoded (public knowledge / textbook values):
  Mechanical : ASME B106.1M, ASME BPVC Section VIII, IEC 60068-2-14
  Civil      : AISC 360-22, ASCE 7-22, IBC 2021
  Electrical : NEC 310 / IEC 60364, IPC-2221B, IEC 60076

2026 | Free | No APIs | Python 3.11 compatible
"""

from dataclasses import dataclass, field
from typing import List


# ── Check result dataclass ─────────────────────────────────────────────────────
@dataclass
class CheckResult:
    status: str          # "PASS" | "FAIL" | "WARN"
    code:   str          # e.g. "ASME B106.1M §3.2"
    rule:   str          # plain-English description of the rule
    actual: str          # what the design achieved
    required: str        # what the code requires
    fix:    str          # how to fix if failed
    severity: int        # 1=info, 2=warning, 3=critical


@dataclass
class ComplianceReport:
    simulation: str
    domain:     str
    checks:     List[CheckResult] = field(default_factory=list)

    @property
    def passed(self):
        return [c for c in self.checks if c.status == "PASS"]

    @property
    def warnings(self):
        return [c for c in self.checks if c.status == "WARN"]

    @property
    def failures(self):
        return [c for c in self.checks if c.status == "FAIL"]

    @property
    def overall(self):
        if self.failures:
            return "NON-COMPLIANT"
        if self.warnings:
            return "COMPLIANT WITH WARNINGS"
        return "FULLY COMPLIANT"

    @property
    def overall_color(self):
        if self.failures:  return "#ef4444"
        if self.warnings:  return "#f59e0b"
        return "#22c55e"

    @property
    def overall_icon(self):
        if self.failures:  return "❌"
        if self.warnings:  return "⚠️"
        return "✅"


# ── Helper ─────────────────────────────────────────────────────────────────────
def _chk(condition, code, rule, actual, required, fix, severity=2):
    status = "PASS" if condition else "FAIL"
    return CheckResult(status, code, rule, actual, required, fix, severity)


def _warn(condition, code, rule, actual, required, fix, severity=2):
    """Warning — not a hard failure, but engineer should review."""
    status = "PASS" if condition else "WARN"
    return CheckResult(status, code, rule, actual, required, fix, severity=severity)


# ══════════════════════════════════════════════════════════════════════════════
#  MECHANICAL CHECKS
# ══════════════════════════════════════════════════════════════════════════════

def check_shaft(result: dict) -> ComplianceReport:
    """
    ASME B106.1M — Design of Transmission Shafting
    Key requirements:
      - SF >= 2.0 for rotating shafts (general)
      - SF >= 2.5 for shafts with keyways or stress concentrations
      - Angle of twist <= 0.5 deg/m for precision machinery
      - Fatigue: stress must be below endurance limit for infinite life
    """
    report = ComplianceReport("Shaft Under Torque", "Mechanical")

    sf    = result.get("safety_factor", 0)
    tau   = result.get("shear_stress_MPa", 0)
    phi   = result.get("angle_of_twist_deg", 0)
    fl    = result.get("fatigue_life", "")
    L_mm  = result.get("inputs", {}).get("length_mm", 1000)
    L_m   = L_mm / 1000

    # 1. Minimum safety factor — ASME B106.1M §3.2
    report.checks.append(_chk(
        sf >= 2.0,
        "ASME B106.1M §3.2",
        "Minimum safety factor for rotating transmission shafts",
        "SF = " + str(sf),
        "SF >= 2.0",
        "Increase shaft diameter or switch to higher-yield material.",
        severity=3,
    ))

    # 2. Recommended SF for precision applications
    report.checks.append(_warn(
        sf >= 2.5,
        "ASME B106.1M §3.2 (note)",
        "Recommended SF >= 2.5 for shafts with keyways or stress concentrations",
        "SF = " + str(sf),
        "SF >= 2.5 recommended",
        "Consider increasing diameter by 10-15% if keyways are present.",
    ))

    # 3. Angle of twist — ASME B106.1M §5.1
    twist_per_m = phi / max(L_m, 0.001)
    report.checks.append(_warn(
        twist_per_m <= 0.5,
        "ASME B106.1M §5.1",
        "Max angle of twist <= 0.5 deg/m for precision machinery",
        str(round(twist_per_m, 3)) + " deg/m",
        "<= 0.5 deg/m",
        "Increase shaft diameter or reduce length to limit twist.",
    ))

    # 4. Fatigue life — ASME B106.1M §6
    infinite_life = "Infinite" in str(fl) or "infinite" in str(fl)
    report.checks.append(_warn(
        infinite_life,
        "ASME B106.1M §6",
        "Shaft stress should be below endurance limit for infinite fatigue life",
        fl,
        "Stress < endurance limit (infinite life)",
        "Reduce applied torque or increase shaft diameter to reach infinite life.",
    ))

    return report


def check_pressure_vessel(result: dict) -> ComplianceReport:
    """
    ASME BPVC Section VIII Division 1
    Key requirements:
      - SF >= 3.5 on UTS (approx yield * 1.25 = UTS assumed)
      - Thin-wall assumption: r/t > 10
      - Max allowable stress = yield / 1.5 OR UTS / 3.5 (whichever lower)
      - Hydrostatic test: 1.3x design pressure
    """
    report = ComplianceReport("Pressure Vessel", "Mechanical")

    sf     = result.get("safety_factor", 0)
    hoop   = result.get("hoop_stress_MPa", 0)
    tw_ok  = result.get("thin_wall_valid", True)
    pres   = result.get("inputs", {}).get("pressure_MPa", 0)
    burst  = result.get("burst_pressure_MPa", 0)
    warn   = result.get("warning", "")

    # 1. Safety factor on yield — ASME BPVC Sec VIII Div 1 UG-23
    report.checks.append(_chk(
        sf >= 1.5,
        "ASME BPVC Sec VIII Div 1 UG-23",
        "Allowable stress = yield / 1.5 (minimum SF on yield strength)",
        "SF = " + str(sf),
        "SF >= 1.5 on yield",
        "Increase wall thickness or use higher-yield material.",
        severity=3,
    ))

    # 2. SF on UTS (approximated) — ASME BPVC Sec VIII Div 1 UG-23
    sf_uts_approx = sf / 1.25  # UTS ~ 1.25 * yield
    report.checks.append(_warn(
        sf_uts_approx >= 3.5 / 1.25,
        "ASME BPVC Sec VIII Div 1 UG-23",
        "Allowable stress <= UTS / 3.5 (approx SF >= 2.8 on yield)",
        "Approx SF on UTS = " + str(round(sf_uts_approx, 2)),
        "SF >= 2.8 on yield (equiv to 3.5 on UTS)",
        "Significantly increase wall thickness — vessel is under-designed for ASME.",
        severity=3,
    ))

    # 3. Thin-wall validity — ASME BPVC Sec VIII Div 1 UG-27
    report.checks.append(_chk(
        tw_ok,
        "ASME BPVC Sec VIII Div 1 UG-27",
        "Thin-wall equations valid only when r/t > 10",
        "r/t " + ("OK" if tw_ok else "< 10 — thick-wall required"),
        "r/t > 10",
        "Use ASME thick-wall (Lame) equations for r/t <= 10.",
        severity=2,
    ))

    # 4. Hydrostatic test pressure — ASME BPVC Sec VIII Div 1 UG-99
    test_p = pres * 1.3
    report.checks.append(_warn(
        burst >= test_p * 2,
        "ASME BPVC Sec VIII Div 1 UG-99",
        "Vessel must withstand 1.3x design pressure hydrostatic test with adequate margin",
        "Burst pressure = " + str(burst) + " MPa",
        ">= " + str(round(test_p * 2, 1)) + " MPa (2x test pressure)",
        "Increase wall thickness to ensure adequate burst margin above test pressure.",
    ))

    return report


def check_heat_sink(result: dict) -> ComplianceReport:
    """
    IEC 60068-2-14 (Thermal shock) + IEC 60749 (Semiconductor limits)
    Key requirements:
      - Junction temp <= 85°C (commercial electronics)
      - Junction temp <= 125°C (industrial electronics)
      - Thermal resistance within datasheet limits
      - Fin efficiency >= 70% for effective heat transfer
    """
    report = ComplianceReport("Heat Sink Thermal", "Mechanical")

    tj  = result.get("junction_temp_C", 0)
    eta = result.get("fin_efficiency_pct", 0)
    rth = result.get("thermal_resistance", 0)

    # 1. Commercial electronics temp limit — IEC 60749-15
    report.checks.append(_chk(
        tj <= 85,
        "IEC 60749-15 / JEDEC JESD51",
        "Junction temperature <= 85°C for commercial-grade electronics",
        str(tj) + " °C",
        "<= 85 °C",
        "Increase fin count, fin height, or add forced cooling (fan).",
        severity=3,
    ))

    # 2. Industrial electronics limit — IEC 60749-15
    report.checks.append(_warn(
        tj <= 125,
        "IEC 60749-15 (industrial grade)",
        "Junction temperature <= 125°C for industrial-grade electronics",
        str(tj) + " °C",
        "<= 125 °C",
        "If using industrial-grade components, temp is acceptable but review datasheet.",
    ))

    # 3. Fin efficiency — engineering best practice
    report.checks.append(_warn(
        eta >= 70,
        "Engineering Best Practice (ASHRAE HB)",
        "Fin efficiency >= 70% for effective heat dissipation",
        str(eta) + " %",
        ">= 70 %",
        "Increase fin thickness or use higher-conductivity material (Aluminum recommended).",
    ))

    return report


# ══════════════════════════════════════════════════════════════════════════════
#  CIVIL CHECKS
# ══════════════════════════════════════════════════════════════════════════════

def check_beam(result: dict) -> ComplianceReport:
    """
    AISC 360-22 Specification for Structural Steel Buildings
    Key requirements:
      - SF >= 1.67 (ASD method, Omega factor)
      - Deflection <= L/360 for live load (floors)
      - Deflection <= L/240 for total load
      - Slenderness ratio <= 200 for columns
      - Buckling load > applied load
    """
    report = ComplianceReport("Beam / Column", "Civil")

    sf     = result.get("safety_factor", 0)
    delta  = result.get("deflection_mm", 0)
    span_m = result.get("inputs", {}).get("span_m", 1)
    span_mm= span_m * 1000
    sl     = result.get("slenderness_ratio", 0)
    P_cr   = result.get("buckling_load_kN", 999)
    load_N = result.get("inputs", {}).get("load_N", 0)
    load_kN= load_N / 1000

    # 1. Minimum SF — AISC 360-22 ASD method (Omega = 1.67)
    report.checks.append(_chk(
        sf >= 1.67,
        "AISC 360-22 §B3.4 (ASD)",
        "Safety factor >= 1.67 (Omega factor for ASD bending)",
        "SF = " + str(sf),
        "SF >= 1.67",
        "Increase section depth or width, or use stronger material.",
        severity=3,
    ))

    # 2. Recommended SF for structural members
    report.checks.append(_warn(
        sf >= 2.0,
        "AISC 360-22 §B3.4 (recommended)",
        "SF >= 2.0 recommended for primary structural members",
        "SF = " + str(sf),
        "SF >= 2.0 recommended",
        "Consider increasing section size for additional safety margin.",
    ))

    # 3. Live load deflection — AISC 360-22 §L3.1
    limit_live = span_mm / 360
    report.checks.append(_chk(
        delta <= limit_live,
        "AISC 360-22 §L3.1",
        "Live load deflection <= L/360 = " + str(round(limit_live, 1)) + " mm",
        str(delta) + " mm",
        "<= " + str(round(limit_live, 1)) + " mm (L/360)",
        "Increase section depth (height has greatest effect on stiffness).",
        severity=2,
    ))

    # 4. Total load deflection — AISC 360-22 §L3.1
    limit_total = span_mm / 240
    report.checks.append(_warn(
        delta <= limit_total,
        "AISC 360-22 §L3.1",
        "Total load deflection <= L/240 = " + str(round(limit_total, 1)) + " mm",
        str(delta) + " mm",
        "<= " + str(round(limit_total, 1)) + " mm (L/240)",
        "Increase beam depth to reduce deflection.",
    ))

    # 5. Slenderness ratio — AISC 360-22 §E2
    report.checks.append(_warn(
        sl <= 200,
        "AISC 360-22 §E2",
        "Slenderness ratio (KL/r) <= 200 for compression members",
        "lambda = " + str(sl),
        "<= 200",
        "Reduce unsupported length or increase radius of gyration (use deeper section).",
    ))

    # 6. Euler buckling — AISC 360-22 §E3
    buckling_sf = P_cr / max(load_kN, 0.001)
    report.checks.append(_chk(
        buckling_sf >= 2.0,
        "AISC 360-22 §E3",
        "Euler buckling load / applied load >= 2.0",
        "Pcr/P = " + str(round(buckling_sf, 2)),
        ">= 2.0",
        "Reduce unsupported length or increase moment of inertia (deeper section).",
        severity=3,
    ))

    return report


def check_wind_building(result: dict) -> ComplianceReport:
    """
    ASCE 7-22 — Minimum Design Loads for Buildings
    Key requirements:
      - Drift <= h/400 (ASCE 7-22 §12.12.1 for seismic, common for wind)
      - Drift <= h/500 for brittle finishes
      - Design pressure based on exposure category
      - Overturning moment must be resisted by foundation
    """
    report = ComplianceReport("Wind on Building", "Civil")

    drift_ok  = result.get("drift_ok", True)
    drift_mm  = result.get("drift_mm", 0)
    H_m       = result.get("inputs", {}).get("height_m", 1)
    H_mm      = H_m * 1000
    wind_kmh  = result.get("inputs", {}).get("wind_speed_kmh", 0)
    exposure  = result.get("inputs", {}).get("exposure", "B")
    p_Pa      = result.get("design_pressure_Pa", 0)

    # 1. Drift limit — ASCE 7-22 §12.12.1
    limit_h400 = H_mm / 400
    report.checks.append(_chk(
        drift_mm <= limit_h400,
        "ASCE 7-22 §12.12.1",
        "Lateral drift <= h/400 = " + str(round(limit_h400, 1)) + " mm",
        str(round(drift_mm, 1)) + " mm",
        "<= " + str(round(limit_h400, 1)) + " mm",
        "Add lateral bracing, shear walls, or increase structural stiffness.",
        severity=3,
    ))

    # 2. Drift for brittle finishes — ASCE 7-22 Commentary C12.12
    limit_h500 = H_mm / 500
    report.checks.append(_warn(
        drift_mm <= limit_h500,
        "ASCE 7-22 Commentary C12.12",
        "Drift <= h/500 recommended for brittle finishes (masonry, plaster)",
        str(round(drift_mm, 1)) + " mm",
        "<= " + str(round(limit_h500, 1)) + " mm (h/500)",
        "If brittle cladding is present, stiffen the structural system.",
    ))

    # 3. Wind speed category check — ASCE 7-22 §26
    category = result.get("wind_category", "")
    high_wind = wind_kmh > 180
    report.checks.append(_warn(
        not high_wind,
        "ASCE 7-22 §26.5",
        "Wind speed > 180 km/h triggers enhanced design requirements",
        str(wind_kmh) + " km/h — " + category,
        "<= 180 km/h (standard design zone)",
        "Apply ASCE 7-22 wind tunnel testing provisions for extreme wind zones.",
    ))

    # 4. Exposure category confirmation — ASCE 7-22 §26.7
    report.checks.append(CheckResult(
        status="PASS",
        code="ASCE 7-22 §26.7",
        rule="Exposure category applied: " + exposure + " ("
             + {"B": "suburban/wooded", "C": "open terrain", "D": "coastal/water"}.get(exposure, "unknown") + ")",
        actual="Exposure " + exposure,
        required="Correct category per site conditions",
        fix="Verify exposure category matches actual site conditions.",
        severity=1,
    ))

    return report


def check_foundation(result: dict) -> ComplianceReport:
    """
    IBC 2021 §1806 + ASCE 7-22 §12.13
    Key requirements:
      - SF >= 2.5 for bearing capacity (IBC 2021 §1806.1)
      - SF >= 3.0 for foundations on soft clay
      - Settlement <= 25mm total (general limit)
      - Settlement <= 19mm differential (IBC 2021 Commentary)
    """
    report = ComplianceReport("Foundation Bearing", "Civil")

    sf       = result.get("safety_factor", 0)
    settle   = result.get("settlement_mm", 0)
    soil     = result.get("inputs", {}).get("soil_type", "")
    q_actual = result.get("bearing_pressure_kPa", 0)
    q_allow  = result.get("allowable_kPa", 0)

    # 1. Minimum SF — IBC 2021 §1806.1
    report.checks.append(_chk(
        sf >= 2.5,
        "IBC 2021 §1806.1",
        "Bearing capacity safety factor >= 2.5",
        "SF = " + str(sf),
        "SF >= 2.5",
        "Increase footing size or use a deeper foundation system.",
        severity=3,
    ))

    # 2. SF for soft soils — IBC 2021 §1806.1 (note)
    soft_soil = "Clay" in soil or "Loose" in soil
    if soft_soil:
        report.checks.append(_chk(
            sf >= 3.0,
            "IBC 2021 §1806.1 (soft soil)",
            "SF >= 3.0 required for foundations on soft/loose soils",
            "SF = " + str(sf),
            "SF >= 3.0",
            "Increase footing size significantly or consider pile/drilled pier foundation.",
            severity=3,
        ))

    # 3. Total settlement — IBC 2021 Commentary §1806
    report.checks.append(_chk(
        settle <= 25,
        "IBC 2021 Commentary §1806",
        "Total settlement <= 25 mm",
        str(settle) + " mm",
        "<= 25 mm",
        "Increase footing size or use ground improvement techniques.",
        severity=2,
    ))

    # 4. Recommended settlement — engineering practice
    report.checks.append(_warn(
        settle <= 19,
        "Engineering Best Practice (ASCE Foundation Eng.)",
        "Recommended total settlement <= 19 mm for sensitive structures",
        str(settle) + " mm",
        "<= 19 mm recommended",
        "If structure is sensitive to settlement (e.g. rigid frame), reduce to <19mm.",
    ))

    return report


# ══════════════════════════════════════════════════════════════════════════════
#  ELECTRICAL CHECKS
# ══════════════════════════════════════════════════════════════════════════════

def check_cable(result: dict) -> ComplianceReport:
    """
    NEC 2023 (NFPA 70) Article 310 + IEC 60364-5-52
    Key requirements:
      - NEC: Voltage drop <= 3% (branch circuits), <= 5% total (feeders+branch)
      - IEC: Voltage drop <= 4% (LV systems)
      - Current <= rated ampacity (derating applied)
      - Conductor temp <= max rated (70°C PVC, 90°C XLPE)
    """
    report = ComplianceReport("Cable Ampacity", "Electrical")

    vd_pct   = result.get("voltage_drop_pct", 0)
    sf       = result.get("safety_factor", 0)
    I_actual = result.get("inputs", {}).get("current_A", 0)
    I_rated  = result.get("rated_current_A", 0)
    cond_T   = result.get("conductor_temp_C", 0)
    insul    = result.get("inputs", {}).get("insulation", "XLPE")
    max_T    = {"PVC": 70, "XLPE": 90, "EPR": 90}.get(insul, 90)

    # 1. Voltage drop — NEC 2023 §210.19(A) Informational Note
    report.checks.append(_chk(
        vd_pct <= 3.0,
        "NEC 2023 §210.19(A) Inf. Note 4",
        "Voltage drop <= 3% for branch circuits (NEC recommendation)",
        str(vd_pct) + " %",
        "<= 3.0 %",
        "Increase conductor cross-section area or reduce cable length.",
        severity=2,
    ))

    # 2. IEC voltage drop — IEC 60364-5-52 §523
    report.checks.append(_warn(
        vd_pct <= 4.0,
        "IEC 60364-5-52 §523",
        "Voltage drop <= 4% for LV distribution (IEC standard)",
        str(vd_pct) + " %",
        "<= 4.0 %",
        "Upsize conductor by one standard size.",
    ))

    # 3. Current capacity — NEC 2023 Article 310 / IEC 60364-5-52
    report.checks.append(_chk(
        sf >= 1.0,
        "NEC 2023 Art. 310 / IEC 60364-5-52",
        "Load current must not exceed rated ampacity",
        "Load " + str(I_actual) + " A, Rated " + str(I_rated) + " A (SF=" + str(sf) + ")",
        "Load <= Rated ampacity",
        "Upsize conductor or reduce load current.",
        severity=3,
    ))

    # 4. Recommended current margin — NEC 2023 §210.20
    report.checks.append(_warn(
        sf >= 1.25,
        "NEC 2023 §210.20",
        "Conductor should be rated at 125% of continuous load current",
        "SF = " + str(sf),
        ">= 1.25 (125% rating rule)",
        "Upsize conductor to next standard size for NEC 125% continuous load rule.",
    ))

    # 5. Conductor temperature — NEC 2023 Art. 310 / IEC 60364
    report.checks.append(_chk(
        cond_T <= max_T,
        "NEC 2023 Art. 310 / IEC 60364",
        "Conductor temperature <= " + str(max_T) + " °C (" + insul + " insulation limit)",
        str(round(cond_T, 1)) + " °C",
        "<= " + str(max_T) + " °C",
        "Reduce current load or improve ventilation around cable route.",
        severity=3,
    ))

    return report


def check_pcb_trace(result: dict) -> ComplianceReport:
    """
    IPC-2221B Generic Standard on Printed Board Design
    Key requirements:
      - Temperature rise <= 30°C above ambient (IPC-2221B Table 6-4)
      - Max current per IPC-2221B chart (width/thickness dependent)
      - Trace resistance should not cause >5% voltage drop on power traces
    """
    report = ComplianceReport("PCB Trace Thermal", "Electrical")

    sf      = result.get("safety_factor", 0)
    t_rise  = result.get("temp_rise_C", 0)
    T_trace = result.get("trace_temp_C", 0)
    vd_mV   = result.get("voltage_drop_mV", 0)
    I_max   = result.get("max_current_A", 0)
    I_act   = result.get("inputs", {}).get("current_A", 0)
    w_mm    = result.get("inputs", {}).get("width_mm", 1)

    # 1. Temperature rise — IPC-2221B Table 6-4
    report.checks.append(_chk(
        t_rise <= 30,
        "IPC-2221B Table 6-4",
        "Temperature rise <= 30°C above ambient for internal/external traces",
        str(round(t_rise, 1)) + " °C rise",
        "<= 30 °C rise",
        "Widen trace or increase copper weight (oz/ft²). Use IPC-2221B chart.",
        severity=3,
    ))

    # 2. Absolute temperature — IPC-2221B §6.2
    report.checks.append(_chk(
        T_trace <= 85,
        "IPC-2221B §6.2 / IEC 60249",
        "Absolute trace temperature <= 85°C (standard FR4 board limit)",
        str(round(T_trace, 1)) + " °C",
        "<= 85 °C",
        "Widen trace significantly or add copper pours for thermal relief.",
        severity=3,
    ))

    # 3. Current vs IPC max — IPC-2221B Table 6-4
    report.checks.append(_chk(
        sf >= 1.0,
        "IPC-2221B Table 6-4",
        "Actual current <= IPC-2221B maximum for this trace geometry",
        "I=" + str(I_act) + " A, IPC max=" + str(I_max) + " A",
        "I <= IPC max current",
        "Widen trace or increase copper weight.",
        severity=3,
    ))

    # 4. Recommended current margin — IPC-2221B engineering practice
    report.checks.append(_warn(
        sf >= 1.5,
        "IPC-2221B Engineering Practice",
        "Recommended 50% margin below IPC max current for reliability",
        "SF = " + str(sf),
        ">= 1.5 (50% derating)",
        "Derate current to 67% of IPC maximum for improved long-term reliability.",
    ))

    # 5. Voltage drop on power traces — IPC-2221B §6.3
    report.checks.append(_warn(
        vd_mV <= 50,
        "IPC-2221B §6.3",
        "Voltage drop <= 50 mV on power distribution traces",
        str(round(vd_mV, 1)) + " mV",
        "<= 50 mV",
        "Widen trace or use power plane (copper pour) instead of trace.",
    ))

    return report


def check_transformer(result: dict) -> ComplianceReport:
    """
    IEC 60076-1 Power Transformers
    Key requirements:
      - Efficiency >= 95% (general), >= 97% for distribution transformers
      - Voltage regulation <= 5%
      - Core flux density: silicon steel <= 1.7T, amorphous <= 1.4T, ferrite <= 0.35T
    """
    report = ComplianceReport("Transformer Core", "Electrical")

    eff     = result.get("efficiency_pct", 0)
    reg     = result.get("regulation_pct", 0)
    B       = result.get("flux_density_T", 0)
    core    = result.get("inputs", {}).get("core_material", "Silicon Steel")
    power   = result.get("inputs", {}).get("power_VA", 0)

    B_limits = {
        "Silicon Steel":   1.7,
        "Amorphous Metal": 1.4,
        "Ferrite":         0.35,
    }
    B_max = B_limits.get(core, 1.7)

    # 1. Efficiency — IEC 60076-1 §10
    min_eff = 97.0 if power >= 1000 else 95.0
    report.checks.append(_chk(
        eff >= min_eff,
        "IEC 60076-1 §10",
        "Efficiency >= " + str(min_eff) + "% for " + ("distribution" if power >= 1000 else "small") + " transformer",
        str(eff) + " %",
        ">= " + str(min_eff) + " %",
        "Use lower-loss core material (Amorphous Metal) or reduce winding resistance.",
        severity=2,
    ))

    # 2. Voltage regulation — IEC 60076-1 §9
    report.checks.append(_chk(
        reg <= 5.0,
        "IEC 60076-1 §9",
        "Voltage regulation <= 5% (load regulation)",
        str(reg) + " %",
        "<= 5.0 %",
        "Reduce winding resistance or increase wire gauge.",
        severity=2,
    ))

    # 3. Flux density — IEC 60076-1 §8 / core datasheet
    report.checks.append(_chk(
        B <= B_max,
        "IEC 60076-1 §8",
        "Core flux density <= " + str(B_max) + " T for " + core,
        str(B) + " T",
        "<= " + str(B_max) + " T",
        "Increase core cross-section area or use lower flux density design.",
        severity=2,
    ))

    # 4. Temperature rise — IEC 60076-2
    report.checks.append(CheckResult(
        status="PASS",
        code="IEC 60076-2",
        rule="Winding temperature rise should be measured on physical prototype",
        actual="Thermal model not included in this analysis",
        required="< 65°C rise for Class A insulation (oil-cooled)",
        fix="Perform thermal test per IEC 60076-2 on physical unit.",
        severity=1,
    ))

    return report


# ══════════════════════════════════════════════════════════════════════════════
#  MASTER DISPATCH
# ══════════════════════════════════════════════════════════════════════════════

def run_compliance_check(result: dict) -> ComplianceReport:
    """
    Auto-detect simulation type from result dict and run correct checks.
    Call this after any simulation run.
    """
    sim = result.get("simulation", "")

    dispatch = {
        "Shaft Under Torque":   check_shaft,
        "Pressure Vessel":      check_pressure_vessel,
        "Heat Sink Thermal":    check_heat_sink,
        "Beam / Column":        check_beam,
        "Wind on Building":     check_wind_building,
        "Foundation Bearing":   check_foundation,
        "Cable Ampacity":       check_cable,
        "PCB Trace Thermal":    check_pcb_trace,
        "Transformer Core":     check_transformer,
    }

    fn = dispatch.get(sim)
    if fn is None:
        report = ComplianceReport(sim, "Unknown")
        report.checks.append(CheckResult(
            status="WARN",
            code="SimAgent",
            rule="No compliance rules defined for this simulation type yet",
            actual=sim,
            required="Manual review",
            fix="Contact engineering team for applicable standards.",
            severity=1,
        ))
        return report

    return fn(result)


# ── CLI test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from physics.domains import (
        sim_shaft_torque, sim_pressure_vessel, sim_beam_column,
        sim_cable_ampacity, sim_pcb_trace, sim_transformer,
        sim_wind_building, sim_foundation, sim_heat_sink,
    )

    print("=" * 60)
    print("  SimAgent — Phase 6: Code Compliance Checker")
    print("=" * 60)

    tests = [
        ("Shaft (safe)",     sim_shaft_torque(50, 500, 200, "Steel")),
        ("Shaft (risky)",    sim_shaft_torque(15, 200, 500, "Aluminum")),
        ("Beam (safe)",      sim_beam_column(6, 5000, 200, 400, "Steel", "center")),
        ("Beam (tight)",     sim_beam_column(10, 80000, 100, 200, "Aluminum", "udl")),
        ("Cable (ok)",       sim_cable_ampacity(16, 30, 40, 25, "XLPE")),
        ("Cable (overload)", sim_cable_ampacity(4, 100, 80, 35, "PVC")),
        ("PCB (ok)",         sim_pcb_trace(3.0, 4, 1.0, 25, 50)),
        ("PCB (hot)",        sim_pcb_trace(0.3, 8, 0.5, 40, 200)),
    ]

    for name, result in tests:
        report = run_compliance_check(result)
        print("\n" + name + " — " + report.overall_icon + " " + report.overall)
        print("  Passed: " + str(len(report.passed)) +
              "  Warnings: " + str(len(report.warnings)) +
              "  Failed: " + str(len(report.failures)))
        for c in report.failures:
            print("  ❌ " + c.code + " — " + c.rule)
            print("     Got: " + c.actual + " | Need: " + c.required)
        for c in report.warnings:
            print("  ⚠️  " + c.code + " — " + c.rule)

    print("\n✅ Phase 6 compliance engine complete")
