# SimAgent Skills & Capabilities

**2026 · Free · No APIs · No Cloud Required**

SimAgent provides an AI-driven intelligent agent workspace for engineering design. Below are the core skills.

---

## 🧠 Core Agent Skills

### 1. **Physics Simulation**
The agent can instantly simulate real engineering systems with validated physics models:

#### Mechanical Domain
- **Shaft Under Torque** — Stress, deflection, fatigue, angle of twist
  - Inputs: Torque (Nm), material, diameter (mm), length (m)
  - Outputs: Shear stress, safety factor, fatigue life, cost

- **Pressure Vessel** — Hoop stress, burst prediction, thin-wall analysis
  - Inputs: Internal pressure (MPa), diameter (mm), thickness (mm), material
  - Outputs: Hoop stress, burst pressure, safety factor, cost

- **Heat Sink Thermal** — Junction temperature, fin efficiency, thermal resistance
  - Inputs: Power dissipation (W), fin geometry, material, ambient temp
  - Outputs: Junction temp, thermal resistance, efficiency, cost

#### Civil Domain
- **Beam/Column Analysis** — Bending, deflection, buckling (AISC 360-22 compliant)
  - Inputs: Span (m), load (N), material, cross-section
  - Outputs: Max stress, deflection, safety factor, buckling load

- **Wind on Building** — Drift, exposure categories, pressure profiles (ASCE 7-22)
  - Inputs: Building height (m), width (m), wind speed (m/s), exposure type
  - Outputs: Wind pressure, drift ratio, safety factor

- **Foundation Bearing** — Settlement, bearing capacity, stress distribution (IBC 2021)
  - Inputs: Column load (kN), soil bearing capacity (kPa), foundation area (m²)
  - Outputs: Bearing stress, settlement, safety factor

#### Electrical Domain
- **Cable Ampacity** — Ampacity derating, voltage drop, thermal performance (NEC 2023)
  - Inputs: Current (A), wire gauge, length (m), ambient temp, installation method
  - Outputs: Ampacity, voltage drop %, temperature rise, cost

- **PCB Trace Thermal** — Current density, temperature rise (IPC-2221B)
  - Inputs: Current (A), trace width (mm), copper weight (oz), ambient temp
  - Outputs: Current density, temp rise, ampacity, cost

- **Transformer Core** — Efficiency, regulation, core losses (IEC 60076)
  - Inputs: Capacity (kVA), voltage (V), load (%), material
  - Outputs: Efficiency, regulation %, losses (W), cost

---

### 2. **Intelligent Optimization**
The agent can find optimal designs by:

- **Goal Parsing** — Understands plain-English design goals:
  ```
  "cheapest shaft for 300 Nm, SF > 2.0, cost < $200"
  "strongest beam under 5 kN for under $500"
  "cable with < 3% voltage drop and < 50°C rise"
  ```

- **Constraint Solving** — Sweeps design space and filters by constraints:
  - Safety factors (SF >= target)
  - Cost limits
  - Dimensional limits
  - Performance targets

- **Multi-Objective Scoring**:
  - Minimize cost
  - Minimize weight
  - Minimize size
  - Maximize safety
  - Custom weighted objectives

- **Top-N Ranking** — Returns top 5 designs sorted by objective

---

### 3. **Pareto Frontier Generation**
The agent visualizes cost-vs-safety tradeoffs:

- **Generates 100+ candidate designs** across material and geometry space
- **Filters to Pareto-optimal designs** — designs where you can't improve one metric without harming another
- **Interactive plots** showing:
  - Cost vs. Safety Factor
  - Weight vs. Cost
  - Size vs. Performance
  - Material comparison

**Use case:** "Show me all sensible shaft designs and let me pick the one that matches my risk tolerance."

---

### 4. **Compliance Checking**
The agent automatically validates designs against real engineering standards:

