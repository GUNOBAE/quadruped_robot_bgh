# Rev C servo power and return-path review

**Design status:** engineering prototype. The satellite boards provide connection and local power distribution; they are not released as validated 20 A assemblies. The retained Rev B main board generates 3.3 V PWM. The front and rear satellites connect those signals to complete, per-servo `GND / V+ / PWM` ports. Their motor current is supplied by external regulators.

This review distinguishes **design targets**, **component specifications**, and **measurements still required**. A terminal marked 24 A, a four-layer stackup, or a clean DRC report does not establish the current rating of the assembled board, its mating plugs, and its wiring.

## Architecture and voltage domains

Keep the two existing external leg regulators and the main-board power branch. Locate each satellite beside its corresponding leg regulator. Use purchased, fully terminated, straight-through JST GH-compatible cables for the three existing main-board links: J2, six front-leg signals; J3, four head signals; J4, six rear-leg signals plus tail. These links remain **PWM-only**. Do not carry servo power through the GH connectors or the Raspberry Pi header.

| Satellite | Servo ports | Motor-supply domain | Supply decision |
|---|---:|---|---|
| Front | Six front leg servos | `VLEG_FRONT` | Existing external leg regulator; 6.0 V is a provisional setpoint based on the identified SPT5435LV-180 and available supplier specification |
| Front | Four head/ear/neck servos | `VAUX_FRONT` | Separate external regulated input; leave unpowered until all four models and their common permitted voltage are confirmed |
| Rear | Six rear leg servos | `VLEG_REAR` | Separate existing external leg regulator; same qualification as the front leg bank |
| Rear | One tail servo | `VAUX_REAR` | Separate regulated input; 4.8 V nominal is the conservative candidate for the SG90 model shown in CAD, subject to physical identification |

Each satellite has **two separate positive power inputs and a common local ground plane**. There is no default bridge from `VLEG` to `VAUX`. The positive outputs of the front and rear leg regulators are never connected together. No converter is implemented on these passive satellites. During leg-only bring-up, leave unidentified auxiliary servos disconnected and disable their PWM outputs; an unpowered servo must not be inadvertently fed through its signal input.

The original robot photograph identifies SPT5435LV-180 leg servos. CAD contains twelve SPT model instances and one SG90 instance near the rear; this does not prove that all four head servos are SG90, nor conclusively identify the installed tail variant. See [servo identification and evidence](SERVO_IDENTIFICATION.md).

TowerPro's SG90 product specification states 4.8 V. Its digital-SG90 product page also contains a manufacturer-admin reply allowing 4.8–6 V for that product. Therefore, a blanket statement that *every SG90 forbids 6 V* is inaccurate. The unverified installed variant is the reason to use a separate tail supply and a 4.8 V provisional setpoint. Do not infer a 6 V rating for an unidentified SG90 clone or for the head servos. [S1, S2]

The PWM pin carries a **3.3 V logic waveform**, not motor power. `V+` on each servo port connects only to its assigned external supply domain. The SPT supplier page lists 3.3–5.0 V PWM compatibility; the physical head/tail variants still need an input-high compatibility check. [S3]

## Current budget: assumptions and limits

The accessible SPT5435LV-180 supplier page lists 1.4 A rated current and 3.5 A blocking current. These are preliminary sizing inputs, not a manufacturer qualification report for the user's individual servos. [S3]

| Calculation | Result | Meaning |
|---|---:|---|
| Six legs × 1.4 A | 8.4 A | Sum of the supplier's rated-current figures; not a prediction of measured walking current |
| Six legs × 3.5 A | 21 A | Simultaneous-stall scenario for one leg bank |
| Twelve legs × 3.5 A | 42 A | Combined leg-rail stall scenario; not battery current, because the regulators transform voltage/current |

The existing module's **20 A label does not demonstrate six-servo simultaneous-stall capability**, even before auxiliary loads are considered. Its cooling, connector limits, current limiting, transient behavior, and enclosure temperature must be established. The separate auxiliary supplies also prevent expression loads from consuming the already narrow leg-supply margin.

Use the following **engineering review and load-test targets**, not operating ratings:

