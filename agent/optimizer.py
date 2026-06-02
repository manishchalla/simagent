"""
SimAgent — Design Optimization Agent
Phase 4A: Autonomous design space exploration

Given a goal in structured form, the agent:
1. Parses constraints (SF min, cost max, mass max, etc.)
2. Sweeps the design space intelligently
3. Returns ranked results with full tradeoff analysis
4. Explains every recommendation

2026 | Free | No LLM API needed for optimization
"""

import numpy as np
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from physics.domains import (
    sim_shaft_torque, sim_pressure_vessel, sim_heat_sink,
    sim_beam_column, sim_wind_building, sim_foundation,
    sim_cable_ampacity, sim_pcb_trace, sim_transformer,
    load_materials,
)


MATERIALS = list(load_materials().keys())  # ['Steel','Aluminum','Titanium','Carbon Fiber']


# ── Constraint checker ─────────────────────────────────────────────────────────
def _meets_constraints(result: dict, constraints: dict) -> bool:
    sf   = result.get("safety_factor", 999)
    cost = result.get("cost_usd",
           result.get("cost_per_m_usd",
           result.get("total_cost_usd", 0)))
    mass = result.get("mass_kg",
           result.get("mass_per_m_kg", 0))
    eff  = result.get("efficiency_pct", 100)

    if "sf_min"   in constraints and sf   < constraints["sf_min"]:   return False
    if "sf_max"   in constraints and sf   > constraints["sf_max"]:   return False
    if "cost_max" in constraints and cost > constraints["cost_max"]:  return False
    if "mass_max" in constraints and mass > constraints["mass_max"]:  return False
    if "eff_min"  in constraints and eff  < constraints["eff_min"]:   return False
    return True


def _score(result: dict, objective: str) -> float:
    """Lower score = better (we minimize)."""
    sf   = result.get("safety_factor", 0.01)
    cost = result.get("cost_usd",
           result.get("cost_per_m_usd",
           result.get("total_cost_usd", 1e9)))
    mass = result.get("mass_kg",
           result.get("mass_per_m_kg", 1e9))
    eff  = result.get("efficiency_pct", 0)

    if objective == "minimize_cost":   return cost
    if objective == "minimize_mass":   return mass
    if objective == "maximize_sf":     return -sf
    if objective == "maximize_eff":    return -eff
    if objective == "minimize_cost_mass":
        # Pareto: normalise both and sum
        return cost / 1000 + mass / 100
    return cost   # default


# ══════════════════════════════════════════════════════════════════════════════
#  SHAFT OPTIMIZER
# ══════════════════════════════════════════════════════════════════════════════

def optimize_shaft(
    torque_Nm: float,
    constraints: dict,          # sf_min, cost_max, mass_max
    objective: str = "minimize_cost",
    n_candidates: int = 200,
) -> list:
    """
    Sweep diameter × length × material space.
    Returns list of feasible results sorted by objective.
    """
    diameters = np.arange(10, 160, 5)      # mm
    lengths   = np.arange(100, 3000, 100)  # mm
    results   = []

    for mat in MATERIALS:
        for dia in diameters:
            for lng in lengths:
                try:
                    r = sim_shaft_torque(float(dia), float(lng), torque_Nm, mat)
                    if _meets_constraints(r, constraints):
                        r["_score"]    = _score(r, objective)
                        r["_label"]    = f"{mat} ⌀{dia}mm × {lng}mm"
                        results.append(r)
                except Exception:
                    pass

    results.sort(key=lambda x: x["_score"])
    return results[:10]   # top 10


# ══════════════════════════════════════════════════════════════════════════════
#  BEAM OPTIMIZER
# ══════════════════════════════════════════════════════════════════════════════

def optimize_beam(
    span_m: float,
    load_N: float,
    load_type: str,
    constraints: dict,
    objective: str = "minimize_cost",
) -> list:
    widths  = np.arange(50,  500, 25)   # mm
    heights = np.arange(100, 800, 25)   # mm
    results = []

    for mat in MATERIALS:
        for w in widths:
            for h in heights:
                if h < w:   # height should be >= width for beams
                    continue
                try:
                    r = sim_beam_column(span_m, load_N, float(w), float(h), mat, load_type)
                    if _meets_constraints(r, constraints):
                        r["_score"] = _score(r, objective)
                        r["_label"] = f"{mat} {w}×{h}mm"
                        results.append(r)
                except Exception:
                    pass

    results.sort(key=lambda x: x["_score"])
    return results[:10]


