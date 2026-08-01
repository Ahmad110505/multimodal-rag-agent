# Dell PowerEdge Enterprise Server Hardware Field Maintenance & Diagnostic Guide

## 1. System Board & CPU Subsystem Field Service
### 1.1 CPU Socket Inspection & Thermal Interface Material (TIM) Replacement
- **Socket Types**: LGA 4189 (Socket P+) for 3rd Gen Intel Xeon Scalable Processors, LGA 4677 for 4th/5th Gen Intel Xeon, SP5 for AMD EPYC 9004 Series.
- **Torque Specifications**:
  - Intel Socket P+ Captive Screws: Tighten in sequence (1 -> 2 -> 3 -> 4) to **12 in-lbs (1.35 N-m)** using a T30 Torx driver.
  - AMD SP5 Screws: Tighten in sequence (1 -> 2 -> 3 -> 4 -> 5 -> 6) to **12.5 in-lbs (1.41 N-m)** using a T20 Torx driver.
- **Diagnostic Symptoms for Invalid CPU Seating**:
  - System LCD displays `UEFI0058: Unable to initialize CPU`.
  - POST Halted at Code `0xAF` (Memory controller initialization failure).
  - iDRAC Log: `CPU 1 thermal trip or internal error (IERR) detected`.

### 1.2 System Memory (DIMM) Channel Architecture & Error Codes
- **Memory Population Rules**:
  - Populate slots with white release tabs first, followed by black release tabs.
  - Dual-rank RDIMMs must be installed prior to single-rank RDIMMs when mixing ranks.
- **iDRAC Memory Diagnostic Event Codes**:
  - `MEM0001`: Multi-bit ECC memory error logged at DIMM location `A3`. *Action*: Replace DIMM module immediately.
  - `MEM0701`: Correctable memory error rate exceeded on DIMM `B2`. *Action*: Re-seat DIMM and clean gold fingers; schedule replacement if error recurs within 24 hours.
  - `MEM0007`: Unsupported DIMM configuration detected. *Action*: Verify memory population matrix in BIOS setup.

---

## 2. iDRAC9 Integrated Dell Remote Access Controller Diagnostics
### 2.1 Front Panel LCD Error Messages & Status LED Patterns
- **Solid Amber LCD Backlight**: System fault detected. Press `Select` button to navigate to `View Errors` sub-menu.
- **Blinking Amber System Status Indicator**:
  - `PWR0006`: Power supply unit (PSU) redundancy lost. PSU 2 AC power cable disconnected or input line voltage below 90V AC.
  - `FAN0001`: Fan 4 tachometer output low or fan rotor stalled. *Action*: Replace hot-swap fan module assembly 4.
  - `AMP0002`: System current consumption exceeds threshold set by power capping policy.

### 2.2 System Event Log (SEL) Extraction & Lifecycle Controller Reset
- **Racadm CLI Diagnostic Commands**:
  - `racadm getsel`: Displays raw System Event Log timestamped events.
  - `racadm hwcounters`: Displays hardware voltage rail, temperature sensor, and fan tachometer statistics.
  - `racadm techsupreport collect`: Generates a complete SupportAssist TSR bundle for Dell Engineering analysis.
- **Hard Reset iDRAC**: Hold the `i` (Information) button on the front control panel for 15 seconds until front fan speed ramps up.

---

## 3. PERC (PowerEdge RAID Controller) & Storage Subsystem
### 3.1 PERC H740P / H755 / H965i Front-End Battery & Cache Diagnostics
- **PERC Cache Error States**:
  - `PDR1001`: Physical Disk `0:1:2` failed or foreign configuration detected.
  - `STOR0201`: PERC controller battery voltage low or cache battery charge cycle failed. *Cache mode temporarily forced to Write-Through*.
  - `PDR0001`: Drive slot `0:1:0` S.M.A.R.T. predicted failure threshold exceeded. Reallocated sector count > 100.
- **Foreign Configuration Import Procedure**:
  1. Boot server and enter PERC Configuration Utility by pressing `Ctrl+R` or via Lifecycle Controller (`F10`).
  2. Select `Foreign Config` -> `View`.
  3. Verify array member drive status shows `Online`.
  4. Select `Import Foreign Configuration`. DO NOT select `Clear Foreign Configuration` on degraded arrays.

### 3.2 Enterprise NVMe U.2 / EDSFF Hot-Plug Drive Troubleshooting
- **PCIe NVMe Drive Status LEDs**:
  - **Blinking Green (4 Hz)**: Drive rebuild or locate active.
  - **Solid Amber**: Drive failed or removed improperly without unmounting PCIe switch lanes.
  - **Blinking Amber (2 Hz)**: Drive slot failure predicted by NVMe Telemetry log.

---

## 4. Power Supply Units (PSU) & Thermal Architecture
### 4.1 Hot-Plug PSU Status LED Decoding
- **Solid Green**: PSU connected to valid AC/DC power source and operating normally in active power state.
- **Blinking Amber**: PSU firmware mismatch or input voltage out of specification (e.g., 110V AC supplied to high-line 240V requiring 2400W PSU).
- **Off**: No AC input power present or PSU handle clip damaged preventing full backplane connector insertion.

### 4.2 Thermal Zones & Smart Fan Speed Control
- **Fresh Air 2.0 Compliance**: Operates in ambient environments up to 45°C (113°F) continuously.
- **Fan Redundancy Modes**:
  - `N+1 Redundancy`: Single fan failure triggers remaining fans to ramp to 100% duty cycle (18,000 RPM) to maintain static pressure across CPU heatsink fins.
