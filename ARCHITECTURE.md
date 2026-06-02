# ARCHITECTURE.md — SimAgent Design & Implementation

**2026 | Python 3.11+ | Multi-domain Simulation Engine | AI-Driven Optimization**

---

## System Overview

SimAgent is a layered, domain-driven architecture that separates concerns into four main modules:

```
┌─────────────────────────────────────────────────────────┐
│                    UI Layer (Streamlit)                 │
│              ui/app.py — Web Interface                  │
├─────────────────────────────────────────────────────────┤
│              Agent Layer (AI Orchestration)              │
│  agent/optimizer.py    — Goal parsing & optimization    │
│  agent/pareto.py       — Multi-objective tradeoffs      │
│  agent/compliance.py   — Standards validation           │
│  agent/report.py       — PDF generation                 │
│  agent/llm.py          — LLM integration (Groq)         │
├─────────────────────────────────────────────────────────┤
│           Physics Layer (Engineering Simulations)        │
│  physics/engine.py     — Core simulation algorithms     │
│  physics/domains.py    — Simulation wrappers (9 types)  │
│  physics/visualizer.py — Plotly charts & 3D models     │
├─────────────────────────────────────────────────────────┤
│               Data Layer (Materials & Rules)             │
│  data/materials.csv    — Material properties database   │
│  docs/rules/*.md       — Engineering standards (9 codes)|
└─────────────────────────────────────────────────────────┘
```

---

## Module Descriptions

### 1. UI Layer (`ui/app.py`)

**Purpose:** Streamlit web interface for user interaction

**Key Components:**
- **Tabs:** Explore | Optimize | Pareto | Compare | Reports
- **Input widgets:** Sliders, dropdowns, text input for goals
- **Output visualization:** Plotly 3D charts, compliance indicators, cost breakdowns
- **State management:** Streamlit session state for multi-step workflows

**Key Functions:**
```python
st.set_page_config()          # Configure UI theme
st.tabs()                      # Create tabbed interface
streamlit_plotly_render()      # Render 3D visualization
st.download_button()           # Export PDF reports
```

**Flow:**
```
User Input → Physics Simulation → Optimization → Visualization → Export
```

---

### 2. Agent Layer

#### `agent/optimizer.py`
**Purpose:** Parse user goals and find optimal designs

**Key Functions:**
- `parse_goal(goal_text)` — Parse plain-English design intent into objectives and constraints
- `optimize_shaft(torque, sf_min, materials_db)` — Sweep design space and rank by objective
- `optimize_beam(span, load, sf_min, materials_db)` — Similar for structural members
- `run_optimization_agent(goal, simulation_type, materials_db)` — Main orchestrator

**Algorithm:**
```
1. Parse goal → extract {objective, constraints}
2. Generate candidate designs (100+ combinations)
3. Filter by constraints (SF, cost, size, etc.)
4. Score by objective (minimize cost, weight, etc.)
5. Return top-5 ranked designs + reasoning
```

**Complexity:** O(N × M) where N = parameter sweep resolution, M = constraint checks

---

#### `agent/pareto.py`
**Purpose:** Generate Pareto frontier for multi-objective visualization

**Key Functions:**
- `pareto_frontier(results, obj1_key, obj2_key)` — Filter dominated designs
- `is_pareto_dominated(costs, i)` — Check if design i is Pareto-optimal
- `compare_designs(designs)` — Create comparison table

**Algorithm (Pareto Filtering):**
```
Dominated?(design_i) =
  ∃ design_j such that:
    objective_1(j) >= objective_1(i) AND
    objective_2(j) >= objective_2(i) AND
    at least one is strictly better
```

**Output:** ~10-20 Pareto-optimal designs from 100 candidates

---

#### `agent/compliance.py`
**Purpose:** Validate designs against real engineering standards

**Key Functions:**
- `check_shaft(result)` → CheckResult[] — ASME B106.1M compliance
- `check_pressure_vessel(result)` → CheckResult[] — ASME BPVC VIII
- `check_beam(result)` → CheckResult[] — AISC 360-22
- `check_cable_ampacity(result)` → CheckResult[] — NEC 2023 / IEC 60364
- `run_compliance_check(simulation_type, result)` — Router

**Data Structure:**
```python
@dataclass
class CheckResult:
    status: str      # "PASS" | "WARN" | "FAIL"
    code: str        # "ASME B106.1M §3.2"
    rule: str        # English description
    actual: str      # What design achieved
    required: str    # What standard requires
    fix: str         # How to fix if failed
    severity: int    # 1=info, 2=warn, 3=critical
```

