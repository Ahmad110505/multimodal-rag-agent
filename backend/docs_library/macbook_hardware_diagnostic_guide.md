# Apple MacBook Pro & MacBook Air Comprehensive Hardware Diagnostic Manual

## 1. Complete Apple Diagnostics Error Code Matrix (Apple Silicon M1/M2/M3 & Intel)
### 1.1 Diagnostics Boot Instructions
- **Apple Silicon (M1, M1 Pro/Max, M2, M3 Series)**:
  1. Shut down Mac completely.
  2. Press and hold the Power Button / Touch ID until "Loading startup options" appears on screen.
  3. Press and hold `Command (⌘) + D` on your keyboard until the Diagnostics screen initializes.
- **Intel-Based MacBooks (2015 - 2020)**:
  1. Power on Mac and immediately hold `D` key (or `Option + D` for online network diagnostic server).

### 1.2 Comprehensive Reference Error Codes
- **System & Motherboard Power**:
  - `ADP000`: No hardware issues detected across all thermal and electrical sensors.
  - `PPP001 / PPP002 / PPP003`: Power adapter issue detected. AC adapter wattage insufficient, or MagSafe 3 / USB-C PD cable strain relief damaged.
  - `PFM006`: System Management Controller (SMC) or Power Management IC (PMIC / ISL9240) reporting rail voltage out of tolerance.
  - `PPN001`: NVMe Storage Controller / NAND Flash channel interface error.
- **Battery & Charging Subsystem**:
  - `PPT001 / PPT002 / PPT003`: Battery hardware failure detected. Internal cell impedance out of threshold.
  - `PPT004`: Battery condition degraded below 80% original capacity or cycle count exceeded 1000 cycles. Replacement recommended.
  - `PPT006 / PPT007`: Battery temperature sensor open circuit or short circuit.
- **Memory & Compute Subsystem**:
  - `PPM001 - PPM015`: Unified LPDDR4X / LPDDR5 Memory Subsystem failure. Memory chip package failure or RAM rail short circuit.
- **Display, Graphics & Camera**:
  - `VDC001 / VDC003`: FaceTime HD / Studio Display camera interface fault.
  - `VFM001 - VFM006`: Liquid Contact Indicator (LCI) sensor fault or cooling fan tachometer speed mismatch.
  - `NDC001 / NDC006`: Lid Angle Sensor (Hall Effect sensor) hardware signal loss. Screen does not enter sleep state upon lid closure.
- **Wireless & Input Peripherals**:
  - `CNW001 - CNW006`: Wi-Fi / Bluetooth combo module hardware malfunction.
  - `NDR001 - NDR004`: Force Touch Trackpad / Taptic Engine haptic actuator connector error.
  - `NDK001 - NDK004`: Magic Keyboard internal matrix or Touch ID biometric security chip communication error.
  - `NRG001 - NRG004`: Thunderbolt 4 / USB4 controller retimer IC (Intel JHL8040U / Apple custom retimer) fault.

---

## 2. Power Rail Voltages & Logic Board Test Points
### 2.1 Essential Logic Board Power Rail Reference (M1 / M2 / M3 Architecture)
- **`PPBUS_G3H` (Main System Voltage Rail)**:
  - Nominal Voltage: **12.6V DC** (Apple Silicon) or **13.05V DC** (USB-PD active).
  - *Symptom if 0V or 5V*: Shorted ceramic capacitor on CPU VRM phase or ISL9240 / Intersil charger IC failure.
- **`PP3V3_G3H_RTC` (Real-Time Clock & Always-On Rail)**:
  - Nominal Voltage: **3.3V DC**.
  - *Symptom if missing*: PMIC `CHGR_EN` disabled, Mac completely unpowered with zero LED activity.
- **`PP1V8_S2W` (Apple Silicon Auxiliary Core Voltage Rail)**:
  - Nominal Voltage: **1.8V DC**.
- **`PPVDD_CPU_SRAM` (SRAM Array Rail)**:
  - Nominal Voltage: **0.85V - 1.05V DC**.

### 2.2 USB-C 20V Negotiation & CD3215 / CD3217 Power Delivery Controller Triage
- **USB-PD Meter Behavior**:
  - **Stuck at 5.0V / 0.00A - 0.03A**: USB-C Port Controller (CD3215 / CD3217 / ACE IC) has failed to communicate over CC lines or `PP3V3_UPC` LDO output rail is shorted to ground.
  - **Cycling 5.0V to 0.0V continuously**: Thermal shutoff or short circuit on `PPBUS_G3H` triggering PMIC over-current protection (OCP).
  - **Normal 20V / 1.5A - 4.5A**: USB-PD 20V contract successfully negotiated; system in active boot / charging state.

---

## 3. Display Backlight & Anode Fuse Troubleshooting
### 3.1 Backlight Anode Fuse Diagnosis (F7000 / F7700 Series)
- **Symptom**: Mac boots up (chime / fan active), Apple logo visible when shining a flashlight through back of display, but screen screen backlight remains completely pitch black.
- **Root Cause**: Blown 32V / 2A Backlight Fuse (`F7000` / `F7700`) due to unseating screen flex cable with battery still connected.
- **Field Test Procedure**:
  1. Disconnect battery flex cable from logic board.
  2. Measure continuity across fuse `F7000` with multimeter in diode / resistance mode.
  3. If resistance is `OL` (Open Loop), fuse is blown. Check for short to ground on backlight output capacitor line before replacing fuse.

### 3.2 Liquid Damage Triage & Corrosion Mitigation
1. Immediately disconnect battery flex cable to remove voltage from logic board rails.
2. Clean affected regions with 99.9% Anhydrous Isopropyl Alcohol (IPA) and soft anti-static brush to remove green/white copper oxidation.
3. Inspect Liquid Contact Indicators (LCIs) under Touchpad and Logic Board: Red/Pink color indicates liquid intrusion; White indicates dry state.
