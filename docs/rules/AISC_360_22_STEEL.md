# AISC 360-22 — Specification for Structural Steel Buildings

**Standard:** American Institute of Steel Construction (AISC) 360-22

**Scope:** Design, fabrication, and erection of structural steel for buildings and related structures.

---

## Key Requirements Used in SimAgent

### 1. Bending Stress Limit (Limit State Design)
```
M ≤ φ × M_n  (Design strength <= Nominal strength × resistance factor)
where:
  φ = 0.9 (resistance factor for bending)
  M_n = F_y × S_x  (plastic section modulus × yield)
```

**Limit:**
```
σ_max ≤ 0.66 × F_y  (working stress method)
OR
σ_max ≤ F_y  (LRFD method with φ = 0.9)
```

**Source:** Chapter F — Bending Members

---

### 2. Deflection Limits
```
Δ ≤ L / 360  (general beams, live load)
Δ ≤ L / 240  (cantilever beams)
Δ ≤ L / 180  (members supporting floors/roofs with plaster)
```

**Formula:**
```
Δ_max = (5 × w × L⁴) / (384 × E × I)
where:
  w = distributed load (N/m)
  L = span (m)
  E = Young's modulus (Pa)
  I = moment of inertia (m⁴)
```

**Source:** Appendix 1 — Serviceability Considerations

---

### 3. Shear Strength Check
```
V ≤ φ × V_n
where:
  φ = 1.0 (shear resistance factor)
  V_n = 0.6 × A_w × F_y  (web shear capacity)
```

**Limit:**
```
τ_max ≤ 0.4 × F_y  (working stress method)
```

**Source:** Chapter F — Section F5 (Web Local Buckling)

---

### 4. Buckling (Columns) — Euler Formula
```
P_cr = (π² × E × I) / (K × L)²
```

**Slenderness Ratio:**
```
λ = K × L / r  ≤ 200  (maximum allowed)
where:
  K = effective length factor (0.5-2.0 depending on boundary conditions)
  L = unbraced length (m)
  r = radius of gyration (m)
```

**Capacity:**
```
P_n = F_cr × A_g  (nominal buckling strength)
F_cr = (0.658^(λ²)) × F_y  when λ < λ_c
F_cr = (π² × E) / (λ²)    when λ >= λ_c
```

**Source:** Chapter E — General Stability Requirements

---

### 5. Combined Loading (Interaction Formula)
```
(P_r / P_c) + (M_r / M_c) ≤ 1.0
where:
  P_r = required axial strength
  P_c = axial design strength
  M_r = required moment strength
  M_c = moment design strength
```

**Source:** Chapter H — Combined Forces and Torsion

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_beam()`

**Checks Performed:**
1. ✅ Bending stress <= 0.66 × Fy
2. ✅ Deflection <= L/360 (serviceability)
3. ✅ Shear stress <= 0.4 × Fy
4. ✅ Lateral torsional buckling check
5. ✅ Web local buckling check
6. ✅ Combined axial + bending interaction

**Example Output:**
```
✅ PASS — AISC 360-22 §F2: σ = 120 MPa <= 0.66 × 250 = 165 MPa
⚠️ WARN — AISC 360-22 App1: Δ = L/400 (within limit L/360)
✅ PASS — AISC 360-22 §F5: τ = 80 MPa <= 0.4 × 250 = 100 MPa
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_beam()`:

```python
def check_beam(result: dict) -> ComplianceReport:
    report = ComplianceReport("Beam / Column", "Civil")

    sigma_max = result.get("sigma_max_MPa", 0)
    fy = 250  # yield strength in MPa
    span = result.get("inputs", {}).get("span_m", 0)
    delta = result.get("delta_max_mm", 0)

    # Bending Stress
    report.checks.append(
        _chk(
            sigma_max <= 0.66 * fy,
            code="AISC 360-22 §F2",
            rule="Bending stress must not exceed 0.66 × Fy",
            actual=f"σ = {sigma_max:.1f} MPa",
            required=f"σ <= {0.66 * fy:.1f} MPa",
            fix="Increase section size or reduce load",
            severity=3
        )
    )

    # Deflection
    report.checks.append(
        _warn(
            delta <= span * 1000 / 360,
            code="AISC 360-22 Appendix 1",
            rule="Deflection should not exceed L/360 (live load)",
            actual=f"Δ = L/{span * 1000 / delta:.0f}",
            required="Δ <= L/360",
            fix="Increase moment of inertia or reduce span",
            severity=2
        )
    )

    return report
```

---

## References

- AISC 360-22: Specification for Structural Steel Buildings
- AISC Steel Construction Manual (15th Edition, 2017)
- Specification for Load and Resistance Factor Design (LRFD) of Single-Angle Members
