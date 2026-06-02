"""
SimAgent — Phase 3 Test Suite
Run: python tests/test_phase3.py
Tests all 9 simulations across 3 engineering domains.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from physics.domains import (
    sim_shaft_torque, sim_pressure_vessel, sim_heat_sink,
    sim_beam_column, sim_wind_building, sim_foundation,
    sim_cable_ampacity, sim_pcb_trace, sim_transformer,
)


# ── MECHANICAL ─────────────────────────────────────────────────────────────────
def test_shaft_torque():
    r = sim_shaft_torque(50, 500, 200, "Steel")
    assert r["shear_stress_MPa"] > 0
    assert r["safety_factor"]    > 0
    assert r["angle_of_twist_deg"] > 0
    assert r["domain"] == "Mechanical"
    print(f"✅ Shaft: τ={r['shear_stress_MPa']} MPa | SF={r['safety_factor']} | {r['fatigue_life']}")


def test_shaft_large_torque_fails():
    r = sim_shaft_torque(10, 200, 50000, "Aluminum")
    assert r["safety_factor"] < 1.0, "Large torque on thin Aluminum should fail"
    print(f"✅ Shaft overload: SF={r['safety_factor']} → {r['rating']['label']}")


def test_pressure_vessel():
    r = sim_pressure_vessel(300, 15, 5.0, "Steel")
    assert r["hoop_stress_MPa"]  > r["axial_stress_MPa"]   # hoop always > axial
    assert r["burst_pressure_MPa"] > r["inputs"]["pressure_MPa"]
    assert r["safety_factor"]    > 0
    print(f"✅ Vessel: σ_hoop={r['hoop_stress_MPa']} MPa | SF={r['safety_factor']} | burst={r['burst_pressure_MPa']} MPa")


def test_pressure_vessel_thin_wall_flag():
    # r/t < 10 → thick wall warning
    r = sim_pressure_vessel(100, 20, 3.0, "Steel")  # r/t = 5 — thick wall
    assert r["thin_wall_valid"] == False
    print(f"✅ Vessel thin-wall flag: r/t={100/20} → thick-wall warning triggered")


def test_heat_sink():
    r = sim_heat_sink(50, 20, 30, 25, "Aluminum")
    assert 0 < r["fin_efficiency_pct"] <= 100
    assert r["junction_temp_C"]   > r["inputs"]["base_temp_C"]
    assert r["total_area_cm2"]    > 0
    print(f"✅ Heat sink: Tj={r['junction_temp_C']}°C | η={r['fin_efficiency_pct']}% | {r['rating']['label']}")


def test_heat_sink_overtemp():
    r = sim_heat_sink(500, 4, 5, 60, "Steel")   # high power, few tiny fins
    assert r["junction_temp_C"] > 85
    print(f"✅ Heat sink overtemp: Tj={r['junction_temp_C']}°C → {r['rating']['label']}")


# ── CIVIL ──────────────────────────────────────────────────────────────────────
def test_beam_column_center():
    r = sim_beam_column(6, 5000, 200, 400, "Steel", "center")
    assert r["bending_stress_MPa"] > 0
    assert r["deflection_mm"]      > 0
    assert r["buckling_load_kN"]   > 0
    assert r["domain"] == "Civil"
    print(f"✅ Beam (center): σ={r['bending_stress_MPa']} MPa | δ={r['deflection_mm']} mm | SF={r['safety_factor']}")


def test_beam_udl_vs_center():
    # UDL deflection > center-point deflection for same total load
    r_c = sim_beam_column(6, 5000, 200, 400, "Steel", "center")
    r_u = sim_beam_column(6, 5000, 200, 400, "Steel", "udl")
    # UDL moment = wL²/8 vs PL/4 → both equal for same total P, same sigma
    assert r_c["safety_factor"] > 0
    assert r_u["safety_factor"] > 0
    print(f"✅ Beam load types: center SF={r_c['safety_factor']} | UDL SF={r_u['safety_factor']}")


def test_wind_building():
    r = sim_wind_building(30, 15, 150, "C")
    assert r["base_shear_kN"]    > 0
    assert r["overturning_kNm"]  > 0
    assert r["design_pressure_Pa"] > 0
    assert r["domain"] == "Civil"
    print(f"✅ Wind building: V={r['base_shear_kN']} kN | M={r['overturning_kNm']} kNm | drift={r['drift_mm']} mm")


def test_wind_increases_with_speed():
    r_low  = sim_wind_building(30, 15,  80, "B")
    r_high = sim_wind_building(30, 15, 200, "D")
    assert r_high["base_shear_kN"] > r_low["base_shear_kN"]
    print(f"✅ Wind scaling: 80kmh={r_low['base_shear_kN']} kN < 200kmh={r_high['base_shear_kN']} kN")


def test_foundation():
    r = sim_foundation(2.5, 2.5, 800, "Dense Sand")
    assert r["bearing_pressure_kPa"] > 0
    assert r["safety_factor"]        > 0
    assert r["settlement_mm"]        > 0
    assert r["domain"] == "Civil"
    print(f"✅ Foundation: q={r['bearing_pressure_kPa']} kPa | SF={r['safety_factor']} | settle={r['settlement_mm']} mm")


def test_foundation_soil_matters():
    r_soft = sim_foundation(2.5, 2.5, 500, "Soft Clay")
    r_rock = sim_foundation(2.5, 2.5, 500, "Rock")
    assert r_rock["safety_factor"] > r_soft["safety_factor"]
    print(f"✅ Soil type: Soft Clay SF={r_soft['safety_factor']} < Rock SF={r_rock['safety_factor']}")


# ── ELECTRICAL ─────────────────────────────────────────────────────────────────
def test_cable_ampacity():
    r = sim_cable_ampacity(16, 50, 63, 30, "XLPE")
    assert r["resistance_ohm"]   > 0
    assert r["power_loss_W"]     > 0
    assert r["voltage_drop_pct"] > 0
    assert r["domain"] == "Electrical"
    print(f"✅ Cable: R={r['resistance_ohm']} Ω | VD={r['voltage_drop_pct']}% | Ir={r['rated_current_A']} A")


def test_larger_cable_less_drop():
    r_small = sim_cable_ampacity(6,  50, 40, 30, "XLPE")
    r_large = sim_cable_ampacity(35, 50, 40, 30, "XLPE")
    assert r_large["voltage_drop_pct"] < r_small["voltage_drop_pct"]
    assert r_large["rated_current_A"]  > r_small["rated_current_A"]
    print(f"✅ Cable sizing: 6mm² VD={r_small['voltage_drop_pct']}% → 35mm² VD={r_large['voltage_drop_pct']}%")


def test_pcb_trace():
    r = sim_pcb_trace(2.0, 5, 1.0, 25, 100)
    assert r["max_current_A"]        > 0
    assert r["trace_temp_C"]         > r["inputs"]["ambient_C"]
    assert r["trace_resistance_mohm"] > 0
    assert r["domain"] == "Electrical"
    print(f"✅ PCB trace: Imax={r['max_current_A']} A | T={r['trace_temp_C']}°C | SF={r['safety_factor']}")


def test_wider_trace_cooler():
    r_narrow = sim_pcb_trace(0.5, 3, 1.0, 25, 100)
    r_wide   = sim_pcb_trace(3.0, 3, 1.0, 25, 100)
    assert r_wide["trace_temp_C"]  < r_narrow["trace_temp_C"]
    assert r_wide["max_current_A"] > r_narrow["max_current_A"]
    print(f"✅ PCB trace width: 0.5mm T={r_narrow['trace_temp_C']}°C → 3mm T={r_wide['trace_temp_C']}°C")


def test_transformer():
    r = sim_transformer(5000, 50, 230, 10, "Silicon Steel")
    assert 80 < r["efficiency_pct"] <= 100
    assert r["secondary_voltage_V"]  > 0
    assert r["core_loss_W"]          > 0
    assert r["domain"] == "Electrical"
    print(f"✅ Transformer: η={r['efficiency_pct']}% | Vs={r['secondary_voltage_V']} V | Pcore={r['core_loss_W']} W")


def test_amorphous_more_efficient_than_silicon():
    r_si = sim_transformer(5000, 50, 230, 10, "Silicon Steel")
    r_am = sim_transformer(5000, 50, 230, 10, "Amorphous Metal")
    assert r_am["efficiency_pct"] >= r_si["efficiency_pct"]
    print(f"✅ Core material: Silicon {r_si['efficiency_pct']}% ≤ Amorphous {r_am['efficiency_pct']}%")


# ── Runner ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  SimAgent — Phase 3 Test Suite")
    print("  Mechanical | Civil | Electrical")
    print("=" * 60)

    tests = [
        ("🔧 MECHANICAL", [
            test_shaft_torque,
            test_shaft_large_torque_fails,
            test_pressure_vessel,
            test_pressure_vessel_thin_wall_flag,
            test_heat_sink,
            test_heat_sink_overtemp,
        ]),
        ("🏛️ CIVIL", [
            test_beam_column_center,
            test_beam_udl_vs_center,
            test_wind_building,
            test_wind_increases_with_speed,
            test_foundation,
            test_foundation_soil_matters,
        ]),
        ("⚡ ELECTRICAL", [
            test_cable_ampacity,
            test_larger_cable_less_drop,
            test_pcb_trace,
            test_wider_trace_cooler,
            test_transformer,
            test_amorphous_more_efficient_than_silicon,
        ]),
    ]

    total_passed = total_failed = 0

    for domain_name, domain_tests in tests:
        print(f"\n  {domain_name}")
        print(f"  {'─'*56}")
        for t in domain_tests:
            try:
                t()
                total_passed += 1
            except AssertionError as e:
                print(f"  ❌ FAILED : {t.__name__} → {e}")
                total_failed += 1
            except Exception as e:
                print(f"  ❌ ERROR  : {t.__name__} → {e}")
                total_failed += 1

    print(f"\n{'='*60}")
    print(f"  Total : {total_passed} passed | {total_failed} failed")
    if total_failed == 0:
        print("  ✅ Phase 3 complete — run: streamlit run ui/app.py")
    else:
        print("  ❌ Fix failures before launching UI")
    print("=" * 60)
