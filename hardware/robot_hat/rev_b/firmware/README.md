# Robot HAT Rev B — disabled bring-up firmware

This is a **compiled diagnostic starting point for the custom RP2354A board**. It keeps both PCA9685 OE pins high, leaves both controllers asleep, and writes all outputs full-off. There is no code path that enables a servo waveform. `SET_TARGETS` and `ENABLE_OUTPUTS` return `CALIBRATION_REQUIRED`.

The image is useful for checking the MCU, the two independent PCA I²C buses, UART and INA229 SPI. It is not a gait controller, calibrated servo driver, battery state-of-charge estimator or completed robot firmware. It has not been run on the physical Rev B board.

## Implemented behavior

| Area | Implemented |
| --- | --- |
| Reset/startup | External OE pull-ups are complemented by early GPIO output-high initialization, before peripheral setup. |
| PCA9685 | Independent I²C0/0x40 and I²C1/0x41 instances, 400 kHz, bounded 5 ms I²C operations, sleep/full-off writes and readback of control state. |
| UART | 115200 baud, 8N1, MCU GP0 TX and GP1 RX, no flow control; versioned frame/length/CRC/sequence checks. |
| Command timeout | HELLO establishes the session; PING renews a nominal 250 ms deadline. Expiry invalidates the session and records a fault. Other queries do not renew it. |
| Hardware watchdog | 500 ms watchdog, fed after the bounded main-loop work; not paused by a debugger. |
| INA229 | Device ID check, mode-1 SPI at 1 MHz, triggered bus/shunt/die-temperature conversion at approximately 10 Hz, conversion-ready/timeout and diagnostic validity flags. |
| Electrical telemetry | Raw counts plus bus µV, signed shunt nV and signed die-temperature m°C. Values are integer conversions, truncating fractional output units toward zero. |
| Host helper | `tools/uart_probe.py` reads diagnostic state and sends PING/DISABLE; it never sends a motion-enable command. |

Current, power, energy, charge and SOC are not reported. The actual external shunt value and calibrated range have not been supplied, so the driver deliberately writes `SHUNT_CAL = 0`. USB CDC is not implemented; USB stdio is disabled and UART is the only owner. The hardware's USB connector and ROM bootloader remain separate from this application's protocol.

The command timeout is checked by the main loop, not a hard real-time interrupt deadline. Its final latency, watchdog/reset behavior, PCA output levels and UART robustness must be measured on the actual board. This disabled image does not implement command-age validation or joint/rate limits because it rejects all motion commands.

## Build

The recorded build used Pico SDK **2.2.0**, commit `a1438dff1d38bd9c65dbd693f0e5db4b9ae91779`, and Arm GNU Toolchain **13.2.Rel1**. The custom board header selects Cortex-M33 / `rp2350-arm-s`, RP2350A package layout and **2 MiB flash** for RP2354A. It does not import the Pico 2 board's power-control pins or 4 MiB flash assumption.

```sh
git clone --branch 2.2.0 --depth 1 https://github.com/raspberrypi/pico-sdk.git /path/to/pico-sdk
cmake -S . -B build \
  -DPICO_SDK_PATH=/path/to/pico-sdk \
  -DPICO_TOOLCHAIN_PATH=/path/to/arm-gnu-toolchain \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4
```

The default build creates ELF, BIN and HEX output. `PICO_NO_PICOTOOL=1` intentionally avoids a picotool dependency; no UF2 output is claimed. The ELF can be used with a supported RP2350 SWD/debug workflow. Do not infer that compiling proves flashing or hardware execution.

The SDK may warn that TinyUSB is absent when only a shallow SDK checkout is used. This UART-only target does not link TinyUSB. Add and validate a VBUS-aware self-powered USB device implementation before enabling USB CDC in a later revision.

## Protocol v1

All multibyte fields on UART are little-endian. SPI register values are separately transferred most-significant-byte first as required by INA229.

| Frame byte offset | Length | Meaning |
| --- | --- | --- |
| 0 | 2 | Sync bytes `A5 5A` |
| 2 | 1 | Version = `01` |
| 3 | 1 | Command; response = request command OR `80` |
| 4 | 2 | Sequence number |
| 6 | 2 | Payload length, 0–64 |
| 8 | N | Payload |
| 8+N | 2 | CRC-16/CCITT-FALSE of bytes 2 through 7+N; polynomial 1021, initial FFFF, no reflection, no final XOR |

The CRC check value for ASCII `123456789` is `29B1`. A HELLO request with sequence `1234` is also recorded in `VALIDATION.json`. A partial frame is discarded after more than 50 ms between received bytes. Invalid length/version/CRC sets a bad-frame fault and keeps outputs disabled.

After HELLO, a new sequence must be ahead of the previous accepted sequence by 1–32767 modulo 65536. Duplicate, backward and ambiguous half-range values are rejected. HELLO starts a new session regardless of earlier sequence. DISABLE is always actionable after valid framing, including when the session has expired or the sequence is old; it does not advance session sequence or renew the deadline. This is framing/error detection, not cryptographic authentication.

| Command | ID | Request payload | Response |
| --- | --- | --- | --- |
| HELLO | `01` | Empty | Status, establishes session and deadline |
| GET_STATUS | `02` | Empty | Status |
| PING | `03` | Empty | Result byte, renews deadline |
| SET_TARGETS | `10` | Any framed payload within 64 bytes | Result `04`, motion is unimplemented |
| ENABLE_OUTPUTS | `11` | Empty | Result `04`, motion is unimplemented |
| DISABLE_OUTPUTS | `12` | Empty | Result byte; OE remains high |
| GET_POWER | `20` | Empty | Electrical telemetry |
| CLEAR_FAULT | `30` | Empty | Result `05`, unsupported; sticky fault history clears on reboot |

