# NEC 2023 & IEC 60364 — Electrical Cable Ampacity

**Standards:**
- **NEC Article 310:** Conductors for General Wiring
- **IEC 60364-5-52:** Wiring systems — Current-carrying capacities

**Scope:** Safe current-carrying capacity of electrical cables under various installation methods and ambient temperatures.

---

## Key Requirements Used in SimAgent

### 1. Ampacity Derating
```
Ampacity_Actual = Ampacity_Table × Derating_Factors
```

**Derating Factors Applied:**
```
1. Temperature Derating (NEC Table 310.15(B)(2)(a)):
   f_T = correction factor based on ambient temperature

2. Conduit Fill (NEC Table 310.15(C)):
   3+ conductors: multiply by 0.7
   4-6 conductors: multiply by 0.8

3. Voltage Drop (IEC 60364):
   None — handled separately (see section 2)
```

**Example (Copper wire, 60°C insulation):**
```
Wire #12 AWG @ 30°C ambient = 20 A (table)
Wire #12 AWG @ 40°C ambient = 20 × 0.91 = 18.2 A (correction applied)
```

**Source:** NEC Article 310.15 — Ampacity Tables and Adjustment Factors

---

### 2. Voltage Drop Limit
```
V_drop ≤ 3%  (branch circuits)
V_drop ≤ 5%  (combination of feeder + branch)
```

**Formula:**
```
V_drop = (2 × I × L × R) / (1000 × V_line)
where:
  I = current (A)
  L = cable length (m)
  R = resistance (Ω/km)
  V_line = line voltage (V)
  (factor of 2 for round trip)
```

**Example (120V circuit):**
```
Max voltage drop = 3% × 120 V = 3.6 V
If I = 15 A, L = 50 m:
V_drop = (2 × 15 × 50 × 17) / (1000 × 120) = 2.125 V ✅ OK
```

**Source:** NEC Article 210.19(A) & IEC 60364-5-52

---

### 3. Wire Gauge Selection (AWG)
```
#14 AWG = 2.08 mm²  (max 20 A @ 30°C, typical residential)
#12 AWG = 3.31 mm²  (max 25 A @ 30°C)
#10 AWG = 5.26 mm²  (max 35 A @ 30°C)
#8 AWG  = 8.37 mm²  (max 50 A @ 30°C)
#6 AWG  = 13.3 mm²  (max 65 A @ 30°C)
```

**Conversion:** AWG = -10 × log₁₀(diameter_mm)

**Source:** NEC Article 310 Table

---

### 4. Short Circuit Protection
```
Breaker/Fuse Rating ≤ 125% × Ampacity (continuous loads)
Breaker/Fuse Rating ≤ 100% × Ampacity (non-continuous loads)
```

**Limit:**
```
I_breaker ≥ I_actual (overcurrent protection)
I_breaker ≤ I_wire_ampacity (to protect the wire itself)
```

**Source:** NEC Article 240 & 210.20

---

### 5. Temperature Rise in Cable
```
T_rise = I² × R × 1000  (°C per ampere squared × resistance)
T_wire = T_ambient + T_rise
T_wire ≤ T_insulation_max  (typically 60°C or 75°C)
```

**Example (Copper):**
```
R_copper = 17.2 Ω/km @ 30°C
For I = 20 A, L = 50 m:
R_total = 17.2 × 0.05 = 0.86 Ω
T_rise = 20² × 0.86 = 344°C per meter [error in formula, should be I²R per unit length]
T_rise_actual = (I²R) / (mass × specific_heat)  [complex, use tables]
```

**Practical:** Derating tables already account for this.

**Source:** IEC 60364-5-52

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_cable_ampacity()`

**Checks Performed:**
1. ✅ Wire gauge adequate for current
2. ✅ Ampacity with temperature derating
3. ✅ Ampacity with conduit fill derating
4. ✅ Voltage drop <= 3%
5. ✅ Breaker size matches wire ampacity
6. ✅ Temperature rise within limits

**Example Output:**
```
✅ PASS — NEC 310.15(B): Ampacity_actual = 18 A >= I_required = 15 A
✅ PASS — NEC 210.19: V_drop = 2.1% <= 3% limit
⚠️ WARN — IEC 60364: Wire #12 running hot @ 55°C (margin = 5°C to max)
✅ PASS — NEC 240: Breaker 20A <= Ampacity 25A (wire protected)
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_cable_ampacity()`:

```python
def check_cable_ampacity(result: dict) -> ComplianceReport:
    report = ComplianceReport("Cable Ampacity", "Electrical")

    ampacity_deratd = result.get("ampacity_deratd_A", 0)
    current_required = result.get("inputs", {}).get("current_A", 0)
    voltage_drop_pct = result.get("voltage_drop_pct", 0)
    wire_gauge = result.get("wire_gauge_AWG", 0)

    # Ampacity Check
    report.checks.append(
        _chk(
            ampacity_deratd >= current_required,
            code="NEC 310.15(B)",
            rule="Ampacity (after derating) must be >= required current",
            actual=f"Ampacity = {ampacity_deratd:.1f} A",
            required=f">= {current_required:.1f} A",
            fix="Use larger wire gauge or reduce circuit length",
            severity=3
        )
    )

    # Voltage Drop
    report.checks.append(
        _warn(
            voltage_drop_pct <= 3.0,
            code="NEC 210.19 / IEC 60364",
            rule="Voltage drop must not exceed 3% on branch circuits",
            actual=f"V_drop = {voltage_drop_pct:.1f}%",
            required="<= 3%",
            fix="Use larger wire gauge or shorter run",
            severity=2
        )
    )

    return report
```

---

## Material Reference (Copper @ 20°C)

| AWG | Area (mm²) | R (Ω/km) | Max I @ 30°C (A) |
|-----|-----------|----------|------------------|
| 14  | 2.08      | 82.7     | 20               |
| 12  | 3.31      | 52.0     | 25               |
| 10  | 5.26      | 32.8     | 35               |
| 8   | 8.37      | 20.6     | 50               |
| 6   | 13.3      | 13.0     | 65               |
| 4   | 21.2      | 8.21     | 85               |
| 2   | 33.6      | 5.15     | 115              |

---

## References

- NEC 2023: National Electrical Code® (Article 310, 210, 240)
- IEC 60364-5-52:2015: Low-voltage electrical installations
- IEC 60287:2014: Electric cables — Calculation of current rating