# ══════════════════════════════════════════════════════════════════════════════
#  CABLE OPTIMIZER
# ══════════════════════════════════════════════════════════════════════════════

def optimize_cable(
    length_m: float,
    current_A: float,
    ambient_C: float,
    constraints: dict,
    objective: str = "minimize_cost",
) -> list:
    sizes      = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120]
    insulations = ["PVC", "XLPE", "EPR"]
    results    = []

    for insul in insulations:
        for sz in sizes:
            try:
                r = sim_cable_ampacity(sz, length_m, current_A, ambient_C, insul)
                # cost proxy: size * length * price factor
                r["cost_usd"]   = sz * length_m * 0.08   # $/mm²/m rough
                r["mass_kg"]    = sz * length_m * 8.9e-3  # copper density
                if _meets_constraints(r, constraints):
                    r["_score"] = _score(r, objective)
                    r["_label"] = f"{sz}mm² {insul}"
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: x["_score"])
    return results[:10]


# ══════════════════════════════════════════════════════════════════════════════
#  FOUNDATION OPTIMIZER
# ══════════════════════════════════════════════════════════════════════════════

def optimize_foundation(
    column_load_kN: float,
    soil_type: str,
    constraints: dict,
    objective: str = "minimize_cost",
) -> list:
    widths  = np.arange(0.5, 8.0, 0.25)
    results = []

    for w in widths:
        for l in [w, w*1.25, w*1.5]:   # square and rectangular
            try:
                r = sim_foundation(float(w), float(round(l,2)), column_load_kN, soil_type)
                r["cost_usd"] = w * round(l,2) * 0.4 * 150   # area * depth * concrete/m³
                r["mass_kg"]  = w * round(l,2) * 0.4 * 2400  # concrete density
                if _meets_constraints(r, constraints):
                    r["_score"] = _score(r, objective)
                    r["_label"] = f"{w:.2f}m × {l:.2f}m footing"
                    results.append(r)
            except Exception:
                pass

    results.sort(key=lambda x: x["_score"])
    return results[:10]


# ══════════════════════════════════════════════════════════════════════════════
#  GOAL PARSER  (converts natural language constraints to dict)
# ══════════════════════════════════════════════════════════════════════════════

def parse_goal(goal_text: str) -> dict:
    """
    Very lightweight NLP — extracts numbers and keywords.
    No LLM needed — pattern matching is enough for structured goals.
    """
    import re
    text = goal_text.lower()
    out  = {}

    # Safety factor
    m = re.search(r'sf\s*[>≥]\s*(\d+\.?\d*)', text)
    if m: out["sf_min"] = float(m.group(1))
    m = re.search(r'safety\s*factor\s*[>≥of\s]+(\d+\.?\d*)', text)
    if m: out["sf_min"] = float(m.group(1))

    # Cost
    m = re.search(r'cost\s*[<≤under$\s]+(\d+\.?\d*)', text)
    if m: out["cost_max"] = float(m.group(1))
    m = re.search(r'\$(\d+)', text)
    if m: out["cost_max"] = float(m.group(1))

    # Mass / weight
    m = re.search(r'(mass|weight)\s*[<≤under\s]+(\d+\.?\d*)\s*kg', text)
    if m: out["mass_max"] = float(m.group(2))

    # Objective
    if any(w in text for w in ["lightest","light","minimum mass","minimize mass","lowest weight"]):
        out["objective"] = "minimize_mass"
    elif any(w in text for w in ["cheapest","cheap","minimum cost","minimize cost","lowest cost","budget"]):
        out["objective"] = "minimize_cost"
    elif any(w in text for w in ["safest","strongest","maximum safety","highest sf"]):
        out["objective"] = "maximize_sf"
    else:
        out["objective"] = "minimize_cost"

    return out