---

#### `agent/llm.py`
**Purpose:** LLM integration for reasoning and natural language explanations

**Key Functions:**
- `groq_available()` → bool — Check if Groq API key is set
- `llm_reasoning(result, compliance_report)` → str — Explain design choices
- `llm_parse_goal(goal_text, simulation_type)` → dict — Parse natural language goals
- `llm_ask(question, result)` → str — Answer follow-up questions

**Provider:** Groq API (free tier, 1000+ requests/month)

**Fallback:** Regex-based parsing if LLM unavailable

---

#### `agent/report.py`
**Purpose:** Generate professional PDF reports

**Key Functions:**
- `generate_report(simulation, design, compliance, title)` → bytes
- PDF sections:
  - Design specifications
  - Physics calculations with formulas
  - Compliance checklist (✅/❌/⚠️)
  - Cost breakdown
  - Pareto frontier chart
  - Top 5 alternatives
  - Sign-off page for audits

**Library:** ReportLab (Python PDF generation)

---

### 3. Physics Layer

#### `physics/engine.py`
**Purpose:** Core physics algorithms (vectorized with NumPy)

**Key Functions:**
- `load_materials()` → dict — Parse materials.csv
- `structural_analysis(span, load, section, material, db)` — Beam bending
- `wind_analysis(height, width, wind_speed, exposure, db)` → dict
- `thermal_analysis(power, geometry, material)` → dict
- `calculate_cost(material, geometry, quantity)` → float

**Performance:**
- Single simulation: **< 10 ms** (vectorized NumPy)
- 100-design sweep: **< 500 ms**
- Pareto filtering: **< 100 ms**

**Numerical Methods:**
- Deflection: Singularity method (closed-form solutions)
- Thermal: Finite difference (1D simplification)
- Stress: Classical mechanics formulas (Euler-Bernoulli, torsion theory)

---

#### `physics/domains.py`
**Purpose:** Simulation wrappers for 9 engineering domains

**Wrapper Pattern:**
```python
def sim_shaft_torque(inputs: dict) -> dict:
    """
    Validate inputs → call engine → return standardized result

    Returns: {
        'safety_factor': float,
        'shear_stress_MPa': float,
        'angle_of_twist_deg': float,
        'fatigue_life': str,
        'cost_USD': float,
        'inputs': dict,  # Echo for audit trail
        'warnings': [str],
    }
    """
```

**All 9 domains follow same pattern** for consistency and testing.

---

#### `physics/visualizer.py`
**Purpose:** 3D and 2D visualizations with Plotly

**Key Functions:**
- `viz_shaft_3d(result)` → plotly.Graph_objects.Figure
- `viz_beam_deflection(result)` → Figure
- `viz_pareto_frontier(results)` → Figure (interactive cost-vs-safety)
- `viz_compliance_radar(checks)` → Figure (radar chart for pass/fail)

**Features:**
- Interactive hover tooltips
- Export as HTML
- Dark theme (Streamlit integration)
- Responsive to viewport size

---

### 4. Data Layer

#### `data/materials.csv`
**Format:**
```
Material,E_GPa,Yield_MPa,Density_kg_m3,Cost_USD_per_kg,Thermal_W_mK,Resistivity_ohm_m
Steel,200,250,7850,2.5,50,0.000000172
Aluminum,70,310,2700,15,160,0.0000000265
...
```

**Usage:**
```python
db = load_materials()
steel = db["Steel"]
E = steel["E_GPa"]  # Young's modulus
```

---

#### `docs/rules/` (Standards Documentation)
**Files:**
- `ASME_B106_1M_SHAFTS.md` — Shaft design
- `ASME_BPVC_VIII_PRESSURE.md` — Pressure vessels
- `AISC_360_22_STEEL.md` — Structural steel
- `ASCE_7_22_WIND.md` — Wind loading
- `NEC_2023_IEC_60364_CABLE.md` — Electrical ampacity
- `IPC_2221B_PCB.md` — PCB trace design

**Purpose:**
- Reference for engineers
- Documentation for audit trails
- Linked from compliance checklist
- Extensible: add new standards by creating new file + updating `compliance.py`

---

## Data Flow: Example (Shaft Optimization)

