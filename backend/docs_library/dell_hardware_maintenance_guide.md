# Dell Official Hardware Maintenance & Diagnostic Reference Guide

## 1. Dell PowerEdge Server & OptiPlex Desktop Diagnostic LED Codes
### 1.1 Front Panel Diagnostic LEDs & Beep Codes
- **Dell OptiPlex / Inspiron / Latitude Power LED Blink Patterns (Yellow/White)**:
  - **2 Yellow, 1 White**: Processor CPU initialization fault or socket damage.
  - **2 Yellow, 2 White**: System board, power rail (+12V/+5V/+3.3V), or BIOS corruption failure.
  - **2 Yellow, 3 White**: System memory (RAM) detected, but memory initialization error or channel failure.
  - **2 Yellow, 4 White**: Memory / RAM module failure. Uncorrectable ECC or rank failure.
  - **2 Yellow, 5 White**: Real-Time Clock (RTC) power failure. Replace CR2032 coin battery on motherboard.
  - **2 Yellow, 7 White**: Display / LCD screen failure or graphics card connection fault.

### 1.2 Dell iDRAC9 Diagnostic Codes (PowerEdge R640 / R740 / R650 / R750 / R760)
- `UEFI0058`: Unable to initialize CPU. Check socket pins and CPU auxiliary 8-pin power headers.
- `PWR0006`: Power Supply Unit (PSU) redundancy lost. Check input line voltage (90V-240V AC).
- `MEM0001`: Multi-bit ECC memory error at DIMM slot location (e.g. A1, B2). Immediate replacement required.
- `MEM0701`: Correctable memory ECC threshold exceeded. Re-seat DIMM and clean contacts.
- `PDR1001`: Physical Disk failed or foreign array configuration detected on PERC H740P / H755 controller.

---

## 2. Dell Latitude & XPS Laptop Hardware Troubleshooting
### 2.1 Battery & Power Delivery Diagnostics
- **M-BIST (Motherboard Built-In Self-Test)**:
  1. Turn off laptop, connect AC adapter.
  2. Press and hold the `M` key and Power Button simultaneously.
  3. M-BIST checks the system board power rails and Embedded Controller (EC). LED glows solid amber if rail failure is detected.
- **L-BIST (LCD Built-In Self-Test)**:
  1. Press and hold the `D` key while powering on the laptop.
  2. The display cycles through solid Red, Green, Blue, White, and Black screens to isolate panel vs GPU faults.

### 2.2 Dell ePSA / SupportAssist Pre-Boot System Assessment
- Press `F12` during boot splash screen, select `Diagnostics`.
- Error Code `2000-0142`: Hard Drive / SSD self-test failure.
- Error Code `2000-0151`: Optical / NVMe drive SMART predictive failure threshold exceeded.
