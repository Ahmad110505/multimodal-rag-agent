# HP Official Hardware Maintenance & Troubleshooting Technical Manual

## 1. HP Pavilion, EliteBook, ProBook, ZBook & OMEN LED Blink Codes
### 1.1 Caps Lock / Num Lock LED Blink Diagnostic Sequences
- **2 Long Blinks, 2 Short Blinks (2.2)**: BIOS corrupted or image hash check failed.
- **3 Long Blinks, 2 Short Blinks (3.2)**: Memory / RAM initialization module failure. Re-seat or replace SODIMM module.
- **3 Long Blinks, 3 Short Blinks (3.3)**: Graphics / dGPU hardware failure or display interface timeout.
- **3 Long Blinks, 4 Short Blinks (3.4)**: System board thermal sensor trigger or power supply VRM rail failure.
- **3 Long Blinks, 5 Short Blinks (3.5)**: CPU processor power rail failure or CPU socket damage.
- **5 Long Blinks, 2 Short Blinks (5.2)**: Embedded Controller (EC) firmware time-out or BIOS chip flash corruption.

### 1.2 HP Sure Start BIOS Recovery Procedure
1. Turn off laptop, disconnect external USB peripherals.
2. Hold `Windows Key + B` simultaneously.
3. While holding these keys, press and hold the Power Button for 2-3 seconds, then release Power Button while continuing to hold `Win + B`.
4. The system screen remains black for 40 seconds while HP Sure Start reflashes BIOS from secure hardware backup module.

---

## 2. HPE ProLiant Server & Z Workstation Hardware Maintenance
### 2.1 iLO 5 / iLO 6 Diagnostic Error Codes
- `iLO-ERR-001`: iLO ASIC Self-Test Failed - NAND flash corrupt or read-only mode active.
- `POWER-ERR-004`: Power Subsystem Failure - System board +12V AUX rail shorted or power backplane breakdown.
- `TEMP-ERR-008`: Thermal Sensor 14 (PCIe Zone) temperature exceeded 85°C limit. Automatic fan boost triggered.

### 2.2 Smart Array P408i / P816i Storage Diagnostics
- `1770-Slot X Drive Array - Disk Drive Initialization Failed`: Drive failed to respond during spin-up.
- `1792-Slot X Drive Array Controller Cache Battery Failure`: Smart Storage Battery missing or voltage below 3.0V.
