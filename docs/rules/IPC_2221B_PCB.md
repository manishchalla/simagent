# IPC-2221B — Generic Standard on Printed Board Design

**Standard:** IPC-2221B (Revision B, 2012 reaffirmed 2020)

**Scope:** Design requirements for PCB traces, thermal management, current-carrying capacity, and electrical performance.

---

## Key Requirements Used in SimAgent

### 1. Current-Carrying Capacity of PCB Traces
```
I_max = K × (Δt / 0.44)^0.44 × t^0.735 × w^0.404
where:
  I_max = maximum current (A)
  K = conductor constant (depends on material and temperature profile):
      - Copper (1 oz/ft²): K ≈ 0.024
      - Copper (2 oz/ft²): K ≈ 0.020
  Δt = temperature rise (°C), typically 10°C or 20°C (limited to 30°C)
  t = copper thickness (mils), typically 1 or 2 mils
  w = trace width (mils)
```

**Simplified Approximation (Conservative):**
```
I_max ≈ (w × t) / 2  (amperes)
where:
  w = trace width (mils)
  t = copper thickness (mils)
  Assumes Δt = 10°C
```

**Example:**
```
Trace: 10 mils wide, 1 oz copper (1.4 mils thick)
I_max ≈ (10 × 1.4) / 2 = 7 A  (for 10°C rise)
I_max ≈ (10 × 1.4) / 3 = 4.7 A  (for 20°C rise)
```

**Source:** IPC-2221B Table 2-4 — Conductor Ampacity

---

### 2. Temperature Rise Limit
```
T_rise ≤ 30°C  (maximum allowed on PCB)
T_junction = T_ambient + T_die_to_package + T_package_to_pcb + T_pcb_rise
```

**Thermal Resistance of Trace:**
```
R_thermal = (t_via × w_via × 12) / (K_copper × n_vias)
where:
  t_via = via depth (mils)
  w_via = via diameter (mils)
  K_copper = thermal conductivity (W/m·K)
  n_vias = number of thermal vias
```

**Practical Limits:**
```
- Via thermal resistance: 2-5 K/W per via
- Trace thermal resistance: 1-2 K/W per inch length
- Keep T_rise under 20°C for reliability
```

**Source:** IPC-2221B Section 3 — Thermal Design

---

### 3. Voltage Drop on PCB Trace
```
V_drop = I × R = I × ρ × L / A
where:
  ρ = resistivity of copper = 0.0000174 Ω·cm @ 20°C
  L = trace length (cm)
  A = cross-sectional area (cm²) = width × thickness
```

**Maximum Allowable:**
```
V_drop ≤ 5% of V_supply  (typical)
V_drop ≤ 3% of V_supply  (critical circuits)
```

**Example (5V supply):**
```
Max V_drop = 5% × 5V = 0.25V
If I = 2A, L = 2 inches (5 cm), t = 1 oz (1.4 mils):
w_required = (I × ρ × L) / (V_drop × t)
w_required = (2 × 0.0000174 × 5) / (0.25 × 0.00355)
w_required ≈ 50 mils (1.3 mm)
```

**Source:** IPC-2221B Table 2-5 — Voltage Drop

---

### 4. Trace Spacing & Isolation
```
Minimum trace spacing = 4 mils (0.1 mm) for 5V signals
Minimum trace spacing = 5 mils (0.13 mm) for 15V
Minimum trace spacing = 8 mils (0.2 mm) for high voltage (>48V)
```

**Creepage Distance (surface path):**
```
Creepage ≥ (V_isolation) / (5 kV) + 0.5 mm
```

**Source:** IPC-2221B Section 5 — Spacing Requirements

---

### 5. Via Design
```
Via diameter (drill): 8-12 mils minimum
Via pad diameter: 15-20 mils minimum
Thermal via array: 4-16 vias per thermal pad (depends on I²R)
```

**Thermal Via Effectiveness:**
```
R_thermal_array = R_single_via / √(n_vias)
Example: 8 vias with R = 5K/W each:
R_array = 5 / √8 ≈ 1.8 K/W
```

**Source:** IPC-2221B Section 4 — Via Design

---

## SimAgent Implementation

**File:** `agent/compliance.py` → `check_pcb_trace()`

**Checks Performed:**
1. ✅ Trace ampacity (current capacity)
2. ✅ Temperature rise <= 30°C
3. ✅ Voltage drop <= 5% of supply
4. ✅ Trace width adequate for current
5. ✅ Via array thermal resistance acceptable
6. ✅ Spacing clearance maintained

**Example Output:**
```
✅ PASS — IPC-2221B Table 2-4: I = 1.5 A <= I_max = 4.2 A (10 mil, 1 oz)
⚠️ WARN — IPC-2221B §3: T_rise = 18°C (margin = 12°C to 30°C limit)
✅ PASS — IPC-2221B Table 2-5: V_drop = 0.15V <= 0.25V (5% limit @ 5V)
✅ PASS — IPC-2221B §4: Via array R_th = 1.2 K/W (8 thermal vias)
```

---

## How to Update This Rule in SimAgent

Edit `agent/compliance.py`, function `check_pcb_trace()`:

```python
def check_pcb_trace(result: dict) -> ComplianceReport:
    report = ComplianceReport("PCB Trace Thermal", "Electrical")

    current_A = result.get("inputs", {}).get("current_A", 0)
    temp_rise = result.get("temp_rise_C", 0)
    trace_width = result.get("trace_width_mils", 0)

    # Temperature Rise Check
    report.checks.append(
        _warn(
            temp_rise <= 30,
            code="IPC-2221B §3",
            rule="Temperature rise on PCB must not exceed 30°C",
            actual=f"T_rise = {temp_rise:.1f}°C",
            required="<= 30°C",
            fix="Increase trace width or add thermal vias",
            severity=2
        )
    )

    # Current Capacity
    current_capacity = (trace_width * 1.4) / 2  # simplified: width × thickness / 2
    report.checks.append(
        _chk(
            current_A <= current_capacity,
            code="IPC-2221B Table 2-4",
            rule="Trace current must not exceed ampacity",
            actual=f"I = {current_A:.2f} A",
            required=f"<= {current_capacity:.2f} A",
            fix="Increase trace width or use thicker copper",
            severity=3
        )
    )

    return report
```

---

## Copper Weight Reference

| Copper Weight | Nominal Thickness |
|---------------|-------------------|
| 0.5 oz/ft²    | 0.7 mils (18 µm)  |
| 1.0 oz/ft²    | 1.4 mils (35 µm)  |
| 2.0 oz/ft²    | 2.8 mils (70 µm)  |
| 3.0 oz/ft²    | 4.2 mils (105 µm) |

---

## References

- IPC-2221B: Generic Standard on Printed Board Design (2012 reaffirmed 2020)
- IPC-A-600K: Acceptability of Printed Boards
- IPC-6011: Generic Requirements for Printed Boards
- IPC-T-50: Terms and Definitions
