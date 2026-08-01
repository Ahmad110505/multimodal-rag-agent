# Dell Official Hardware Maintenance & Diagnostic Reference Manual

## 1. Dell OptiPlex, Inspiron, Vostro, XPS & Latitude Diagnostic Codes
### 1.1 Front Panel Power LED Flash Sequence Matrix (Yellow/White Pattern)
- **1 Yellow, 1 White**: Motherboard / System Board Component Failure.
- **2 Yellow, 1 White**: CPU Processor Initialization Failure or Socket Pin Fault.
- **2 Yellow, 2 White**: Motherboard, Power Rail (+12V/+5V/+3.3V), or BIOS Firmware Failure.
- **2 Yellow, 3 White**: Memory / RAM detected, but memory initialization error or channel fault.
- **2 Yellow, 4 White**: Memory / RAM module failure. Uncorrectable ECC error or SPD chip fault.
- **2 Yellow, 5 White**: Real-Time Clock (RTC) power failure. Replace CR2032 3V coin cell battery.
- **2 Yellow, 6 White**: Video Card / Chipset Failure.
- **2 Yellow, 7 White**: Display Panel / LCD screen failure or eDP cable unseated.
- **3 Yellow, 1 White**: CMOS battery voltage low or RTC reset jumper active.
- **3 Yellow, 2 White**: PCI / PCIe slot expansion card error.
- **3 Yellow, 4 White**: BIOS Recovery 1 / 2 image corruption detected.

### 1.2 Dell iDRAC9 & PowerEdge Enterprise Server Diagnostic Codes
- `UEFI0058`: Unable to initialize CPU. Check socket pins and CPU auxiliary 8-pin power headers.
- `PWR0006`: Power Supply Unit (PSU) redundancy lost. Check input line voltage (90V-240V AC).
- `MEM0001`: Multi-bit ECC memory error at DIMM slot location (e.g. A1, B2). Immediate replacement required.
- `MEM0701`: Correctable memory ECC threshold exceeded. Re-seat DIMM and clean contacts.
- `PDR1001`: Physical Disk failed or foreign array configuration detected on PERC H740P / H755 controller.
- `FAN0001`: Cooling fan tachometer output below minimum threshold. Replace fan module.

---

## 2. Dell Hardware Diagnostics (ePSA & Built-In Self-Tests)
### 2.1 Dell ePSA / SupportAssist Pre-Boot System Assessment
- Press `F12` during Dell splash screen, select `Diagnostics`.
- **Error Codes**:
  - `2000-0141`: No drive detected on internal SATA / NVMe interface.
  - `2000-0142`: Hard Drive / SSD self-test short test failed.
  - `2000-0146`: Self-test log contains previous drive errors.
  - `2000-0151`: Smart Predictive Failure threshold exceeded on storage device.
  - `2000-0251`: Event log full / NVRAM clear required.

### 2.2 Motherboard & LCD Built-In Self-Tests (M-BIST & L-BIST)
- **M-BIST (Motherboard Test)**: Disconnect power, hold `M` key while powering on. LED turns amber on power rail failure.
- **L-BIST (LCD Test)**: Hold `D` key while powering on. Displays solid colors (Red, Green, Blue, White, Black) to isolate panel vs GPU faults.
