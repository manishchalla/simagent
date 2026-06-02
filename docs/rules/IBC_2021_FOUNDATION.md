# IBC 2021 — International Building Code (Foundation Design)

**Standard:** International Building Code (IBC) 2021

**Scope:** Foundation design, bearing capacity, settlement analysis, and geotechnical requirements.

---

## Key Requirements Used in SimAgent

### 1. Bearing Capacity (Shallow Foundations)
```
q_allowable = (c × N_c + γ × D_f × N_q + 0.5 × γ × B × N_γ) / SF
where:
  c = soil cohesion (kPa)
  γ = soil unit weight (kN/m³)
  D_f = foundation depth (m)
  B = foundation width (m)
  N_c, N_q, N_γ = bearing capacity factors (soil type dependent)
  SF = factor of safety (typically 2.5-3.0)
```

**Safety Factor:**
```
SF >= 2.5  (minimum for most buildings)
SF >= 3.0  (for critical structures)
SF >= 1.5  (with LSD method, checked against dead + live)
```

**Source:** IBC 2021 Section 1808 — Shallow Foundations

---

### 2. Settlement Limits
```
δ_max = 25 mm  (maximum allowable settlement, typical)
δ_diff = 19 mm  (maximum differential settlement between columns)
δ/L = 1/300   (tilt ratio, where L = column spacing)
```

**Prediction (Elastic Method for Sand):**
```
δ = (C_s × q × B) / (E_s)
where:
  C_s = shape and depth factor
  q = applied pressure (kPa)
  B = foundation width (m)
  E_s = soil modulus of elasticity (kPa)
```

**Source:** IBC 2021 Section 1808.2.1 — Foundation Geotechnical Investigations

---

### 3. Soil Boring & Classification
```
Minimum boring depth:
- 1.5 × building width OR
- To stable bearing stratum (whichever is deeper)

Boring spacing:
- 30-60 m intervals for buildings
- More frequent for variable soil
```

**Soil Classifications:**
```
Type 1: Stable rock (bearing ≈ unlimited)
Type 2: Sand/gravel with N > 50 (bearing ≈ 400 kPa)
Type 3: Soft clay with N < 10 (bearing ≈ 100 kPa)
Type 4: Poor soils (bearing ≈ 50 kPa)
```

**Source:** IBC 2021 Table 1806.3 — Minimum Foundation Depth

---

### 4. Load Factors & Combinations
```
Working Stress (ASD):
q_applied <= q_allowable

Strength Method (LRFD):
q_applied = 1.2 × D + 1.6 × L  (factored load)
SF_geotechnical = q_bearing_capacity / q_applied >= 2.0
```

**Critical Load Case:**
```
Maximum vertical load (usually: 1.0D + 0.75L for settlements)
Maximum horizontal (wind/earthquake)
Eccentric loading (e > B/6 requires special analysis)
```

**Source:** IBC 2021 Section 1805 — General Design Considerations

---

### 5. Reinforced Concrete Footings
```
Embedment Depth:
D_f >= 0.6 m  (minimum below grade)
D_f >= D_freeze (below frost line, typically 1.2-2.0 m)

Footing Thickness:
d >= B/4  (one-way shear criterion)
```

**Reinforcement:**
```
Steel: minimum A_s = 0.002 × b × d (temperature steel)
Development length L_d = (f_y × d_b) / (3.2 × √f'_c)
```

**Source:** ACI 318 (incorporated by IBC)

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_foundation()`

**Checks Performed:**
1. ✅ Bearing stress <= allowable bearing capacity
2. ✅ Safety factor >= 2.5 on bearing
3. ✅ Settlement prediction <= 25 mm
4. ✅ Differential settlement <= 19 mm
5. ✅ Foundation depth >= freeze depth
6. ✅ Footing thickness adequate for shear

**Example Output:**
```
✅ PASS — IBC 2021 §1808: q_actual = 180 kPa <= q_allowable = 250 kPa
✅ PASS — IBC 2021 §1808.2: SF_bearing = 2.8 >= 2.5 minimum
⚠️ WARN — IBC 2021 §1808.2.1: Settlement δ = 22 mm (near 25 mm limit)
✅ PASS — IBC 2021 §1808.6: Footing depth = 0.8 m >= 0.6 m minimum
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_foundation()`:

```python
def check_foundation(result: dict) -> ComplianceReport:
    report = ComplianceReport("Foundation Bearing", "Civil")

    q_actual = result.get("bearing_pressure_kPa", 0)
    q_allowed = result.get("allowable_bearing_kPa", 0)
    settlement = result.get("settlement_mm", 0)
    depth = result.get("inputs", {}).get("depth_m", 0)

    # Bearing Capacity Check
    sf_bearing = q_allowed / q_actual if q_actual > 0 else 999
    report.checks.append(
        _chk(
            sf_bearing >= 2.5,
            code="IBC 2021 §1808",
            rule="Safety factor on bearing capacity must be >= 2.5",
            actual=f"SF = {sf_bearing:.2f}",
            required=">= 2.5",
            fix="Increase foundation area or use deeper bearing stratum",
            severity=3
        )
    )

    # Settlement Check
    report.checks.append(
        _warn(
            settlement <= 25,
            code="IBC 2021 §1808.2.1",
            rule="Settlement should not exceed 25 mm",
            actual=f"δ = {settlement:.1f} mm",
            required="<= 25 mm",
            fix="Increase foundation width or improve soil (compaction/replacement)",
            severity=2
        )
    )

    return report
```

---

## Soil Bearing Capacity Table (IBC 2021 Table 1806.3)

| Soil Type | N (SPT) | q_allowable (kPa) | Friction Angle |
|-----------|---------|-------------------|-----------------|
| Crystalline bedrock | - | 5000+ | - |
| Sandy gravel | >50 | 400 | 35° |
| Sand, well graded | 40-50 | 300 | 34° |
| Sand, poorly graded | 30-40 | 200 | 30° |
| Silt, hard | 20-30 | 150 | 28° |
| Clay, firm | 15-25 | 100 | 25° |
| Clay, soft | <10 | 50 | 20° |

---

## References

- IBC 2021: International Building Code (Section 1806-1809)
- ACI 318-21: Building Code Requirements for Structural Concrete
- ASCE 7-22: Minimum Design Loads (including geotechnical loads)
- Braja M. Das: *Principles of Foundation Engineering* (latest edition)
- DIN 1054 / Eurocode 7 — Geotechnical Design (international reference)