| Standard | Coverage | Example Rules |
|----------|----------|----------------|
| **ASME B106.1M** | Shaft torque | SF ≥ 2.0, twist ≤ 0.5°/m |
| **ASME BPVC VIII** | Pressure vessels | Hoop stress formula, burst SF ≥ 3.0 |
| **IEC 60749-15** | Thermal management | Tj ≤ max rated, fin efficiency check |
| **AISC 360-22** | Steel structures | Bending, shear, deflection L/360 |
| **ASCE 7-22** | Wind loading | Drift h/400, exposure categories |
| **IBC 2021** | Foundations | Bearing SF ≥ 2.5, settlement ≤ 25mm |
| **NEC 2023** | Electrical systems | Ampacity, voltage drop ≤ 3% |
| **IPC-2221B** | PCB design | Current density, temp rise limits |
| **IEC 60076** | Transformers | Efficiency ≥ 95%, regulation ≤ 5% |

**Output:** ✅ PASS, ⚠️ WARN, ❌ FAIL with fixes suggested.

---

### 5. **Design Reasoning & Explanation**
The agent provides human-readable explanations:

- **Why this design?** — LLM explains the optimization path
- **Tradeoff analysis** — "Why is option B heavier but cheaper?"
- **Risk assessment** — "This design has tight margins on thermal performance"
- **Recommendations** — "Consider option C if budget allows 5% more"

---

### 6. **Professional Report Generation**
The agent exports PDF reports with:

- ✅ Design specifications and parameters
- ✅ Physics results with formulas
- ✅ Compliance checklist (pass/fail/warn)
- ✅ Cost breakdown
- ✅ Pareto frontier chart
- ✅ Top 5 alternatives
- ✅ Engineer sign-off fields for client submissions

**Use case:** "Generate a compliance report for the auditor showing this design meets all codes."

---

### 7. **Material Database Management**
The agent knows material properties:

- **Steel, Aluminum, Carbon Fiber, Titanium, Copper**
- **Properties:** Young's modulus (GPa), yield strength (MPa), density (kg/m³), cost ($/kg), thermal conductivity, electrical resistivity
- **Source:** Textbook values + ISO 6892 standards
- **Extensible:** Add custom materials to `data/materials.csv`

---

## 🎯 Use Cases by Role

### Junior Engineer
**Mode: Explore**
- Move sliders → see live physics feedback
- Understand why designs fail compliance
- Learn what "safety factor" and "stress concentration" mean

### Practicing Engineer
**Mode: Optimize**
- Type goal → get optimal design in seconds
- Compare 5 alternatives instantly
- Export compliance report for review

### Senior Engineer
**Mode: Pareto + Compare**
- Visualize full design space
- Defend decisions with data
- Use as design check against spreadsheet errors

### Engineering Manager
**Mode: Report**
- Export PDF for client/audit submission
- Track design iterations
- Approve candidates based on compliance + cost

---

## 📊 Performance

- **Single simulation:** < 10ms (numpy-vectorized)
- **Optimization (100 designs):** < 500ms
- **Pareto frontier:** < 1s
- **Full report generation:** < 2s
- **Deployment:** Docker container, no GPU needed, < 500MB

---

## 🔒 Privacy & Safety

- ✅ **No cloud calls** — runs 100% locally
- ✅ **No API keys required** — optional free Groq LLM (offline mode available)
- ✅ **No data collection** — no telemetry
- ✅ **Open source** — MIT licensed, audit the code
- ✅ **Standard values only** — no proprietary models

---

## 🚀 Advanced Skills (Phases 6+)

*Coming soon:*
- Multi-parameter sweep with XGBoost surrogate models
- Fatigue analysis with Goodman diagrams
- Thermal-structural coupling
- Custom material handling
- Assembly optimization
- Supply chain cost integration

---

## 💡 What Makes SimAgent Different?

| Feature | SimAgent | Spreadsheet | FEA Software |
|---------|----------|-------------|--------------|
| Speed | ⚡ Instant | ⏱️ Slow | ⏱️ 5+ min |
| Cost | 🆓 Free | Depends | $$$-$$$$ |
| Learning | 📚 Yes | Limited | Steep |
| AI Optimization | ✅ Yes | ❌ No | ❌ No |
| Compliance | ✅ Automatic | ❌ Manual | ❌ Manual |
| Portability | 🐳 Docker | Files | Licensed |
| Extensibility | 🔓 Open | Limited | Plugin-based |

---

## 📖 Learn More

- [README.md](README.md) — Quick start and usage
- [CONTRIBUTING.md](CONTRIBUTING.md) — Add simulations & standards
- [tests/](tests/) — See working examples