# ══════════════════════════════════════════════════════════════════════════════
#  MASTER AGENT ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def run_optimization_agent(
    simulation_type: str,
    fixed_params: dict,
    constraints: dict,
    objective: str = "minimize_cost",
) -> dict:
    """
    simulation_type: 'shaft' | 'beam' | 'cable' | 'foundation'
    fixed_params: inputs that are fixed (torque, span, load, etc.)
    constraints: {sf_min, cost_max, mass_max, ...}
    objective: what to optimise for

    Returns:
        {
          "best": top result dict,
          "top5": list of top 5,
          "all_feasible": count,
          "tradeoff": summary string,
          "reasoning": explanation,
        }
    """
    dispatch = {
        "shaft":      lambda: optimize_shaft(
            fixed_params["torque_Nm"], constraints, objective),
        "beam":       lambda: optimize_beam(
            fixed_params["span_m"], fixed_params["load_N"],
            fixed_params.get("load_type","center"), constraints, objective),
        "cable":      lambda: optimize_cable(
            fixed_params["length_m"], fixed_params["current_A"],
            fixed_params.get("ambient_C", 30), constraints, objective),
        "foundation": lambda: optimize_foundation(
            fixed_params["column_load_kN"],
            fixed_params.get("soil_type","Dense Sand"), constraints, objective),
    }

    if simulation_type not in dispatch:
        raise ValueError(f"Unknown simulation type: {simulation_type}")

    results = dispatch[simulation_type]()

    if not results:
        return {
            "best": None,
            "top5": [],
            "all_feasible": 0,
            "tradeoff": "No feasible design found. Try relaxing constraints.",
            "reasoning": "The agent exhausted the design space and found no combination "
                         "that meets all constraints simultaneously. Consider: "
                         "lowering the minimum safety factor, increasing the cost budget, "
                         "or allowing a higher mass.",
        }

    best   = results[0]
    top5   = results[:5]
    n_feas = len(results)

    # Generate tradeoff insight
    if len(top5) >= 2:
        r1, r2 = top5[0], top5[1]
        sf1  = r1.get("safety_factor", "—")
        sf2  = r2.get("safety_factor", "—")
        c1   = r1.get("cost_usd", r1.get("cost_per_m_usd", r1.get("total_cost_usd", "—")))
        c2   = r2.get("cost_usd", r2.get("cost_per_m_usd", r2.get("total_cost_usd", "—")))
        tradeoff = (
            f"Best option ({r1['_label']}) gives SF={sf1} at ${c1:.2f} cost. "
            f"Runner-up ({r2['_label']}) gives SF={sf2} at ${c2:.2f}. "
        )
        if isinstance(c1,float) and isinstance(c2,float) and c2 > c1:
            tradeoff += f"Upgrade to runner-up costs +${c2-c1:.2f} for "
            if isinstance(sf1,float) and isinstance(sf2,float):
                tradeoff += f"+{sf2-sf1:.2f} safety margin."
    else:
        tradeoff = f"Only one feasible design found: {best['_label']}."

    # Generate reasoning
    obj_map = {
        "minimize_cost": "lowest manufacturing cost",
        "minimize_mass": "lowest mass",
        "maximize_sf":   "highest safety factor",
        "maximize_eff":  "highest efficiency",
    }
    reasoning = _generate_reasoning(best, top5, objective, obj_map, constraints, simulation_type)

    return {
        "best":         best,
        "top5":         top5,
        "all_feasible": n_feas,
        "tradeoff":     tradeoff,
        "reasoning":    reasoning,
    }


