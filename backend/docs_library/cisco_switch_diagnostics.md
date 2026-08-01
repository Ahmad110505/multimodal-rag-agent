# Enterprise Network Switch Hardware Diagnostic Manual

## 1. System Status LED Lights & Troubleshooting
- **SYST LED Indicators**:
  - **Solid Green**: System is operational and operating normally.
  - **Blinking Green**: System is executing POST (Power-On Self-Test) or loading IOS firmware.
  - **Solid Amber**: System has received power but is experiencing a POST hardware failure or fan fault.
  - **Off**: Unit is powered down or PSU input voltage is out of spec.

- **RPS (Redundant Power Supply) LED**:
  - **Solid Green**: External RPS is connected and ready to supply backup power.
  - **Blinking Amber**: Internal PSU has failed; unit is actively running on backup RPS power.

## 2. Console Port Recovery & Baud Rate Settings
- **Console Terminal Parameters**:
  - Baud Rate: 9600 bps
  - Data Bits: 8
  - Parity: None
  - Stop Bits: 1
  - Flow Control: None
- **Password Recovery Procedure**:
  1. Attach RJ45-to-DB9 or USB Console cable.
  2. Hold the `Mode` button on the front panel while connecting AC power cable.
  3. Release `Mode` button after `SYST` LED flashes green, entering `switch:` prompt.
  4. Type `flash_init` and `load_helper`.
  5. Rename configuration file: `rename flash:config.text flash:config.old`.
  6. Boot switch using `boot` command.

## 3. SFP/SFP+ Optical Transceiver & Port Status
- **Port LED Link States**:
  - **Solid Green**: 1000Mbps / 10Gbps link established, no activity.
  - **Blinking Green**: Active frame transmission/reception.
  - **Alternating Green/Amber**: Link fault or error disabled (`err-disabled`) due to BPDU guard or port security violation.
- **Diagnostic Command**:
  - `show interfaces status`
  - `show controllers ethernet-controller`
