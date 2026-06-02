# README for Engineering Standards Rules

This directory contains detailed documentation of the engineering standards used in SimAgent compliance checking.

---

## Standards Covered (9 Total)

### Mechanical Engineering

| Standard | Scope | Use Case |
|----------|-------|----------|
| [ASME B106.1M](ASME_B106_1M_SHAFTS.md) | Shaft design for torque | Rotating machinery, power transmission |
| [ASME BPVC VIII](ASME_BPVC_VIII_PRESSURE.md) | Pressure vessel design | Tanks, reactors, pressure equipment |
| [IEC 60749-15](docs/rules/) | Thermal management | Heat sinks, electronics cooling |

### Structural Engineering

| Standard | Scope | Use Case |
|----------|-------|----------|
| [AISC 360-22](AISC_360_22_STEEL.md) | Steel building structures | Beams, columns, connections |
| [ASCE 7-22](ASCE_7_22_WIND.md) | Environmental loads | Wind, snow, seismic |
| [IBC 2021](IBC_2021_FOUNDATION.md) | Building foundations | Footing design, settlement |

### Electrical Engineering

| Standard | Scope | Use Case |
|----------|-------|----------|
| [NEC 2023 / IEC 60364](NEC_2023_IEC_60364_CABLE.md) | Electrical conductors | Cable sizing, ampacity, voltage drop |
| [IPC-2221B](IPC_2221B_PCB.md) | PCB trace design | Circuit boards, thermal management |
| [IEC 60076](IEC_60076_TRANSFORMER.md) | Power transformers | Efficiency, regulation, losses |

---

## How SimAgent Uses These Standards

### At Runtime

1. **User inputs design parameters** (diameter, material, load, etc.)
2. **Physics simulations** calculate stresses, temperatures, currents
3. **Compliance checker** validates against standards
4. **Results displayed** with pass/fail/warn indicators

**Example:**
```
User: "500mm diameter steel shaft, 300 Nm torque"
↓
Physics: stress = 80 MPa, SF = 2.5
↓
Compliance: Check ASME B106.1M
  - SF >= 2.0? ✅ PASS (2.5 >= 2.0)
  - Twist angle <= 0.5°/m? ✅ PASS (0.3°/m)
↓
UI: "✅ Compliant with ASME B106.1M"
```

### In Code

All checks live in `agent/compliance.py`:

```python
def check_shaft(result: dict) -> ComplianceReport:
    report = ComplianceReport("Shaft Under Torque", "Mechanical")

    sf = result.get("safety_factor", 0)

    # ASME B106.1M §3.2 — Safety factor check
    report.checks.append(
        _chk(
            sf >= 2.0,
            code="ASME B106.1M §3.2",
            rule="Safety factor for rotating shaft must be >= 2.0",
            actual=f"SF = {sf:.2f}",
            required="SF >= 2.0",
            fix="Increase shaft diameter or use stronger material",
            severity=3  # Critical
        )
    )

    return report
```

---

## Structure of Each Standard Document

Each file follows this format:

1. **Header** — Standard name, scope, and applicability
2. **Key Requirements** — 5-7 important design rules with formulas
3. **SimAgent Implementation** — How the check is coded and what the output looks like
4. **How to Update** — Python code snippet for adding/modifying checks
5. **Reference Tables** — Material properties, derating factors, allowable stresses
6. **References** — Links to official standards and textbooks

**Example from [ASME_B106_1M_SHAFTS.md](ASME_B106_1M_SHAFTS.md):**
```markdown
## Key Requirements

### 1. Safety Factor (SF)
SF >= 2.0 (general rotating shafts)
SF >= 2.5 (shafts with stress concentrations)

Formula:
SF = (Fatigue Strength at N cycles) / (Maximum Stress)

Source: ASME B106.1M §3.2
```

---

## Adding a New Standard

To extend SimAgent with a new engineering standard:

### 1. Create Documentation File

Create `docs/rules/<STANDARD_NAME>.md` following the template above.

Example:
```markdown
# ISO 13849-1 — Functional Safety of Safety-Related Parts

**Standard:** International Organization for Standardization (ISO) 13849-1

**Scope:** Design and validation of safety-related control systems for machinery.

## Key Requirements

[... follow the pattern ...]
```

### 2. Add Compliance Check

Edit `agent/compliance.py`:

