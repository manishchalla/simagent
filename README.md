# ⚙️ SimAgent
### AI-Powered Engineering Design Optimisation Platform
**2026 · Free · No APIs · No Cloud Required · Python 3.11+**

---

## What Is SimAgent?

SimAgent is a multi-domain engineering simulation and AI optimisation workspace.
It replaces hours of manual spreadsheet work with an intelligent agent that:

- **Simulates** structural, thermal, and electrical systems with real physics
- **Optimises** — type a goal in plain English, agent finds the best design automatically
- **Maps tradeoffs** — Pareto frontier shows every cost-vs-safety tradeoff at once
- **Checks compliance** — automatically flags violations against 9 engineering standards
- **Exports** — generates professional PDF reports for client submissions

---

## Who Uses It

| Role | How They Use It |
|---|---|
| Junior Engineer | Explore mode — instant physics feedback while learning |
| Practicing Engineer | Optimize mode — finds best design in seconds instead of hours |
| Senior Engineer | Pareto + Compare — defends design decisions with data |
| Engineering Manager | PDF export — compliance reports for clients and audits |

---

## Domains and Simulations

### Mechanical
| Simulation | Standard Checked |
|---|---|
| Shaft Under Torque | ASME B106.1M — SF, twist angle, fatigue |
| Pressure Vessel | ASME BPVC Sec VIII — hoop stress, thin-wall, burst |
| Heat Sink Thermal | IEC 60749-15 / JEDEC — junction temp, fin efficiency |

### Civil
| Simulation | Standard Checked |
|---|---|
| Beam / Column | AISC 360-22 — bending, deflection L/360, buckling |
| Wind on Building | ASCE 7-22 — drift h/400, exposure category |
| Foundation Bearing | IBC 2021 — bearing SF >= 2.5, settlement <= 25mm |

### Electrical
| Simulation | Standard Checked |
|---|---|
| Cable Ampacity | NEC 2023 + IEC 60364 — voltage drop 3%, ampacity |
| PCB Trace Thermal | IPC-2221B — temp rise 30C, IPC current chart |
| Transformer Core | IEC 60076 — efficiency >= 95%, regulation <= 5% |

---

## Quick Start

### Run Locally

```bash
cd simagent
python -m venv venv

# Windows:
venv\Scripts\activate
# Mac / Linux:
source venv/bin/activate

pip install -r requirements.txt

# Run tests first
python tests/test_phase0.py
python tests/test_phase3.py

# Launch
streamlit run ui/app.py
```

Open: **http://localhost:8501**

### Run with Docker

```bash
docker build -t simagent .
docker run -p 8501:8501 simagent
```

Open: **http://localhost:8501**

---

## How To Use Each Mode

### Explore Mode
Move sliders and see live physics, 3D charts, compliance checks, and reasoning instantly.

### Optimize Mode
Type a plain-English goal:
```
cheapest shaft for 300 Nm torque, SF > 2.0, cost under $200
lightest beam for 10000N load, 6m span, SF > 1.5
minimum cost cable for 100A, 50m run, SF > 1.3
```
Agent searches thousands of combinations and returns the top 5 with full reasoning.

### Pareto Mode
Maps the full cost-vs-safety tradeoff frontier. Every design on the frontier is optimal —
choosing between them is a business decision, not a physics one.

### Compare Tab
Configure up to 4 designs side by side. Trophy icons highlight the winner per metric.

### PDF Export
Click Download PDF Report after any simulation for a professional report with:
- All design inputs
- Key results with KPI cards
- Full code compliance table with standard references
- Fix recommendations for every violation
- Disclaimer for professional use

---

## Project Structure

```
simagent/
├── agent/
│   ├── compliance.py       -- Code compliance engine (9 standards)
│   ├── optimizer.py        -- Design space search agent
│   ├── pareto.py           -- Pareto frontier calculator
│   └── report.py           -- PDF report generator
├── physics/
│   ├── domains.py          -- All 9 simulation engines
│   ├── engine.py           -- Core structural + wind physics
│   └── visualizer.py       -- 3D Plotly HTML generator
├── ui/
│   └── app.py              -- Streamlit app
├── data/
│   └── materials.csv       -- Material database
├── tests/                  -- 40 tests across 4 test files
├── Dockerfile
├── .dockerignore
├── requirements.txt
└── README.md
```

---

## Tech Stack — All Free

| Component | Tool | Version |
|---|---|---|
| Python | CPython | 3.11+ |
| UI | Streamlit | 1.55.0 |
| Visualization | Plotly | 6.6.0 |
| PDF | ReportLab | 4.x |
| Numerics | NumPy / Pandas | 2.x |
| Container | Docker | any |

No paid APIs. No cloud services. No LLM tokens required.

---

## Disclaimer

SimAgent results are for preliminary design guidance only.
Always verify with a licensed Professional Engineer before construction or manufacturing.
Standards interpretations are based on publicly available textbook values.
