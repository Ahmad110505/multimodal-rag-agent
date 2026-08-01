# Apple MacBook Pro & MacBook Air Hardware Diagnostic Guide

## 1. Apple Diagnostics & Hardware Error Codes (Apple Silicon M1/M2/M3 & Intel)
### 1.1 Running Apple Diagnostics Test
- **Apple Silicon (M1/M2/M3)**: Press and hold Power Button / Touch ID during boot until "Loading startup options" appears, then press `Cmd + D`.
- **Intel MacBooks**: Hold `D` key during boot or `Option + D` for network diagnostics.
- **Reference Error Codes**:
  - `ADP000`: No hardware issues found.
  - `PPP001 / PPP003`: Power adapter issue detected. Low wattage or damaged USB-C / MagSafe 3 cable.
  - `PPT004`: Battery requires service or internal battery condition degraded below 80% health.
  - `NDC001 / NDC006`: Camera / Lid Angle Sensor hardware fault.
  - `PFM006`: System Management Controller (SMC) or Power Management IC (PMIC) anomaly detected.
  - `VFM001 - VFM006`: Liquid Contact Indicator (LCI) triggered or fan tachometer error.

### 1.2 MagSafe 3 & USB-C Power LED Diagnostics
- **MagSafe 3 LED States**:
  - **Solid Green**: Battery fully charged (100%) and running on AC pass-through.
  - **Solid Amber**: Battery actively charging.
  - **Blinking Amber**: Power supply fault, thermal protection active, or liquid detected in MagSafe port.
  - **Off**: No AC power input or MagSafe cable pin retracted / shorted.

---

## 2. Power & Logic Board Diagnostics (SMC & DFU Mode)
### 2.1 System Management Controller (SMC) & DFU Recovery
- **Apple Silicon DFU (Device Firmware Update) Mode Recovery**:
  1. Connect target MacBook to host Mac using USB-C / Thunderbolt cable in left rear USB-C port.
  2. Launch Apple Configurator on host Mac.
  3. Press Power Button + Right Shift + Left Option + Left Control for 10 seconds.
  4. Release keys but hold Power Button until DFU icon appears in Apple Configurator.
  5. Select `Revive Device` to update bridgeOS / Secure Enclave without wiping user data.
