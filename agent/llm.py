"""
SimAgent — Groq LLM Integration
Replaces hardcoded reasoning strings with real LLM calls.
Uses llama-3.1-8b-instant on Groq free tier.

Get API key free at: https://console.groq.com
Set env var: GROQ_API_KEY=your_key_here

2026 | Groq Free Tier | llama-3.1-8b-instant
"""

import os
import json
from groq import Groq

MODEL = "llama-3.1-8b-instant"   # fastest, 14400 req/day free


def _client():
    key = os.environ.get("GROQ_API_KEY", "")
    if not key:
        raise ValueError(
            "GROQ_API_KEY not set. "
            "Get a free key at https://console.groq.com "
            "then set: GROQ_API_KEY=your_key"
        )
    return Groq(api_key=key)


def groq_available() -> bool:
    """Check if Groq API key is configured."""
    return bool(os.environ.get("GROQ_API_KEY", "").strip())


# ── 1. LLM Reasoning — replaces hardcoded quick_reasoning() ───────────────────
def llm_reasoning(result: dict, compliance_report=None) -> str:
    """
    Given a simulation result dict (and optional compliance report),
    ask the LLM to produce a concise engineering reasoning trace.
    Returns plain text (no HTML — UI wraps it).
    Falls back to empty string on error so UI still works.
    """
    sim    = result.get("simulation", "")
    domain = result.get("domain", "")
    inp    = result.get("inputs", {})
    sf     = result.get("safety_factor", "N/A")
    rat    = result.get("rating", {}).get("label", "")

    # Compact result summary for the prompt (keep tokens low)
    key_values = {}
    skip = {"inputs", "rating", "simulation", "domain", "_label", "_score",
            "warning", "thin_wall_valid", "drift_ok", "fatigue_life",
            "wind_category", "drift_ratio"}
    for k, v in result.items():
        if k not in skip and not k.startswith("_") and isinstance(v, (int, float)):
            key_values[k] = round(v, 3)

    # Compliance summary
    comp_summary = ""
    if compliance_report:
        fails = [c.code + ": " + c.rule for c in compliance_report.failures]
        warns = [c.code + ": " + c.rule for c in compliance_report.warnings]
        if fails:
            comp_summary = "FAILURES: " + "; ".join(fails[:3])
        if warns:
            comp_summary += " WARNINGS: " + "; ".join(warns[:2])

    prompt = (
        "You are a senior " + domain + " engineer reviewing a simulation result.\n"
        "Simulation: " + sim + "\n"
        "Inputs: " + str(inp) + "\n"
        "Key results: " + str(key_values) + "\n"
        "Safety factor: " + str(sf) + " — Rating: " + rat + "\n"
        + (("Compliance: " + comp_summary + "\n") if comp_summary else "") +
        "\n"
        "Write a concise 4-6 line engineering assessment covering:\n"
        "1. Whether this design is safe and why\n"
        "2. The most critical result and what it means physically\n"
        "3. One specific, actionable recommendation\n"
        "Be direct, technical, and specific to these exact numbers. "
        "No bullet points. Plain text only."
    )

    try:
        client = _client()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=250,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return ""   # silent fallback — UI shows static reasoning instead


# ── 2. LLM Goal Parser — replaces regex parse_goal() ──────────────────────────
def llm_parse_goal(goal_text: str, simulation_type: str) -> dict:
    """
    Use LLM to extract constraints from plain-English goals.
    Much more flexible than regex — handles natural phrasing.

    Returns dict with keys: sf_min, cost_max, mass_max, objective
    Falls back to regex parser on error.
    """
    prompt = (
        "Extract engineering constraints from this goal for a " + simulation_type + " design.\n"
        "Goal: \"" + goal_text + "\"\n\n"
        "Return ONLY valid JSON with these keys (omit any not mentioned):\n"
        "{\n"
        '  "sf_min": <minimum safety factor as float, e.g. 2.0>,\n'
        '  "cost_max": <maximum cost in USD as float, e.g. 200.0>,\n'
        '  "mass_max": <maximum mass in kg as float, e.g. 50.0>,\n'
        '  "objective": <"minimize_cost" | "minimize_mass" | "maximize_sf">\n'
        "}\n\n"
        "Rules:\n"
        "- If goal says cheapest/minimum cost/budget, objective = minimize_cost\n"
        "- If goal says lightest/minimum mass/weight, objective = minimize_mass\n"
        "- If goal says safest/strongest, objective = maximize_sf\n"
        "- Default objective = minimize_cost\n"
        "- Only include keys explicitly mentioned in the goal\n"
        "Return JSON only, no explanation."
    )

    try:
        client = _client()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=120,
        )
        text = resp.choices[0].message.content.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception:
        # Fall back to regex parser
        from agent.optimizer import parse_goal
        return parse_goal(goal_text)


# ── 3. LLM Design Advisor — new feature: ask anything about your design ────────
def llm_ask(question: str, result: dict) -> str:
    """
    Let engineer ask any free-form question about their simulation result.
    e.g. "Why is my safety factor so low?" or "What would happen if I doubled the diameter?"
    """
    sim  = result.get("simulation", "")
    inp  = result.get("inputs", {})
    sf   = result.get("safety_factor", "N/A")
    rat  = result.get("rating", {}).get("label", "")

    key_values = {
        k: round(v, 3) for k, v in result.items()
        if isinstance(v, (int, float)) and not k.startswith("_")
    }

    prompt = (
        "You are a senior engineering advisor. "
        "An engineer has run a " + sim + " simulation and has a question.\n\n"
        "Current design inputs: " + str(inp) + "\n"
        "Results: " + str(key_values) + "\n"
        "Safety factor: " + str(sf) + " (" + rat + ")\n\n"
        "Engineer's question: " + question + "\n\n"
        "Answer in 3-5 sentences. Be specific to their exact numbers. "
        "If suggesting a change, give the specific value to use."
    )

    try:
        client = _client()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=200,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return "Groq API error: " + str(e) + ". Check your GROQ_API_KEY."


# ── CLI test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, "..")
    from physics.domains import sim_shaft_torque, sim_beam_column
    from agent.compliance import run_compliance_check

    if not groq_available():
        print("❌ GROQ_API_KEY not set")
        print("   Get free key: https://console.groq.com")
        print("   Then: set GROQ_API_KEY=your_key (Windows)")
        print("         export GROQ_API_KEY=your_key (Mac/Linux)")
        sys.exit(1)

    print("Testing Groq integration...")

    # Test 1: reasoning
    r = sim_shaft_torque(50, 500, 200, "Steel")
    rpt = run_compliance_check(r)
    reasoning = llm_reasoning(r, rpt)
    print("\n✅ LLM Reasoning:\n" + reasoning)

    # Test 2: goal parsing
    goal = "lightest shaft I can get, safety factor must be above 2.5"
    parsed = llm_parse_goal(goal, "shaft")
    print("\n✅ LLM Goal Parser:", parsed)

    # Test 3: Q&A
    answer = llm_ask("Why is my safety factor this value and how do I increase it?", r)
    print("\n✅ LLM Q&A:\n" + answer)