| Path | Sustained-load review target | Transient/fault case to examine | Release condition |
|---|---:|---:|---|
| Each six-servo leg bank | 10 A | 21 A aggregate stall scenario | Temperature, voltage-drop, and regulator-limit measurements at the intended duty cycle |
| Front auxiliary bank | 8 A aggregate review point | Actual head-servo sum remains unknown | Identify four motors, then set voltage/current/fusing from their specifications and measured peaks |
| Rear auxiliary bank | 2 A review point | Actual tail variant remains unconfirmed | Physical model confirmation and measured load profile |
| One leg port | 1.4 A sizing assumption | 3.5 A supplier stall figure | Verify the complete mating plug, original wire, contact temperature, and short-time behavior |

A transient current is not a defined rating without its pulse duration, repetition rate, starting temperature, and allowed voltage drop. Rev C has not qualified those values. The front auxiliary 8 A point is a layout-review target for four ports, not a claim that four unknown motors draw 2 A each or that the fitted connectors are certified for that use.

Do not rely on phase-staggered PWM pulses to enforce a power limit: the servo's internal motor controller determines its motor-current timing. Acceleration limits and motion sequencing may reduce peaks, but regulator capacity and fault protection still need independent validation.

## Input terminals and wires

The chosen power input is **Phoenix Contact MKDS 3/2-5.08, order number 1711725**, two per satellite: one leg input and one auxiliary input. Manufacturer data gives a 24 A nominal contact rating, 2.5 mm² nominal conductor, 5.08 mm pitch, 10.16 × 11.2 mm body footprint, and 18 mm installed height. Recommended finished PCB hole diameter is 1.3 mm for the 0.9 mm square pins. Check the dimensional drawing rather than the inconsistent generic pin-spacing field in the web table. [S4]

The specified tightening torque is 0.5–0.6 N·m and strip length is 8 mm. Support the terminal body while tightening: the manufacturer specifically notes that the solder pins alone must not take the installation torque. Provide vertical screwdriver clearance, wire-entry clearance, and strain relief. This component is through-hole/wave-solder type, not an SMT part. [S4]

Select flexible copper feed wires from the actual branch current, run length, temperature, and voltage-drop budget. A 24 A terminal does not make a thin cable suitable for 24 A. Use equal-quality positive and negative conductors and approved ferrules if the chosen wire termination requires them; do not tin stranded wires for a screw-clamp joint. Support the cable near the board so its weight and vibration do not act on solder joints.

The input-terminal rating is not the per-servo connector rating. Each servo uses a Samtec TSW-103-07-G-S candidate header, with 2.54 mm pitch and 0.635 mm square posts. A factory servo plug is the other half of the connection. Samtec current ratings for specified Samtec socket/header combinations cannot be transferred to an unidentified servo socket contact. [S5]

## Return current and noise

The intended load loop for each servo is:

> Local regulator positive → satellite power input → assigned V+ copper → servo → satellite GND copper → the same regulator's output negative.

Bring the leg-supply negative back with the leg-supply positive; do the same for the auxiliary supply. Route each bank's return toward its own input terminal without forcing combined leg and auxiliary load through a narrow shared neck. At the system level, establish the shared logic/power reference through the existing battery/regulator ground harness. Confirm the actual continuity of regulator outputs to that reference; do not assume it from the word “buck.”

The main HAT and Pi must not be the deliberate load-return route. The existing GH links contain no GND conductor, so they do not add a thin parallel motor-current return path. Route these signal bundles near the corresponding power-return harness, and measure each PWM signal against **local servo-port GND** under simultaneous motor load. Ground offset and cable inductance remain relevant even though the power and signal electronics are on separate boards. [S6]

A future cable-ground addition needs a fresh return-path review. In particular, a broken regulator-negative lead can cause load current to seek a newly added thin cable-ground/main-board route. Buffers do not provide galvanic isolation. The current topology also needs open-return and power-sequencing checks because servo or PWM-device input protection can permit unintended signal-path current.

Retain the main board's source series resistors and output-disable behavior. The satellites do not add an active PWM buffer, local MCU, or I²C bus extension. Four layers help preserve copper area and return continuity; they do not cancel voltage drop, contact resistance, motor magnetic fields, or chassis vibration. The IMU remains on the main board and still requires its own mounting and supply-noise validation.

## Local capacitors and assembly

The selected decoupling population is **two polymer capacitors and one ceramic capacitor per supply rail**: four polymer capacitors plus two ceramic capacitors per satellite. Total for one front/rear pair: eight polymer capacitors and four ceramics.