Result bytes: `00 OK`, `01 BAD_LENGTH`, `02 NO_SESSION`, `03 BAD_SEQUENCE`, `04 CALIBRATION_REQUIRED`, `05 UNSUPPORTED`, `06 DEVICE_NOT_READY`. A rejected query can return a one-byte result rather than the normal structured payload; a host must inspect length and result.

### Status response: 23 bytes

Python format: `<BIIBBBBHIHH`.

| Offset | Type | Field |
| --- | --- | --- |
| 0 | u8 | Result |
| 1 | u32 | Sticky fault flags |
| 5 | u32 | MCU uptime in ms, wraps modulo 2³² |
| 9 | u8 | PCA initialization/readback mask: bit 0 legs, bit 1 expression |
| 10 | u8 | INA229 present/configuration readback passed |
| 11 | u8 | Session active |
| 12 | u8 | Outputs enabled, always zero in this image |
| 13 | u16 | Calibration version, zero |
| 15 | u32 | Firmware identifier `00010000` for diagnostic version 0.1.0 |
| 19 | u16 | Last session sequence |
| 21 | u16 | Nominal command timeout, 250 ms |

Fault bits 0–9 are calibration missing, leg-PCA initialization failure, expression-PCA initialization failure, INA initialization failure, command timeout, invalid frame, watchdog reboot, INA conversion timeout, invalid sequence and UART transmit timeout. Bit 0 is expected in every status response from this image. Historical faults may remain set after a later valid HELLO/sample.

### Electrical telemetry response: 32 bytes

Python format: `<BBHIiIhHIii`.

| Offset | Type | Field |
| --- | --- | --- |
| 0 | u8 | OK if cached sample is valid, otherwise DEVICE_NOT_READY |
| 1 | u8 | Flags: bit 0 present, bit 1 sample valid, bit 2 conversion pending, bit 3 voltage-only/un-calibrated telemetry |
| 2 | u16 | INA229 DIAG_ALRT from completed conversion |
| 4 | u32 | MCU sample-completion timestamp in ms |
| 8 | i32 | Sign-extended 20-bit shunt count |
| 12 | u32 | 20-bit bus-voltage count |
| 16 | i16 | Die-temperature count |
| 18 | u16 | Reserved, zero |
| 20 | u32 | Bus µV |
| 24 | i32 | Shunt nV |
| 28 | i32 | Die temperature m°C |

Read the validity bit and timestamp before using values. While the next conversion is pending, the previous completed sample may still be valid; the timestamp reveals its age. A failed conversion invalidates the sample but does not overwrite cached values with a plausible-looking zero. These three measurements come from one completed triggered cycle. The die temperature is the INA229 chip temperature, not a battery-cell temperature measurement.

## Host probe

On the Pi, first verify the UART2 overlay/device path described in the hardware pinout. Then:

```sh
python3 -m pip install pyserial
python3 tools/uart_probe.py /dev/YOUR_VERIFIED_UART --seconds 5
```

Only the normal Pi UART link is tested by this helper. A timeout causes it to stop with an error; it does not silently reconnect, clear faults or enable outputs. Its final DISABLE request is an additional request to keep the already-disabled state.

## Verification performed

The Cortex-M33 firmware cross-build completed with `-Wall -Wextra -Werror`. Host C checks exercise an independent CRC known vector, maximum payload, corruption, bad version, oversize length, sequence wrap/replay, parser timeout/recovery and INA229 signed/unit conversion boundaries. The host checks were run with address/undefined-behavior sanitizers; leak scanning was disabled because this execution environment uses ptrace. This program allocates no heap memory in its frame/units tests.

Python framing and status/telemetry unpacking were checked with known values. Full MCU state-machine timing, I²C/SPI electrical exchanges, physical watchdog recovery and Pi host integration remain hardware tests. See `VALIDATION.json` for exact toolchain versions, source hashes and artifact sizes.

To reproduce the host C checks:

```sh
cc -std=c11 -Wall -Wextra -Werror -Iinclude \
  tests/test_protocol.c src/protocol.c -o test_protocol
./test_protocol
```

## Next implementation boundary

Before a future image can generate motion, add the actual servo model/period and per-joint calibration; validate a complete target vector and limits; define ownership and command-age handling; apply both PCA states while OE is high; and measure the explicit arm/disarm/fault transitions. GPIO OE low must remain unreachable until those conditions are satisfied. Removing one line from this diagnostic image is not an implemented motion-control system.

The Pi-side BNO085, OLED, audio and robot gait code belong in their own host integration work. This MCU firmware does not claim to implement them.

## Sources and third-party notice

- [Pico SDK 2.2.0](https://github.com/raspberrypi/pico-sdk/tree/2.2.0): build API, peripheral drivers and RP2350 support. `pico_sdk_import.cmake` is copied from this release and retains its notice; the licence is included in `third_party/pico_sdk_LICENSE.txt`.
- [NXP PCA9685 data sheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf): MODE1/MODE2, register auto-increment, full-off bits and output-enable behavior.
- [TI INA229 data sheet, SLYS023A](https://www.ti.com/lit/ds/symlink/ina229.pdf): SPI frame/mode, register addresses, conversion control, diagnostic flags and voltage/temperature scaling.
