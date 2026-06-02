# ASCE 7-22 — Minimum Design Loads for Buildings and Other Structures

**Standard:** American Society of Civil Engineers (ASCE) 7-22

**Scope:** Wind loading, snow loading, seismic design, and other environmental loads on buildings.

---

## Key Requirements Used in SimAgent

### 1. Wind Pressure Calculation
```
p = q × (G_f × C_p - G_i × C_pi)
where:
  q = dynamic wind pressure (Pa)
  G_f = gust factor (typically 0.85)
  C_p = external pressure coefficient
  G_i = internal gust factor (typically 1.0)
  C_pi = internal pressure coefficient
```

**Dynamic Pressure:**
```
q = 0.5 × ρ × V_design²
where:
  ρ = 1.225 kg/m³ (air density @ sea level)
  V_design = design wind speed (m/s)
```

**Exposure Categories (ASCE 7-22 §26.7):**
```
B: Urban/suburban areas (roughness increases with distance)
C: Open terrain, farmland (minimal obstructions)
D: Flat, smooth, coastal areas (minimal resistance)
```

**Pressure Coefficient Examples:**
```
C_p = +0.8  (windward wall)
C_p = -0.5  (leeward wall)
C_p = -0.7  (roof suction)
```

**Source:** ASCE 7-22 Chapter 27 & 28 — Wind Loads

---

### 2. Drift Limit (Story Drift)
```
Δ_max ≤ h / 400  (general buildings)
Δ_max ≤ h / 300  (buildings with brittle cladding)
Δ_max ≤ h / 600  (buildings with sensitive equipment)
```

**Where:**
```
h = floor-to-floor height (m)
Δ_max = maximum lateral displacement difference between floors
```

**Check:**
```
Drift Ratio = Δ_max / h ≤ 1/400
```

**Source:** ASCE 7-22 Section 12.12 — Drift Limits

---

### 3. Base Shear from Wind (Simplified)
```
V = 0.5 × ρ × V² × C_f × A
where:
  ρ = air density (1.225 kg/m³)
  V = wind speed (m/s)
  C_f = force coefficient (typically 1.0-1.3 for buildings)
  A = projected area (m²)
```

**Full Method (ASCE 7-22):**
```
F = G_f × q_z × C_p × A
where:
  q_z = velocity pressure at height z (Pa)
  G_f = gust factor (0.85 for mean wind)
```

**Source:** ASCE 7-22 Chapter 27 — Directional Procedure

---

### 4. Overturning Moment
```
M_overturning = Σ(F_i × z_i)  (sum of force × height)
```

**Stability Check:**
```
M_resisting >= 1.5 × M_overturning  (factor of safety)
where:
  M_resisting = weight × (width / 2) for rectangular buildings
```

**Source:** ASCE 7-22 Section 27.4 — Design Wind Pressures

---

### 5. Temperature Effects (Thermal Movement)
```
ΔL = α × ΔT × L
where:
  α = thermal expansion coefficient (1/°C)
  ΔT = temperature change (°C)
  L = member length (m)
```

**Typical:** Δ ≤ span / 240 for accommodating movements

**Source:** ASCE 7-22 Appendix 11C — Thermal Design

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_wind_building()`

**Checks Performed:**
1. ✅ Wind pressure within design limits
2. ✅ Story drift <= h/400
3. ✅ Base shear capacity adequate
4. ✅ Overturning stability (M_resist >= 1.5 × M_overturn)
5. ✅ Connection design for wind
6. ✅ Exposure category applied correctly

**Example Output:**
```
✅ PASS — ASCE 7-22 §27.3: Wind pressure = 1.2 kPa (design wind 45 m/s)
⚠️ WARN — ASCE 7-22 §12.12: Drift ratio = h/420 (near limit h/400)
✅ PASS — ASCE 7-22 §27.4: Overturning M = 250 kNm <= 1.5 × 200 kNm
✅ PASS — ASCE 7-22 Exp C: Exposure category applied (open terrain)
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_wind_building()`:

```python
def check_wind_building(result: dict) -> ComplianceReport:
    report = ComplianceReport("Wind on Building", "Civil")

    wind_pressure = result.get("wind_pressure_kPa", 0)
    height = result.get("inputs", {}).get("height_m", 0)
    drift = result.get("drift_mm", 0)

    # Drift Check
    max_drift_allowed = height * 1000 / 400  # h/400 in mm
    report.checks.append(
        _warn(
            drift <= max_drift_allowed,
            code="ASCE 7-22 §12.12",
            rule="Story drift must not exceed h/400",
            actual=f"Drift = h/{height * 1000 / drift:.0f}",
            required="<= h/400",
            fix="Increase lateral bracing or stiffness",
            severity=2
        )
    )

    return report
```

---

## Wind Speed Reference (ASCE 7-22)

| Design Category | Basic Wind Speed (mph / m/s) | Return Period |
|-----------------|------------------------------|----------------|
| Residential     | 110-115 / 49-51 | 3-second gust |
| Commercial      | 115-120 / 51-54 | 3-second gust |
| Critical        | 130-145 / 58-65 | 3-second gust |
| Hurricane-prone | 130-160 / 58-71 | 3-second gust |

---

## References

- ASCE 7-22: Minimum Design Loads and Associated Criteria for Buildings and Other Structures
- ASCE 7 Wind Tunnel Modeling Standard (ASCE/SEI 49-12)
- AISC Steel Construction Manual (Section 2 — Load Combinations)