| Function | Manufacturer part | Per satellite | Key data | Placement |
|---|---|---:|---|---|
| Local bulk decoupling | Panasonic `16SVPK220M` | 4 | 220 µF ±20%, 16 V; C6 case, 6.3 mm diameter × 5.9 mm nominal height; ESR 22 mΩ at 100 kHz | Two across VLEG–GND, two across VAUX–GND; short, wide connections near bank power entry |
| High-frequency bypass | Samsung `CL10B104KA8NNNC` | 2 | 100 nF ±10%, 25 V, X7R, 0603/1608 | One per supply rail near the same entry/bank |

The Samsung ceramic specification is verified against its manufacturer product page. [S11]

The Panasonic rating is 3.3 A RMS ripple at 100 kHz up to 105 °C; the permitted ripple falls at higher temperature and at lower frequencies. This is a capacitor specification, not allowable board current. The manufacturer's C6 land pattern has 2.1 mm inner gap, 9.1 mm total pad span, and 1.6 mm pad width: two 3.5 × 1.6 mm lands with centers 5.6 mm apart. Observe polarity and the manufacturer's reflow profile. [S7, S8, S9]

Two 220 µF parts give **440 µF nominal / 352 µF at the negative capacitance tolerance** per rail. In the idealized relation `ΔV = ΔI × Δt / C`, a 5 A deficit for 50 µs already gives approximately 0.57 V droop at nominal capacitance, before ESR, cable inductance, and regulator response. These parts provide local decoupling; they cannot sustain a stalled leg bank or repair an undersized power supply.

Check the existing regulator's stability and permissible output capacitance before population. Low-ESR polymer capacitors and a cable-connected output network can change a regulator's transient response. Measure startup overshoot, load-release overshoot, ringing, and capacitor ripple current. The 16 V capacitor rating is margin for the capacitor; it does not authorize applying 12 V to a 4.8–6 V servo rail.

The six decoupling parts per board are SMT candidates. The power terminals and per-servo headers remain THT for mechanical reasons. Supplier/JLC assembly codes must be populated only after exact-MPN availability and assembly service are confirmed; no substitute is approved solely because its capacitance and voltage match.

## Copper and layout review

The satellite fabrication target is **four copper layers, 2 oz external copper and 1 oz internal copper**. The actual stackup, finished copper, hole plating, and filled-copper geometry must match the fabrication package. Check the manufacturer's capability and quote for this stackup; do not silently order a standard 1 oz outer-layer variant.

Review the complete path, including pad escapes and return copper:

- Use broad, short leg-power pours; a roughly 10 mm outer-layer trunk is a starting geometry for review, not a 20 A guarantee.
- Connect high-current THT pads directly to their power/ground zones. Thin thermal-relief spokes can dominate the resistance despite a large surrounding pour.
- Fan each individual servo power pad into wide copper immediately. Avoid long necks between densely spaced 2.54 mm pins.
- Keep both positive rails separate on every copper layer, including any stitching vias and filled islands. Do not copy a common PCA9685 carrier's continuous V+ bus across mixed-voltage banks.
- Preserve a broad ground return to each supply's negative terminal; inspect the simultaneous leg-plus-auxiliary return case.
- Use multiple appropriately plated connections when a power path changes layers. A collection of small signal vias is not automatically equivalent to a solid through-hole power pad.
- Do not reduce the motor supply through a ferrite bead sized only for signal currents. Any filter or protection inserted later must carry the full branch current and its transients.

For scale, an ideal, uninterrupted **30 mm × 10 mm × 70 µm** copper strip at room temperature has approximately `R = ρL/(wt) = 0.74 mΩ` using `ρ ≈ 1.72 × 10⁻⁸ Ω·m`. At 10 A it dissipates about 0.074 W; at 21 A about 0.33 W. This calculation excludes pad necks, plated-hole resistance, contact resistance, thermal coupling, copper-temperature rise, and the return conductor. It is a DC resistance illustration, **not an IPC thermal rating or a substitute for the filled-board review**.

### Filled-board findings — reviewed 2026-12-01

The reviewed native files are [front, 64 × 42 mm](../front/kicad/servo_front_rev_c.kicad_pcb) and [rear, 50 × 42 mm](../rear/kicad/servo_rear_rev_c.kicad_pcb). Both contain a 1.6 mm stackup with 0.070 mm external copper and 0.035 mm internal copper. Their filled zones use the following allocation:

| Layer | Copper | Actual function |
|---|---:|---|
| F.Cu | 2 oz target | Separate VLEG and VAUX pours, short signal escapes, local capacitor-ground islands |
| In1.Cu | 1 oz target | Common ground plane |
| In2.Cu | 1 oz target | Separate VLEG and VAUX pours with PWM routing clearances |
| B.Cu | 2 oz target | Common ground plane |

The positive-rail boundary is a 0.60 mm gap: VLEG ends at board-local x = 37.15 mm; VAUX begins at x = 37.75 mm. Servo pin positions are GND at y = 38.00 mm, V+ at y = 35.46 mm, and PWM at y = 32.92 mm. Every power/ground zone uses full pad connections; the power THT pads inherit those solid connections. The main current enters through a 2.6 mm pad with a 1.3 mm finished-hole target. Individual servo pads are 1.7 mm with 1.0 mm holes.

A scan of the **actual filled polygons** sampled horizontal sections at 0.05 mm intervals from local y = 10.013 to 33.963 mm, between the input row and the servo V+ row. Coordinates are measured from the upper-left board-outline corner. The table reports the smallest **sum of parallel copper openings** in that sampled region; it is not the width of one trace, an exhaustive minimum cut through the entire board, or a thermal rating.

| Board/path | Layer | Smallest sampled aggregate opening | Location / interpretation |
|---|---|---:|---|
| Front and rear VLEG | F.Cu | 23.34 mm | Near y = 32.863 mm, the servo PWM through-hole clearance row |
| Front and rear VLEG | In2.Cu | 23.34 mm | Same row; the planes fan around multiple individual antipads |
| Front VAUX | F.Cu | 16.63 mm | Near y = 19.813 mm, capacitor-ground islands |
| Front VAUX | In2.Cu | 16.85 mm | Servo PWM-pad clearance row |
| Rear VAUX | F.Cu | 6.17 mm | Near y = 16.813 mm, capacitor-ground/via features in the narrower auxiliary area |
| Rear VAUX | In2.Cu | 8.25 mm | Near y = 29.063 mm, signal/via clearances |
| Front GND | B.Cu and In1.Cu, each | 40.79 mm | Servo PWM-pad clearance row |
| Rear GND | B.Cu and In1.Cu, each | 33.39 mm | Servo PWM-pad clearance row |

At the leg connector row, approximately 2.88 mm openings between neighboring PWM antipads operate in parallel. The six leg ports are **not** fed solely through one long, narrow strip between the GND and PWM rows. Front and rear power-return planes retain multiple paths to the two negative input pads. The rear auxiliary area is deliberately smaller because it serves one tail port; its local ground-island and via features are the tighter inspected region.

Remaining physical limits are the input terminal/contact and through-hole transfer, the per-servo pad and factory mating contacts, the wire connections, and temperature-dependent current distribution. The scan does not prove equal sharing between layers or between parallel openings. Capacitor GND transfer uses multiple 0.8 mm diameter / 0.4 mm drill vias, but their manufactured plating and ripple-current performance remain part of prototype verification. No empirical current rating is assigned by this review.

The corresponding [front DRC report](../validation/front_pcb_drc.json) and [rear DRC report](../validation/rear_pcb_drc.json) record zero violations and zero unconnected items. DRC/ERC verifies defined electrical/geometric rules; it does not measure connector heating or transient motor performance.

Reviewed-file SHA-256 values:

```text
servo_front_rev_c.kicad_pcb
cc47eb65c86021eb4bcd320324611ef94db54ee8c023b302c10bea842c0e87c8

servo_rear_rev_c.kicad_pcb
6d045be4f9fcbb37df0bd62a0e0fb50d6ba41e9e8d6d8467b4ee5a6639f574e4
```

Regenerate this review if changes alter the filled copper, pad geometry, stackup, or power connections. A silkscreen-only change can change the file hash without changing the reviewed current paths; any such difference should still be explained in the revision record.

## Protection and first power-up

