# ASME B106.1M — Design of Transmission Shafting

**Standard:** American Society of Mechanical Engineers (ASME) B106.1M-1985 (Revision of ANSI B29.1M-1982)

**Scope:** Design of solid and hollow circular shafts used in mechanical power transmission systems.

---

## Key Requirements Used in SimAgent

### 1. Safety Factor (SF) for Fatigue
```
SF >= 2.0  (general rotating shafts)
SF >= 2.5  (shafts with stress concentrations or keyways)
```

**Formula:**
```
SF = (Fatigue Strength at N cycles) / (Maximum Stress)
```

**Source:** Section 3.2 — Design Based on Fatigue

---

### 2. Shear Stress Check (Static)
```
τ_max ≤ 0.6 × Yield Strength (for torsion only)
OR
τ_max ≤ 0.4 × Tensile Strength (combined loading)
```

**Formula:**
```
τ = (T × r) / J
where:
  T = torque (N·m)
  r = radius (m)
  J = polar moment of inertia (m⁴)
```

**Source:** Section 2 — Stress Analysis

---

### 3. Angle of Twist Limit
```
Φ ≤ 0.5 degrees per meter  (general machinery)
Φ ≤ 0.2 degrees per meter  (precision equipment / turbomachinery)
```

**Formula:**
```
Φ = (T × L) / (G × J)
where:
  T = torque (N·m)
  L = length (m)
  G = shear modulus (Pa)
  J = polar moment of inertia (m⁴)
```

**Source:** Section 4 — Deflection Limits

---

### 4. Endurance Limit (Fatigue Strength)
```
S_e = 0.5 × Tensile Strength  (conservative estimate for rotating shafts)
OR
S_e = Modifed Endurance Limit (with Marin factors)
```

**Marin Equation:**
```
S_e' = k_a × k_b × k_c × k_d × k_e × S_e
where:
  k_a = surface finish factor
  k_b = size factor
  k_c = load factor (for torsion, = 0.577)
  k_d = temperature factor
  k_e = reliability factor
```

**Source:** Section 5 — Fatigue Considerations

---

### 5. Critical Speed (Whirling)
```
ω_critical > 1.5 × Operating Speed (safety margin)
```

**Formula:**
```
ω = √(g × y_static / L²) / (π × 2)
where:
  g = gravitational acceleration
  y_static = static deflection
  L = span between supports
```

**Source:** Section 6 — Vibration and Critical Speed

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_shaft()`

**Checks Performed:**
1. ✅ SF >= 2.0 (general shafts)
2. ✅ SF >= 2.5 (keyway presence flagged)
3. ✅ Shear stress vs. yield
4. ✅ Angle of twist <= 0.5 deg/m
5. ✅ Fatigue life prediction (Goodman diagram)
6. ✅ Static stress concentrations

**Example Output:**
```
✅ PASS — ASME B106.1M §3.2: SF = 2.8 >= 2.0
⚠️ WARN — ASME B106.1M §4: Twist = 0.45 deg/m (near limit of 0.5)
✅ PASS — ASME B106.1M §2: τ_max = 180 MPa << 0.6 × 400 MPa
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_shaft()`:

```python
def check_shaft(result: dict) -> ComplianceReport:
    report = ComplianceReport("Shaft Under Torque", "Mechanical")

    sf = result.get("safety_factor", 0)

    # Safety Factor Check
    report.checks.append(
        _chk(
            sf >= 2.0,
            code="ASME B106.1M §3.2",
            rule="Safety Factor for rotating shaft must be >= 2.0",
            actual=f"SF = {sf:.2f}",
            required="SF >= 2.0",
            fix="Increase shaft diameter or use stronger material",
            severity=3
        )
    )

    return report
```

---

## References

- ASME B106.1M-1985: Design of Transmission Shafting
- Shigley & Mischke: *Mechanical Engineering Design* (latest edition)
- AGMA 901-D04: Geometry Factors for Spur and Helical Involute Gears
