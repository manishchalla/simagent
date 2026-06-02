"""
SimAgent — Phase 0 Test Suite
Run: python tests/test_phase0.py
All 9 must pass before moving to Phase 1.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from physics.engine import (
    load_materials,
    get_section_properties,
    structural_analysis,
    wind_analysis,
    calculate_cost,
    get_hurricane_rating,
    run_full_analysis,
)


def test_materials_load():
    db = load_materials()
    assert "Steel" in db
    assert "Aluminum" in db
    assert "Carbon Fiber" in db
    assert db["Steel"]["E_GPa"] == 200
    print("✅ Test 1 passed : Materials CSV loads correctly")


def test_section_properties():
    p = get_section_properties(60)
    assert p["diameter_m"] == 0.06
    assert p["area_m2"] > 0
    assert p["I_m4"] > 0
    print("✅ Test 2 passed : Section geometry correct")


def test_structural_analysis():
    """Steel 60mm rod, 1000N load, 5m span — should be comfortably safe."""
    db = load_materials()
    r = structural_analysis(5.0, 1000, 60, "Steel", db)
    assert r["sigma_max_MPa"] > 0
    assert r["delta_max_mm"] > 0
    assert r["safety_factor"] > 1.0, f"Steel 60mm/1000N should be safe, got {r['safety_factor']}"
    print(f"✅ Test 3 passed : Structural | stress={r['sigma_max_MPa']:.1f} MPa | SF={r['safety_factor']}")


def test_wind_analysis():
    db = load_materials()
    r = wind_analysis(5.0, 60, 120, "Steel", db)
    assert r["wind_force_N"] > 0
    assert r["wind_stress_MPa"] > 0
    print(f"✅ Test 4 passed : Wind | force={r['wind_force_N']} N | stress={r['wind_stress_MPa']:.3f} MPa")


def test_cost_calculation():
    db = load_materials()
    steel  = calculate_cost(5.0, 60, "Steel", db)
    carbon = calculate_cost(5.0, 60, "Carbon Fiber", db)
    assert steel["total_cost_usd"] > 0
    assert carbon["total_cost_usd"] > steel["total_cost_usd"], \
        "Carbon Fiber must cost more than Steel"
    print(f"✅ Test 5 passed : Cost | Steel=${steel['total_cost_usd']:.2f} | Carbon=${carbon['total_cost_usd']:.2f}")


def test_hurricane_rating():
    fail = get_hurricane_rating(0.8,  120)
    cat1 = get_hurricane_rating(1.6,  120)
    cat3 = get_hurricane_rating(2.5,  180)
    cat5 = get_hurricane_rating(4.0,  260)
    assert fail["category"] == 0
    assert cat1["category"] == 1
    assert cat3["category"] == 3
    assert cat5["category"] == 5
    print(f"✅ Test 6 passed : Ratings | FAIL / Cat1 / Cat3 / Cat5 correct")


def test_full_analysis():
    r = run_full_analysis(5.0, 1000, 60, "Steel", 120)
    for key in ["structural", "wind", "combined_stress_MPa",
                "combined_safety_factor", "cost", "rating"]:
        assert key in r, f"Missing key: {key}"
    print(f"✅ Test 7 passed : Full pipeline | SF={r['combined_safety_factor']} | "
          f"Cost=${r['cost']['total_cost_usd']:.2f} | {r['rating']['rating']}")


def test_larger_rod_is_safer_and_costlier():
    small = run_full_analysis(5.0, 1000, 30, "Steel", 120)
    large = run_full_analysis(5.0, 1000, 60, "Steel", 120)
    assert large["combined_safety_factor"] > small["combined_safety_factor"]
    assert large["cost"]["total_cost_usd"]  > small["cost"]["total_cost_usd"]
    print(f"✅ Test 8 passed : 30mm SF={small['combined_safety_factor']} < "
          f"60mm SF={large['combined_safety_factor']}")


def test_invalid_material_raises():
    try:
        run_full_analysis(5.0, 10000, 60, "Unobtainium", 120)
        print("❌ Test 9 FAILED : Should have raised ValueError")
    except ValueError as e:
        print(f"✅ Test 9 passed : Invalid material caught → {e}")


# ── Runner ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 58)
    print("  SimAgent — Phase 0 Test Suite")
    print("=" * 58)

    tests   = [
        test_materials_load,
        test_section_properties,
        test_structural_analysis,
        test_wind_analysis,
        test_cost_calculation,
        test_hurricane_rating,
        test_full_analysis,
        test_larger_rod_is_safer_and_costlier,
        test_invalid_material_raises,
    ]
    passed  = 0
    failed  = 0

    for t in tests:
        try:
            t()
            passed += 1
        except AssertionError as e:
            print(f"❌ FAILED : {t.__name__} → {e}")
            failed += 1
        except Exception as e:
            print(f"❌ ERROR  : {t.__name__} → {e}")
            failed += 1

    print(f"\n{'='*58}")
    print(f"  Results : {passed} passed | {failed} failed")
    if failed == 0:
        print("  ✅ Phase 0 complete — ready for Phase 1")
    else:
        print("  ❌ Fix failures before moving to Phase 1")
    print("=" * 58)