```
User Goal: "cheapest shaft for 300 Nm, SF > 2.0, cost < $200"
     ↓
agent/optimizer.parse_goal()
     → {"torque_Nm": 300, "objective": "minimize_cost", "constraints": {"SF": 2.0, "cost": 200}}
     ↓
physics/domains.sim_shaft_torque() × 100 designs
     → [{"diameter": 30, "material": "Steel", "SF": 2.5, "cost": $150}, ...]
     ↓
agent/pareto.pareto_frontier()
     → Filter to Pareto-optimal
     ↓
agent/compliance.check_shaft()
     → [CheckResult(status="PASS", code="ASME B106.1M §3.2", ...), ...]
     ↓
ui/app.py visualizes results + compliance
     ↓
User selects design → agent/report.generate_report() → PDF export
```

---

## Design Patterns

### 1. **Result Dictionary Pattern**
All simulations return standardized dicts:
```python
{
    'safety_factor': 2.5,
    'stress_max_MPa': 150,
    'deflection_mm': 5,
    'cost_USD': 145,
    'inputs': {...},  # Echo inputs for audit
    'warnings': [],
}
```

**Benefit:** Easy to chain operations, consistent API

### 2. **Constraint Filtering + Scoring**
```python
# Filter by constraints
passing = [r for r in results if r['SF'] >= min_sf and r['cost'] <= max_cost]

# Score by objective
passing.sort(key=lambda r: r[objective_key])

# Return top-N
return passing[:5]
```

**Benefit:** Decoupled concerns (physics ≠ optimization ≠ compliance)

### 3. **Layered Validation**
```
UI Validation (Streamlit) →
Physics Validation (engine sanity checks) →
Compliance Validation (standard rules) →
Report Validation (audit trail)
```

**Benefit:** Catch errors early at each layer

---

## Testing Strategy

**Phase 0:** Material loading, geometry calculations
**Phase 1:** Physics correctness (shaft, beam, cable)
**Phase 2:** Optimization (constraint solving, scoring)
**Phase 3:** Compliance (standard validation)

**Running Tests:**
```bash
python tests/test_phase0.py  # Materials, geometry
python tests/test_phase1.py  # Physics validation
python tests/test_phase2.py  # Optimization
python tests/test_phase3.py  # Compliance
```

---

## Extensibility

### Add a New Simulation Type

1. **Add physics** in `physics/engine.py`:
   ```python
   def your_simulation(inputs) -> dict:
       # Validate, compute, return standardized result
   ```

2. **Wrap in domain** in `physics/domains.py`:
   ```python
   def sim_your_domain(inputs):
       result = your_simulation(inputs)
       return result  # standardized
   ```

3. **Add compliance** in `agent/compliance.py`:
   ```python
   def check_your_domain(result) -> ComplianceReport:
       report = ComplianceReport(...)
       # Add CheckResult objects
       return report
   ```

4. **Add optimizer** in `agent/optimizer.py`:
   ```python
   def optimize_your_domain(...) -> list:
       # Sweep design space, filter, score
   ```

5. **Wire to UI** in `ui/app.py`:
   ```python
   if sim_type == "Your Domain":
       result = sim_your_domain(inputs)
       compliance = check_your_domain(result)
   ```

6. **Test** in `tests/test_phaseX.py`:
   ```python
   def test_your_domain():
       result = sim_your_domain({...})
       assert result["safety_factor"] > 0
   ```

---

## Performance Considerations

| Operation | Time | Scaling |
|-----------|------|---------|
| Single simulation | 10 ms | O(1) |
| 100-design optimization | 500 ms | O(N) |
| Pareto filtering | 100 ms | O(N log N) |
| Compliance check | 50 ms | O(C) [C = # of rules] |
| PDF generation | 2 s | O(1) |

**Bottleneck:** PDF generation (ReportLab CPU-bound)

**Future:** Consider async PDF generation for batch reports

---

## Deployment

### Local (Development)
```bash
python -m venv venv
pip install -r requirements.txt
streamlit run ui/app.py
```

### Docker (Production)
```bash
docker build -t simagent .
docker run -p 8501:8501 simagent
```

### Cloud (AWS/Azure/GCP)
- Container-native deployment (ECS, AKS, Cloud Run)
- No GPU required
- Stateless (no session management needed)
- ~500 MB image size

---

## Future Roadmap

- **Phase 6:** ML surrogate models (XGBoost) for faster optimization
- **Phase 7:** Multi-parameter coupling (thermal-structural)
- **Phase 8:** Sensitivity analysis (SHAP) and design robustness
- **Phase 9:** Supply chain cost integration
- **Phase 10:** Assembly optimization

---

See [SKILLS.md](SKILLS.md) for feature roadmap.
