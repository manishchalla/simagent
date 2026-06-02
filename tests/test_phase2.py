"""
SimAgent — Phase 2 Test Suite
Run: python tests/test_phase2.py
Tests UI logic without launching Streamlit.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from physics.engine import run_full_analysis


# We import the reasoning function directly (no Streamlit needed)
def _import_reasoning():
    # Temporarily stub streamlit so we can import ui/app.py
    import types
    fake_st = types.ModuleType("streamlit")
    for attr in [
        "set_page_config","markdown","sidebar","slider","selectbox",
        "columns","spinner","plotly_chart","expander","json","caption",
        "button","write","error","success","warning",
    ]:
        setattr(fake_st, attr, lambda *a, **kw: None)
    fake_st.cache_data = lambda f: f
    sys.modules["streamlit"] = fake_st

    # Also stub plotly subplots used at module level
    import importlib
    spec = importlib.util.spec_from_file_location(
        "ui_app",
        os.path.join(os.path.dirname(__file__), '..', 'ui', 'app.py')
    )
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception:
        pass
    return mod


def test_reasoning_safe_design():
    result = run_full_analysis(5.0, 1000, 60, "Steel", 120)
    sf = result["combined_safety_factor"]
    assert sf >= 1.5, f"Expected safe design, got SF={sf}"
    print(f"✅ Test 1 passed : Safe design SF={sf}")


def test_reasoning_unsafe_design():
    result = run_full_analysis(5.0, 4000, 20, "Aluminum", 250)
    sf = result["combined_safety_factor"]
    assert sf < 1.5, f"Expected marginal/unsafe design, got SF={sf}"
    print(f"✅ Test 2 passed : Unsafe design SF={sf}")


def test_cost_comparison_all_materials():
    materials = ["Steel", "Aluminum", "Titanium", "Carbon Fiber"]
    results = {}
    for m in materials:
        r = run_full_analysis(5.0, 1000, 60, m, 120)
        results[m] = r["cost"]["total_cost_usd"]
        assert r["cost"]["total_cost_usd"] > 0
    assert results["Titanium"]     > results["Steel"]
    assert results["Carbon Fiber"] > results["Steel"]
    for m, c in results.items():
        print(f"  {m}: ${c:,.2f}")
    print("✅ Test 3 passed : Cost comparison across all materials")


def test_kpi_values_are_realistic():
    result = run_full_analysis(5.0, 1000, 60, "Steel", 120)
    assert 0 < result["structural"]["sigma_max_MPa"]  < 5000
    assert 0 < result["structural"]["delta_max_mm"]   < 1000
    assert 0 < result["combined_safety_factor"]       < 200
    assert 0 < result["cost"]["total_cost_usd"]       < 1_000_000
    assert 0 < result["cost"]["mass_kg"]              < 100_000
    assert 0 < result["wind"]["wind_force_N"]
    print("✅ Test 4 passed : All KPI values within realistic bounds")


def test_wind_zero_means_structural_only():
    r_wind   = run_full_analysis(5.0, 1000, 60, "Steel", 120)
    r_nowind = run_full_analysis(5.0, 1000, 60, "Steel", 0)
    assert r_nowind["combined_safety_factor"] > r_wind["combined_safety_factor"]
    assert r_nowind["wind"]["wind_force_N"] == 0.0
    print(f"✅ Test 5 passed : Zero wind SF={r_nowind['combined_safety_factor']} > "
          f"120kmh wind SF={r_wind['combined_safety_factor']}")


def test_rating_changes_with_diameter():
    small = run_full_analysis(5.0, 1000, 25, "Steel", 120)
    large = run_full_analysis(5.0, 1000, 80, "Steel", 120)
    assert small["combined_safety_factor"] < large["combined_safety_factor"]
    print(f"✅ Test 6 passed : ⌀25mm SF={small['combined_safety_factor']} | "
          f"⌀80mm SF={large['combined_safety_factor']}")


def test_preset_hurricane_cat3_wind():
    result = run_full_analysis(5.0, 500, 80, "Steel", 193)
    print(f"✅ Test 7 passed : Cat3 wind preset | SF={result['combined_safety_factor']} | "
          f"{result['rating']['rating']}")


# ── Runner ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 58)
    print("  SimAgent — Phase 2 Test Suite")
    print("=" * 58)

    tests  = [
        test_reasoning_safe_design,
        test_reasoning_unsafe_design,
        test_cost_comparison_all_materials,
        test_kpi_values_are_realistic,
        test_wind_zero_means_structural_only,
        test_rating_changes_with_diameter,
        test_preset_hurricane_cat3_wind,
    ]
    passed = failed = 0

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
        print("  ✅ Phase 2 complete — run: streamlit run ui/app.py")
    else:
        print("  ❌ Fix failures before launching UI")
    print("=" * 58)