These passive satellite PCBs do not implement current limiting, reverse-polarity protection, a motor emergency stop, or an auxiliary voltage regulator. Provide branch protection upstream, close enough to the source to protect the feed cable. Select the actual fuse from the wire ampacity, weakest contact, normal startup waveform, regulator current-limit behavior, and required interruption rating. A slow high-current fuse sized for six servos does not necessarily protect a damaged individual servo lead.

For prototype bring-up:

1. With all supplies disconnected, verify port-to-port continuity, separate VLEG/VAUX positives, and the absence of V+ to PWM/3.3 V shorts. Check the common ground path to the main electronics.
2. Identify the actual motor at each port and set its supply with the servos disconnected. Leave unidentified auxiliary motors unpowered. Check regulator output polarity with a meter.
3. Confirm header pin 1 is GND, pin 2 V+, pin 3 PWM; compare both the board silk and the actual plug's terminal order. Bare headers are not keyed against reversed insertion.
4. Bring up one supported servo at a time using a current-limited source. Confirm command polarity, mechanical limits, and PWM high level against local GND.
5. Use controlled electrical loads to qualify aggregate distribution current and voltage drop before stressing multiple motors. Record connector, solder-joint, narrow-copper, and regulator temperatures in the intended enclosure.
6. Check startup, movement, abrupt load release, and power-off sequencing. Investigate loss of the normal return path first with controlled loads and a current-limited test setup, rather than disconnecting a loaded robot return. Observe supply voltage and PWM at the farthest port.
7. Set operating limits and branch protection from the measurements. Do not claim successful all-stall testing unless pulse duration, thermal conditions, and acceptance limits were actually recorded.

## Migration from the earlier split servo cables

The new port accepts an **intact factory three-contact servo plug**. The user previously removed the power and ground terminals from some servo housings. Such an already depinned cable will not magically become a complete plug when moved to Rev C.

If the original GND and V+ crimp contacts, retention latches, and housing are intact, restore them to the original three-position housing in the verified order, then perform a pull/retention and continuity check. Do not identify polarity by color alone when records or parts disagree. If contacts or housings are damaged, replace the affected connector/harness with a verified matching assembly or repair it before connection. An ordinary extension cable cannot restore terminals missing at the servo end.

Once a sound three-pin plug is restored, subsequent installation is plug-in: no split power lead, no joint-by-joint GH contact insertion. Add a label to each original servo lead matching its printed joint name. If reach is insufficient, use a complete male-to-female RC-servo extension of suitable wire/contact current capacity. [S10]

## Sources

Sources were checked on 2026-12-01. Product specifications can change; the ordered part's current drawing and revision govern manufacturing.

- **S1 — TowerPro SG90 Analog, manufacturer:** <https://towerpro.com.tw/product/sg90-analog/>
- **S2 — TowerPro SG90 Digital, manufacturer; includes admin replies:** <https://towerpro.com.tw/product/sg90-7/>
- **S3 — Reacher SPT5435LV-180 listing, supplier evidence rather than a verified SPT manufacturer datasheet:** <https://www.reacherbrushless.com/product/product-80-792.html>
- **S4 — Phoenix Contact MKDS 3/2-5.08, 1711725, manufacturer:** <https://www.phoenixcontact.com/en-de/products/pcb-terminal-block-mkds-3-2-508-1711725>
- **S5 — Samtec TSW-103-07-G-S, manufacturer:** <https://www.samtec.com/products/tsw-103-07-g-s>
- **S6 — Pololu, electrical characteristics of servos and control interface:** <https://www.pololu.com/blog/16/electrical-characteristics-of-servos-and-introduction-to-the-servo-control-interface>
- **S7 — Panasonic 16SVPK220M, manufacturer:** <https://industrial.panasonic.com/ww/products/pt/os-con/models/16SVPK220M>
- **S8 — Panasonic SVPK series specification:** <https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C226.pdf>
- **S9 — Panasonic soldering conditions and C6 recommended land pattern:** <https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000COL10.pdf>
- **S10 — Pololu complete male-to-female RC-servo extension example:** <https://www.pololu.com/product/2184>
- **S11 — Samsung CL10B104KA8NNNC manufacturer specification:** <https://product.samsungsem.com/mlcc/CL10B104KA8NNN.do>

For evidence of the installed hardware and what remains unknown, use [SERVO_IDENTIFICATION.md](SERVO_IDENTIFICATION.md). The electrical review does not replace physical connector measurements, assembly inspection, or loaded prototype measurements.
