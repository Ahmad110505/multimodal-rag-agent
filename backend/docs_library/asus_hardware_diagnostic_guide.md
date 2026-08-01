# ASUS Hardware & Laptop Technical Field Diagnostic Guide

## 1. ASUS Motherboard Q-LED Diagnostics & POST Troubleshooting
### 1.1 Q-LED Status Indicator Decoding (ROG, TUF, Prime Series)
- **RED Q-LED (CPU)**: CPU initialization failure or physical processor socket fault.
  - *Resolution*: Check 8-pin CPU 12V EPS power connectors. Verify CPU cooler mounting pressure is not over-tightened causing pin contact distortion in LGA 1700 / AM5 socket.
- **YELLOW / ORANGE Q-LED (DRAM)**: Memory training failure or incompatible RAM module.
  - *Resolution*: Perform Memory-OK / Flexkey long press. Populate slots A2 and B2 for dual-channel operation. Clear CMOS.
- **WHITE Q-LED (VGA)**: Graphics card or Display output detection failure.
  - *Resolution*: Ensure PCIe latch is fully engaged. Verify DisplayPort / HDMI cable is connected to discrete GPU, not motherboard integrated port.
- **YELLOW-GREEN Q-LED (BOOT)**: Boot device not found or M.2 NVMe partition corruption.

### 1.2 ASUS USB BIOS FlashBack™ Recovery
- **Procedure**:
  1. Download latest BIOS file from ASUS Support and rename using `BIOSRenamer.exe` (e.g., `ROGZ790.CAP`).
  2. Format USB flash drive to FAT32 and copy renamed CAP file to root directory.
  3. Insert USB drive into dedicated BIOS FlashBack™ USB port on rear I/O shield.
  4. With PSU switched ON (Standby state, System OFF), hold `BIOS FlashBack™` button for 3 seconds until LED flashes 3 times.
  5. Wait 3-5 minutes until LED turns OFF, indicating successful firmware flash.

---

## 2. ASUS ROG & TUF Gaming Laptop Hardware Maintenance
## 2.1 Battery & Power Delivery Diagnostics
- **Power Button Indicator Blink Patterns**:
  - **Blinking White (1 Hz)**: System in Sleep / Standby state.
  - **Fast Blinking Amber (2 Hz)**: Battery capacity below 10% or AC adapter wattage insufficient (e.g., 65W USB-PD charger used during dGPU high-load gaming instead of 240W DC barrel charger).
  - **Solid Red / Amber**: Battery actively charging.
- **EC (Embedded Controller) Hard Reset**:
  - Disconnect AC adapter, press and hold Power Button for 40 seconds continuously to discharge residual static charge from Embedded Controller.