```python
def check_your_domain(result: dict) -> ComplianceReport:
    report = ComplianceReport("Your Domain Name", "Mechanical")

    # Perform checks
    param = result.get("parameter_name", 0)
    report.checks.append(
        _chk(
            param >= threshold,
            code="ISO 13849-1 §4.2",
            rule="Your rule in plain English",
            actual=f"Measured value = {param:.1f}",
            required=f">= {threshold:.1f}",
            fix="How to fix if it fails",
            severity=3
        )
    )

    return report
```

### 3. Hook into UI

Edit `ui/app.py`:

```python
if simulation_type == "Your Domain":
    result = sim_your_domain(inputs)
    compliance = check_your_domain(result)
    st.write(compliance_report_ui(compliance))
```

### 4. Write Tests

Edit `tests/test_phase3.py`:

```python
def test_your_domain_compliance():
    result = {
        "parameter_name": 100,
        "inputs": {...}
    }
    report = check_your_domain(result)
    assert report.passed[0].status == "PASS"
    print("✅ Test passed: Your Domain compliance check")
```

---

## Common Questions

### Q: Which standard should I use for my application?

**A:** See the "Use Case" column in the table above. For example:
- Rotating shaft under torque → **ASME B106.1M**
- Steel beam in building → **AISC 360-22**
- Cable sizing → **NEC Article 310**

### Q: Can I use different standards?

**A:** Yes! SimAgent validates against the standards documented here, but you can:
- Use different safety factors
- Add regional standards (e.g., Eurocode 9 instead of AISC)
- Modify allowable stresses for your application

Edit `agent/compliance.py` to apply your standards.

### Q: Are these standards legally required?

**A:** It depends on your jurisdiction and application:
- **Public structures** (buildings, bridges) → YES, by law
- **Pressure equipment** → YES, often by law (PED/ASME)
- **Internal/prototype designs** → NO, but recommended for safety
- **Commercial products** → Depends on liability and certification requirements

Always consult local regulations and professional standards for your field.

### Q: What if the standards conflict?

**A:** Choose the most stringent requirement:

```python
# Example: multiple standards apply
sf_aisc = 2.0
sf_api = 2.5
sf_company = 3.0

required_sf = max(sf_aisc, sf_api, sf_company)  # 3.0

if actual_sf >= required_sf:
    status = "PASS"
```

### Q: Can I customize allowable stresses?

**A:** Yes. In `agent/compliance.py`:

```python
# Default (from standard)
S_allowed = 120  # MPa

# Override for your application
S_allowed = 100  # More conservative
# OR
S_allowed = 140  # Custom material

if actual_stress <= S_allowed:
    status = "PASS"
```

---

## Standards Reference URLs

### ASME
- [ASME B106.1M](https://www.asme.org/) — Shaft Design
- [ASME BPVC](https://www.asme.org/) — Pressure Vessel Code

### AISC / ASCE
- [AISC 360-22](https://www.aisc.org/) — Steel Structures
- [ASCE 7-22](https://www.asce.org/) — Minimum Design Loads

### NEC / IEC
- [NEC 2023](https://www.nfpa.org/) — National Electrical Code
- [IEC 60364](https://www.iec.ch/) — Low-Voltage Installations
- [IEC 60076](https://www.iec.ch/) — Transformers

### IPC / IBC
- [IPC-2221B](https://www.ipc.org/) — PCB Design
- [IBC 2021](https://www.iccsafe.org/) — Building Code

---

## Best Practices

✅ **DO:**
- Reference the official standard document when updating checks
- Include the section number (e.g., "ASME B106.1M §3.2")
- Provide both the formula AND the rationale
- Test compliance checks with known safe/unsafe designs
- Document your assumptions and derating factors

❌ **DON'T:**
- Copy compliance rules from internet blogs without verification
- Mix different editions of the same standard
- Assume a design is safe just because it passes one check
- Ignore regional or customer-specific requirements
- Hard-code safety factors without documentation

---

## Reporting Issues

Found a mistake in a standard's implementation?

1. **Open an issue** on GitHub with:
   - Which standard (e.g., "ASME B106.1M")
   - What's wrong (e.g., "Safety factor should be 3.0, not 2.0")
   - Where it's wrong (file and line number)
   - Reference to official standard document

2. **Provide a test case** demonstrating the issue

3. **Suggest a fix** (if you have one)

---

**Last Updated:** June 1, 2026

**Version:** 1.0

**Maintainer:** SimAgent Contributors
