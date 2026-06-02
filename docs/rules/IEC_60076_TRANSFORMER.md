# IEC 60076 — Power Transformers

**Standard:** International Electrotechnical Commission (IEC) 60076 — Part 1: General

**Scope:** Performance, design, and safety of immersed power transformers and reactors.

---

## Key Requirements Used in SimAgent

### 1. Efficiency at Rated Load
```
η = (P_out / P_in) × 100%
   = (P_in - Losses) / P_in × 100%

Minimum Required:
η >= 95%  (typical for distribution transformers)
η >= 98%  (high-efficiency transformers)
```

**Core Loss (Iron Loss):**
```
P_core = k_c × f × B_max^1.6  (Steinmetz formula)
where:
  k_c = core loss coefficient (material dependent)
  f = frequency (Hz), typically 50 or 60
  B_max = maximum flux density (T)
```

**Copper Loss (Joule Loss):**
```
P_copper = I² × R_dc × (1 + temperature rise correction)
where:
  I = rated current (A)
  R_dc = DC resistance of windings (Ω)
```

**Source:** IEC 60076-1 Section 5 — Performance

---

### 2. Regulation (Voltage Control)
```
V_reg = (|V_no_load - V_full_load|) / V_full_load × 100%

Maximum Allowed:
V_reg <= 5%  (general purpose)
V_reg <= 3%  (precision applications)
V_reg <= 2%  (critical loads)
```

**Calculation:**
```
V_reg = I_rated × (R × cos(φ) + X × sin(φ)) / (V_secondary)
where:
  R = resistance (% of base impedance)
  X = reactance (% of base impedance)
  cos(φ) = power factor of load
```

**Source:** IEC 60076-1 Section 5.4 — Voltage Regulation

---

### 3. Impedance (Short-Circuit Impedance)
```
Z_base = V² / S_base  (base impedance, Ω)
Z_percent = (Z / Z_base) × 100%

Typical Range:
5% <= Z_percent <= 8%  (distribution transformers)
```

**Relationship to Fault Current:**
```
I_fault = I_base / Z_percent × 100
```

**High impedance:**
- ✅ Lower fault currents (safer)
- ❌ Higher voltage drop under load

**Low impedance:**
- ✅ Better voltage regulation
- ❌ Higher fault currents (need larger breakers)

**Source:** IEC 60076-1 Section 5.5 — Impedance

---

### 4. Temperature Rise Limits
```
ΔT = T_winding - T_ambient

Maximum Allowed:
ΔT <= 40°C  (oil-cooled transformers, typical)
ΔT <= 65°C  (higher capacity)
```

**With Hotspot Factor:**
```
T_hotspot = T_ambient + ΔT_average + ΔT_hotspot_margin
Example: 20°C + 40°C + 5°C = 65°C
```

**Winding insulation lifetime:**
```
Life doubles for every 6°C reduction in temperature
(exponential thermal degradation)
```

**Source:** IEC 60076-1 Section 6 — Cooling and Temperature

---

### 5. Dielectric Strength (Insulation)
```
Creepage Distance >= (V_working / 5 kV) + minimum spacing

Typical:
- 600V insulation: 3.2 mm
- 5 kV insulation: 6.4 mm
- 15 kV insulation: 12.7 mm
```

**Test Voltage:**
```
V_test = √2 × V_rated × 2 kV  (typical)
Example: For 10 kV transformer:
V_test = √2 × 10,000 × 2,000 = 28.3 kV (1-minute AC test)
```

**Source:** IEC 60076-3 — Testing

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_transformer()`

**Checks Performed:**
1. ✅ Efficiency >= 95% at rated load
2. ✅ Voltage regulation <= 5%
3. ✅ Impedance in typical range (5-8%)
4. ✅ Temperature rise <= 40°C
5. ✅ Core loss within acceptable range
6. ✅ Copper loss calculation

**Example Output:**
```
✅ PASS — IEC 60076-1 §5: Efficiency = 96.2% >= 95% minimum
⚠️ WARN — IEC 60076-1 §5.4: V_reg = 4.8% (near 5% limit)
✅ PASS — IEC 60076-1 §5.5: Z = 6.5% (in range 5-8%)
✅ PASS — IEC 60076-1 §6: T_rise = 38°C <= 40°C limit
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_transformer()`:

```python
def check_transformer(result: dict) -> ComplianceReport:
    report = ComplianceReport("Transformer Core", "Electrical")

    efficiency = result.get("efficiency_pct", 0)
    v_regulation = result.get("voltage_regulation_pct", 0)
    z_percent = result.get("impedance_pct", 0)
    temp_rise = result.get("temp_rise_C", 0)

    # Efficiency Check
    report.checks.append(
        _chk(
            efficiency >= 95,
            code="IEC 60076-1 §5",
            rule="Transformer efficiency must be >= 95%",
            actual=f"η = {efficiency:.2f}%",
            required=">= 95%",
            fix="Reduce core loss by using better steel, or increase kVA rating",
            severity=2
        )
    )

    # Voltage Regulation Check
    report.checks.append(
        _warn(
            v_regulation <= 5.0,
            code="IEC 60076-1 §5.4",
            rule="Voltage regulation should not exceed 5%",
            actual=f"V_reg = {v_regulation:.2f}%",
            required="<= 5%",
            fix="Reduce impedance by using larger conductors or lower turns",
            severity=2
        )
    )

    return report
```

---

## Transformer Loss Calculations

| Parameter | Formula | Typical Value |
|-----------|---------|----------------|
| Core Loss | 1.7 × (f/50) × (B/1.7)^1.6 × V²/Vbase | 0.2-0.5% |
| Copper Loss (at rated) | I² × R | 0.5-1.5% |
| No-Load Loss | Core Loss | 0.2-0.5% |
| Full-Load Loss | Core + Copper | 0.7-2.0% |

---

## References

- IEC 60076-1:2011 — Power transformers — Part 1: General
- IEC 60076-2:2011 — Part 2: Temperature rise for liquid-immersed transformers
- IEC 60076-3:2013 — Part 3: Insulation levels and dielectric tests
- IEEE C57.12.00 — General Requirements for Liquid-Immersed Distribution, Power, and Regulating Transformers