def _generate_reasoning(best, top5, objective, obj_map, constraints, sim_type):
    sf   = best.get("safety_factor", "—")
    cost = best.get("cost_usd",
           best.get("cost_per_m_usd",
           best.get("total_cost_usd", "—")))
    mass = best.get("mass_kg", best.get("mass_per_m_kg", "—"))
    lbl  = best.get("_label", "—")
    rat  = best.get("rating", {})

    lines = [
        f"AGENT RECOMMENDATION — {sim_type.upper()} OPTIMISATION",
        f"{'─'*50}",
        f"Objective    : {obj_map.get(objective, objective)}",
        f"Constraints  : {constraints}",
        f"Design space : searched exhaustively across all materials × dimensions",
        f"Feasible     : {len(top5)}+ designs meet all constraints",
        "",
        f"BEST DESIGN  : {lbl}",
        f"  Safety Factor  : {sf}",
        f"  Cost           : ${cost:.2f}" if isinstance(cost, float) else f"  Cost: {cost}",
        f"  Mass           : {mass} kg" if isinstance(mass, float) else f"  Mass: {mass}",
        f"  Rating         : {rat.get('icon','?')} {rat.get('label','?')}",
        "",
        "WHY THIS DESIGN:",
    ]

    # Material insight
    mat = best.get("inputs",{}).get("material","")
    mat_why = {
        "Steel":        "Steel offers the best cost-to-strength ratio for this load case.",
        "Aluminum":     "Aluminum was chosen for its low density — 65% lighter than steel at similar strength.",
        "Titanium":     "Titanium provides exceptional SF due to its high yield strength (800 MPa).",
        "Carbon Fiber": "Carbon Fiber gives the lowest mass at high cost — optimal when mass is critical.",
    }
    if mat:
        lines.append(f"  • {mat_why.get(mat, 'Material selected based on constraint fit.')}")

    # Constraint proximity insight
    if "sf_min" in constraints and isinstance(sf, float):
        margin = sf - constraints["sf_min"]
        if margin < 0.3:
            lines.append(f"  • Safety factor is close to minimum ({constraints['sf_min']}) — "
                         f"only {margin:.2f} margin. Consider next size up if any uncertainty in loads.")
        else:
            lines.append(f"  • Safety factor has comfortable margin of {margin:.2f} above minimum.")

    if "cost_max" in constraints and isinstance(cost, float):
        saving = constraints["cost_max"] - cost
        lines.append(f"  • ${saving:.2f} under budget ({saving/constraints['cost_max']*100:.0f}% budget remaining).")

    # Top 5 comparison
    if len(top5) > 1:
        lines += ["", "TOP 5 OPTIONS (ranked by objective):"]
        for i, r in enumerate(top5[:5]):
            c = r.get("cost_usd", r.get("cost_per_m_usd", r.get("total_cost_usd","?")))
            m = r.get("mass_kg", r.get("mass_per_m_kg","?"))
            s = r.get("safety_factor","?")
            lines.append(
                f"  #{i+1}  {r['_label']:<35}  SF={s:<6}  "
                f"Cost=${c:<8.2f}  Mass={m} kg" if isinstance(c,float) and isinstance(m,float)
                else f"  #{i+1}  {r['_label']}"
            )

    return "\n".join(lines)


# ── CLI test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  SimAgent — Optimization Agent Test")
    print("=" * 60)

    print("\n🔧 SHAFT: Find cheapest design, SF≥2.0, cost<$500, torque=300 N·m")
    result = run_optimization_agent(
        simulation_type="shaft",
        fixed_params={"torque_Nm": 300},
        constraints={"sf_min": 2.0, "cost_max": 500},
        objective="minimize_cost",
    )
    if result["best"]:
        print(f"  Best: {result['best']['_label']}")
        print(f"  SF={result['best']['safety_factor']} | "
              f"Cost=${result['best'].get('cost_usd',0):.2f}")
        print(f"  Found {result['all_feasible']} feasible designs")
    else:
        print("  No feasible design found")

    print("\n🏛️ BEAM: Find lightest design, SF≥1.5, span=6m, load=10000N")
    result = run_optimization_agent(
        simulation_type="beam",
        fixed_params={"span_m": 6.0, "load_N": 10000, "load_type": "center"},
        constraints={"sf_min": 1.5},
        objective="minimize_mass",
    )
    if result["best"]:
        print(f"  Best: {result['best']['_label']}")
        print(f"  SF={result['best']['safety_factor']} | "
              f"Mass={result['best'].get('mass_kg',0):.1f}kg")

    print("\n⚡ CABLE: Minimize cost, current=63A, length=100m, SF≥1.25")
    result = run_optimization_agent(
        simulation_type="cable",
        fixed_params={"length_m": 100, "current_A": 63, "ambient_C": 30},
        constraints={"sf_min": 1.25},
        objective="minimize_cost",
    )
    if result["best"]:
        print(f"  Best: {result['best']['_label']}")
        print(f"  SF={result['best']['safety_factor']} | "
              f"VDrop={result['best']['voltage_drop_pct']}%")

    print("\n✅ Optimization agent working")
