# Motherboard & Power Hardware Diagnostic Manual

## 1. Power-On Self-Test (POST) Failure & Beep Codes
### Diagnostic LED & Beep Indicators
- **1 Long Beep, 2 Short Beeps**: Memory/RAM Initialization Error.
  - *Resolution*: Power off PSU, remove RAM sticks, clean gold contacts with isopropyl alcohol (99%), re-seat modules into DIMM slots A2 and B2.
- **1 Long Beep, 3 Short Beeps**: Graphics Card (GPU) Failure or Display Connection Fault.
  - *Resolution*: Verify PCIe auxiliary 8-pin power connector, re-seat GPU in primary PCIe x16 slot. Check DisplayPort/HDMI cable connection.
- **Continuous Rapid Beeps**: Power Supply Unit (PSU) Voltage Instability or Overheating Protection Trigger.
  - *Resolution*: Test 12V rail output with digital multimeter. Ensure CPU heatsink fan is operating and thermal paste is evenly applied.

## 2. Power Rail Diagnostics & CMOS Reset
- **Clear CMOS Reset Procedure**:
  1. Turn off PSU toggle switch and disconnect AC power cable.
  2. Short the 2-pin `CLR_CMOS` jumper header using a screwdriver for 10 seconds.
  3. Alternatively, remove the CR2032 3V coin battery for 3 minutes to clear NVRAM/BIOS settings to factory default.
- **ATX 24-Pin Connector Pinout Voltage Standards**:
  - Pin 1, 2, 12, 13: +3.3V DC (Tolerance +/- 5%)
  - Pin 4, 6, 21, 22: +5.0V DC (Tolerance +/- 5%)
  - Pin 10, 11: +12.0V DC (Tolerance +/- 5%)
  - Pin 16 (`PS_ON#`): Ground to Pin 15 (Green wire to Black wire) to force manual PSU start.

## 3. Storage Controller & NVMe Drive Troubleshooting
- **SATA / PCIe NVMe Not Detected in BIOS**:
  - Check BIOS SATA Mode (AHCI vs RAID mode).
  - Verify M.2 NVMe slot bandwidth sharing: On B550/Z690 motherboards, M.2_2 slot may disable SATA ports 5 & 6 when operating in PCIe 4.0 x4 mode.
