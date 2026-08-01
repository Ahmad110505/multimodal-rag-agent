# HPE ProLiant Server Hardware Field Maintenance & Technical Reference

## 1. Integrated Lights-Out (iLO 5 & iLO 6) Hardware Diagnostics
### 1.1 Health Summary Indicators & Error Codes
- **iLO System Health Status Values**:
  - **OK (Green)**: All monitored thermal sensors, power supplies, memory modules, and processors operating within nominal parameters.
  - **Degraded (Yellow)**: Non-critical hardware fault present (e.g., Single-bit ECC memory rate exceeded, redundant PSU lost AC feed, fan rotor speed variance > 10%).
  - **Critical (Red)**: System power fault, processor thermal shutdown, uncorrectable multi-bit memory error, or system board voltage rail failure.
- **Common iLO Diagnostic Event Messages**:
  - `iLO-ERR-001`: iLO ASIC Self-Test Failed - NAND flash corrupt or read-only mode triggered.
  - `POWER-ERR-004`: Power Subsystem Failure - System board +12V AUX rail shorted or main power backplane VRM breakdown.
  - `TEMP-ERR-008`: Thermal Sensor 14 (PCIe Zone) temperature exceeded 85°C limit. Automatic fan boost triggered.

### 1.2 iLO CLI (Integrated Lights-Out Command Line Interface)
- **Essential Troubleshooting Commands**:
  - `show /system1`: Returns main server system hardware inventory, power state, and serial number.
  - `show /system1/sensor*`: Queries all 32 internal thermal sensors and voltage monitors.
  - `power reset`: Initiates cold hardware power cycle bypassing host operating system graceful shutdown.
  - `set /system1/oemhp_powerregmode=max`: Forces high performance power regulator mode, locking CPU multiplier to maximum frequency.

---

## 2. HPE Smart Array & SmartRAID Storage Controllers
### 2.1 Smart Array P408i-a / P816i-a / E208i-a SR Controller Diagnostics
- **Controller POST Beep & Message Codes**:
  - `1770-Slot X Drive Array - Disk Drive Initialization Failed`: Hard disk drive on channel port X failed to respond within 30 seconds of spinning up.
  - `1783-Slot X Drive Array Controller Failure`: Cache module hardware fault or PCIe host interface communication failure.
  - `1792-Slot X Drive Array - Drive Array Controller Cache Battery Failure`: Smart Storage Battery missing, unseated, or internal lithium cell degraded below 3.0V.
- **Smart Storage Battery Diagnostics**:
  - *Location*: Mounted on chassis air baffle or dedicated battery bracket behind front fan cage.
  - *LED Indicator*: Flashing Amber indicates battery charging phase or cell calibration cycle active.

---

## 3. Systems Insight Display (SID) Diagnostic Codes
### 3.1 Front Panel Diagnostic LEDs
- **Processor LEDs (CPU 1 / CPU 2)**:
  - **Solid Red**: CPU internal error (IERR) or socket thermal fault.
  - **Amber**: CPU missing or improperly seated in LGA socket.
- **DIMM Slot Status LEDs**:
  - **Amber**: Uncorrectable multi-bit memory error detected at specified slot (e.g., Slot 4D).
- **Power Supply LEDs**:
  - **Solid Red**: PSU input line fault or internal component failure.
