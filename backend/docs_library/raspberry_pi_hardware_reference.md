# Raspberry Pi 4 / 5 Hardware Reference & Embedded Technician Guide

## 1. Power Management IC (PMIC) & Green ACT LED Diagnostic Flash Codes
### 1.1 Boot EEPROM Status Flash Sequences (Green ACT LED)
- **3 Flashes**: `start*.elf` file not found or corrupted on microSD card / NVMe boot drive.
- **4 Flashes**: `start*.elf` file failed to launch. Unsupported bootloader version or corrupted fat32 boot partition.
- **7 Flashes**: Kernel image `kernel8.img` not found on boot partition.
- **8 Flashes**: SDRAM / LPDDR4 memory chip initialization error. Physical damage to SoC RAM package or insufficient voltage rail supply.
- **Continuous Pattern (Long / Short Pattern)**:
  - **4 Long + 4 Short**: Thermal shutdown threshold reached (SoC die temperature > 85°C).
  - **4 Long + 5 Short**: Unsupported mainboard revision or corrupted SPI EEPROM bootloader firmware.

### 1.2 USB Power Output & Undervoltage Protection Warning
- **Power Requirement Specifications**:
  - **Raspberry Pi 4B**: Requires 5.1V DC at 3.0A (15.3W) via USB Type-C connector.
  - **Raspberry Pi 5**: Requires 5.1V DC at 5.0A (25.5W) supporting USB Power Delivery (USB-PD) 5V/5A profile.
- **Undervoltage Symptoms**:
  - Yellow Lightning Bolt icon visible on display or Kernel message `Undervoltage detected!`.
  - PMIC drops USB peripheral current budget from 1.6A down to 600mA when non-PD 3A power supply is attached.

---

## 2. GPIO Pinout Specifications & Interface Headers
### 2.1 40-Pin Header Layout & Electrical Tolerances
- **Voltage Levels**:
  - **All GPIO Pins**: 3.3V Logic Levels. **NOT 5V TOLERANT**. Exceeding 3.3V on any GPIO header pin will permanently destroy the Broadcom BCM2711 / BCM2712 SoC.
  - **3.3V Pins (Pin 1 & Pin 17)**: Combined maximum current draw across 3.3V rails: **50 mA**.
  - **5V Pins (Pin 2 & Pin 4)**: Tied directly to 5V USB-C power input rail. Maximum current draw depends on power supply headroom.

### 2.2 Dedicated Peripheral Interfaces (UART, I2C, SPI)
- **UART0 (Serial Console)**:
  - TXD: GPIO 14 (Pin 8)
  - RXD: GPIO 15 (Pin 10)
  - Ground: Pin 6 / Pin 9 / Pin 14
- **I2C Bus 1**:
  - SDA: GPIO 2 (Pin 3) with physical 1.8kΩ pull-up resistor onboard.
  - SCL: GPIO 3 (Pin 5) with physical 1.8kΩ pull-up resistor onboard.
- **SPI Bus 0**:
  - MOSI: GPIO 10 (Pin 19)
  - MISO: GPIO 9 (Pin 21)
  - SCLK: GPIO 11 (Pin 23)
  - CE0#: GPIO 8 (Pin 24)
