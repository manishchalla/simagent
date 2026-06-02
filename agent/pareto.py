"""
SimAgent — Phase 5: Pareto Multi-Objective Optimization
Finds the full tradeoff frontier between cost, mass, and safety.
Engineer sees ALL good designs at once, not just one answer.

2026 | Free | No APIs | Python 3.11 compatible
"""

import numpy as np
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from physics.domains import (
    sim_shaft_torque, sim_beam_column,
    sim_cable_ampacity, sim_foundation,
    load_materials,
)


MATERIALS = list(load_materials().keys())


# ── Pareto frontier ────────────────────────────────────────────────────────────
def is_pareto_dominated(costs, i):
    """
    Return True if point i is dominated by any other point.
    costs: list of (obj1, obj2) tuples — both minimised.
    """
    c_i = costs[i]
    for j, c_j in enumerate(costs):
        if j == i:
            continue
        # j dominates i if j is <= in both objectives and < in at least one
        if c_j[0] <= c_i[0] and c_j[1] <= c_i[1]:
            if c_j[0] < c_i[0] or c_j[1] < c_i[1]:
                return True
    return False


def pareto_frontier(results, obj1_key, obj2_key):
    """
    Given a list of result dicts, extract the Pareto frontier
    for two objectives (both minimised).
    Returns (frontier_results, all_results) sorted by obj1.
    """
    def _get(r, key):
        if key == "neg_sf":
            return -r.get("safety_factor", 0)
        if key == "cost":
            return r.get("cost_usd", r.get("cost_per_m_usd",
                   r.get("total_cost_usd", 1e9)))
        if key == "mass":
            return r.get("mass_kg", r.get("mass_per_m_kg", 1e9))
        return r.get(key, 1e9)

    costs = [(_get(r, obj1_key), _get(r, obj2_key)) for r in results]
    frontier = [
        results[i] for i in range(len(results))
        if not is_pareto_dominated(costs, i)
    ]
    frontier.sort(key=lambda r: _get(r, obj1_key))
    return frontier, results


# ══════════════════════════════════════════════════════════════════════════════
#  SHAFT — full design space with Pareto
# ══════════════════════════════════════════════════════════════════════════════

def pareto_shaft(torque_Nm, sf_min=1.0):
    """
    Return all feasible shaft designs + Pareto frontier (cost vs mass).
    """
    diameters = np.arange(10, 151, 5)
    lengths   = np.arange(100, 2001, 100)
    results   = []

    for mat in MATERIALS:
        for dia in diameters:
            for lng in lengths:
                try:
                    r = sim_shaft_torque(float(dia), float(lng), torque_Nm, mat)
                    if r["safety_factor"] >= sf_min:
                        r["cost_usd"] = r.get("cost_usd", 0)
                        r["_label"]   = mat + " dia=" + str(int(dia)) + "mm L=" + str(int(lng)) + "mm"
                        results.append(r)
                except Exception:
                    pass

    return pareto_frontier(results, "cost", "mass")


# ══════════════════════════════════════════════════════════════════════════════
#  BEAM — full design space with Pareto
# ══════════════════════════════════════════════════════════════════════════════

def pareto_beam(span_m, load_N, load_type="center", sf_min=1.0):
    """Return all feasible beam designs + Pareto frontier (cost vs mass)."""
    widths  = np.arange(50, 401, 25)
    heights = np.arange(100, 601, 25)
    results = []

    for mat in MATERIALS:
        for w in widths:
            for h in heights:
                if h < w:
                    continue
                try:
                    r = sim_beam_column(span_m, load_N, float(w), float(h), mat, load_type)
                    if r["safety_factor"] >= sf_min:
                        r["_label"] = mat + " " + str(int(w)) + "x" + str(int(h)) + "mm"
                        results.append(r)
                except Exception:
                    pass

    return pareto_frontier(results, "cost", "mass")


# ══════════════════════════════════════════════════════════════════════════════
#  CABLE — full design space with Pareto
# ══════════════════════════════════════════════════════════════════════════════

def pareto_cable(length_m, current_A, ambient_C=30, sf_min=1.0):
    """Return all feasible cable designs + Pareto frontier (cost vs vdrop)."""
    sizes       = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120]
    insulations = ["PVC", "XLPE", "EPR"]
    results     = []

    for insul in insulations:
        for sz in sizes:
            try:
                r = sim_cable_ampacity(sz, length_m, current_A, ambient_C, insul)
                if r["safety_factor"] >= sf_min:
                    r["cost_usd"] = sz * length_m * 0.08
                    r["mass_kg"]  = sz * length_m * 8.9e-3
                    r["_label"]   = str(sz) + "mm2 " + insul
                    results.append(r)
            except Exception:
                pass

    return pareto_frontier(results, "cost", "voltage_drop_pct")


# ══════════════════════════════════════════════════════════════════════════════
#  DESIGN COMPARISON  — compare up to 4 specific designs side by side
# ══════════════════════════════════════════════════════════════════════════════

def compare_designs(designs):
    """
    designs: list of result dicts (already computed)
    Returns a comparison summary dict with winner per category.
    """
    if not designs:
        return {}

    metrics = {
        "safety_factor": "highest",
        "cost_usd":      "lowest",
        "mass_kg":       "lowest",
    }

    winners = {}
    for metric, direction in metrics.items():
        vals = []
        for d in designs:
            v = d.get(metric, d.get("cost_per_m_usd",
                d.get("total_cost_usd",
                d.get("mass_per_m_kg", None))))
            vals.append(v)

        valid = [(i, v) for i, v in enumerate(vals) if v is not None]
        if not valid:
            continue

        if direction == "highest":
            best_i = max(valid, key=lambda x: x[1])[0]
        else:
            best_i = min(valid, key=lambda x: x[1])[0]

        winners[metric] = best_i

    return {
        "designs": designs,
        "winners": winners,
        "n":       len(designs),
    }


# ── CLI test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  SimAgent — Phase 5: Pareto Optimizer")
    print("=" * 60)

    print("\n🔧 SHAFT Pareto (torque=500Nm, SF>=1.5)")
    frontier, all_r = pareto_shaft(500, sf_min=1.5)
    print("  All feasible:", len(all_r))
    print("  Pareto frontier:", len(frontier))
    for r in frontier[:4]:
        c = r.get("cost_usd", 0)
        m = r.get("mass_kg", 0)
        print("   ", r["_label"], "  SF=" + str(r["safety_factor"]),
              " cost=$" + str(round(c, 2)), " mass=" + str(m) + "kg")

    print("\n🏛️ BEAM Pareto (span=6m, load=10kN, SF>=1.5)")
    frontier2, all_r2 = pareto_beam(6.0, 10000, sf_min=1.5)
    print("  All feasible:", len(all_r2))
    print("  Pareto frontier:", len(frontier2))
    for r in frontier2[:4]:
        print("   ", r["_label"], "  SF=" + str(r["safety_factor"]),
              " cost=$" + str(r.get("cost_usd", "?")),
              " mass=" + str(r.get("mass_kg", "?")) + "kg")

    print("\n✅ Phase 5 Pareto engine complete")
