# ASME BPVC Section VIII — Pressure Vessels

**Standard:** ASME Boiler and Pressure Vessel Code (BPVC) Section VIII — Rules for Construction of Pressure Vessels

**Scope:** Design, fabrication, inspection, testing, certification, and rules for safe operation of pressure vessels.

---

## Key Requirements Used in SimAgent

### 1. Hoop Stress (Thin-Wall Formula)
```
σ_hoop = (p × d) / (2 × t)
where:
  p = internal pressure (MPa)
  d = vessel diameter (mm)
  t = wall thickness (mm)
```

**Allowable Stress:**
```
σ_hoop ≤ S × J × E
where:
  S = allowable material stress (MPa) at design temperature
  J = joint efficiency (0.85-1.0 depending on weld type)
  E = weld efficiency factor (typically 1.0 for seamless)
```

**Typical Material Allowable (A-106 Steel @ 200°C):**
```
S ≤ 120 MPa  (for pressure vessel duty)
```

**Source:** ASME BPVC VIII Division 1, Part UG — General Requirements

---

### 2. Longitudinal Stress
```
σ_long = (p × d) / (4 × t)
```

**Combined Stress Check:**
```
σ_equivalent = √(σ_hoop² + σ_long² - σ_hoop × σ_long) ≤ 1.5 × S
```

**Source:** ASME BPVC VIII-1 Section UG-23 — Stress Calculations

---

### 3. Burst Pressure (Safety Factor)
```
P_burst = (2 × t × S) / d
Safety Factor = P_burst / P_design ≥ 3.0  (typical minimum)
```

**Example:**
```
Pressure vessel: d = 500 mm, t = 10 mm, S = 100 MPa (steel)
P_burst = (2 × 10 × 100) / 500 = 4.0 MPa
If P_design = 1.0 MPa:
SF = 4.0 / 1.0 = 4.0 ≥ 3.0 ✅ OK
```

**Source:** ASME BPVC VIII-1 Section UG-27 — Minimum Thickness Calculations

---

### 4. Corrosion Allowance
```
t_design = t_min + c_allowance
where:
  t_min = minimum thickness without corrosion
  c_allowance = corrosion allowance (typically 0.5-3.2 mm)
```

**Common Values:**
```
- Water service: 1.6 mm (0.063 inch)
- Mild chemical: 0.8 mm (0.031 inch)
- Corrosive service: 3.2 mm (0.125 inch)
- Stainless steel: typically 0.5 mm (no corrosion)
```

**Source:** ASME BPVC VIII-1 Section UG-25 — Corrosion Allowance

---

### 5. Inspection & Testing
```
Hydrostatic Test Pressure = 1.5 × P_design
(vessel must withstand 50% overpressure without permanent deformation)

Proof Stress Limit during test ≤ 0.9 × Yield Strength
(material must not yield during overpressure test)
```

**Source:** ASME BPVC VIII-1 Section UG-99 — Hydrostatic Test

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_pressure_vessel()`

**Checks Performed:**
1. ✅ Hoop stress <= allowable
2. ✅ Longitudinal stress <= allowable
3. ✅ Combined stress check (von Mises)
4. ✅ Burst pressure SF >= 3.0
5. ✅ Corrosion allowance included
6. ✅ Minimum wall thickness per code

**Example Output:**
```
✅ PASS — ASME BPVC VIII-1 §UG-27: σ_hoop = 50 MPa <= 120 MPa (A-106)
✅ PASS — ASME BPVC VIII-1 §UG-23: σ_equivalent = 45 MPa <= 180 MPa (1.5×S)
✅ PASS — ASME BPVC VIII-1 §UG-27: SF = 3.2 >= 3.0 (burst pressure)
⚠️ WARN — ASME BPVC VIII-1 §UG-25: Corrosion allowance = 1.6mm (check service)
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_pressure_vessel()`:

```python
def check_pressure_vessel(result: dict) -> ComplianceReport:
    report = ComplianceReport("Pressure Vessel", "Mechanical")

    p_internal = result.get("pressure_MPa", 0)
    d = result.get("inputs", {}).get("diameter_mm", 0)
    t = result.get("thickness_mm", 0)
    material = result.get("material", "Steel")

    # Allowable stresses by material type
    S_allowed = {
        "Steel": 120,      # MPa @ 200°C
        "Aluminum": 80,
        "Stainless": 140,
    }.get(material, 100)

    # Hoop stress check
    sigma_hoop = (p_internal * d) / (2 * t)
    report.checks.append(
        _chk(
            sigma_hoop <= S_allowed,
            code="ASME BPVC VIII-1 §UG-27",
            rule="Hoop stress must not exceed allowable material stress",
            actual=f"σ_hoop = {sigma_hoop:.1f} MPa",
            required=f"<= {S_allowed:.1f} MPa",
            fix="Increase wall thickness or reduce operating pressure",
            severity=3
        )
    )

    return report
```

---

## Material Allowable Stresses (@ 200°C)

| Material | Allowable S (MPa) | Min. Yield (MPa) | Reference |
|----------|-------------------|------------------|-----------|
| A-106 Carbon Steel | 120 | 250 | ASME II-D |
| A-350 Alloy Steel | 140 | 290 | ASME II-D |
| 304 Stainless | 140 | 170 | ASME II-D |
| 316 Stainless | 140 | 170 | ASME II-D |
| Aluminum 6061-T6 | 80 | 240 | ASME II-D |

---

## References

- ASME BPVC Section VIII Division 1 (2023 Edition)
- ASME BPVC Section VIII Division 2 — Alternative Rules (FEA-based)
- ASME BPVC Section II — Materials (Part D: Properties)
- API 510: Pressure Vessel Inspection Code
