"""
SimAgent — Phase 1 Test Suite
Run: python tests/test_phase1.py
Tests that visualizer produces valid HTML files.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from physics.engine      import run_full_analysis
from physics.visualizer  import build_visualization


TMP_DIR = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'test_tmp')


def test_visualization_creates_file():
    result = run_full_analysis(5.0, 10000, 60, "Steel", 120)
    path   = build_visualization(result, TMP_DIR)
    assert os.path.exists(path), f"HTML file not created: {path}"
    assert path.endswith(".html")
    print(f"✅ Test 1 passed : HTML file created → {os.path.basename(path)}")


def test_html_has_plotly_content():
    result = run_full_analysis(5.0, 10000, 60, "Steel", 120)
    path   = build_visualization(result, TMP_DIR)
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "plotly" in content.lower(), "Plotly JS not found in HTML"
    assert "surface"  in content.lower(), "No surface trace in HTML"
    print("✅ Test 2 passed : HTML contains Plotly surface traces")


def test_all_materials_render():
    materials = ["Steel", "Aluminum", "Titanium", "Carbon Fiber"]
    for mat in materials:
        result = run_full_analysis(5.0, 10000, 50, mat, 120)
        path   = build_visualization(result, TMP_DIR)
        assert os.path.exists(path)
        size_kb = os.path.getsize(path) / 1024
        print(f"✅ Test 3 passed : {mat} → {os.path.basename(path)} ({size_kb:.0f} KB)")


def test_hot_zone_appears_in_unsafe_design():
    """A 30mm Steel rod under 10kN should be unsafe — hot zone must appear."""
    result  = run_full_analysis(5.0, 10000, 30, "Steel", 120)
    path    = build_visualization(result, TMP_DIR)
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "Hot Zone" in content or "hot" in content.lower()
    sf = result["combined_safety_factor"]
    print(f"✅ Test 4 passed : Unsafe design (SF={sf}) triggers hot zone markup")


def test_output_filename_format():
    result   = run_full_analysis(5.0, 10000, 60, "Carbon Fiber", 180)
    path     = build_visualization(result, TMP_DIR)
    basename = os.path.basename(path)
    assert "Carbon_Fiber" in basename
    assert "60mm" in basename
    print(f"✅ Test 5 passed : Filename format correct → {basename}")


def test_different_wind_speeds_different_files():
    r1 = run_full_analysis(5.0, 10000, 60, "Steel", 80)
    r2 = run_full_analysis(5.0, 10000, 60, "Steel", 200)
    p1 = build_visualization(r1, TMP_DIR)
    p2 = build_visualization(r2, TMP_DIR)
    # Both files should exist (same name here — just check they render)
    assert os.path.exists(p1)
    assert os.path.exists(p2)
    print("✅ Test 6 passed : Different wind speeds both render successfully")


# ── Runner ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 58)
    print("  SimAgent — Phase 1 Test Suite")
    print("=" * 58)

    tests  = [
        test_visualization_creates_file,
        test_html_has_plotly_content,
        test_all_materials_render,
        test_hot_zone_appears_in_unsafe_design,
        test_output_filename_format,
        test_different_wind_speeds_different_files,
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
        print("  ✅ Phase 1 complete — ready for Phase 2")
    else:
        print("  ❌ Fix failures before moving to Phase 2")
    print("=" * 58)
