# Independent review — Rev C servo distribution boards

Reviewed on **2026-12-01** with **KiCad 9.0.2**. Scope: the two native distribution-board designs and their correspondence to the frozen Rev B servo connector assignments. This review did not change the PCB or schematic.

## Conclusion

No electrical mapping, port-polarity, or unintended power-bank connection discrepancy was found. All **17 servo ports** retain their original Rev B PWM assignment. The native schematics, exported netlists, source pin maps and PCB pads agree across **100 electrical pins**. Fresh independent KiCad DRC runs, including schematic parity and all severities, returned zero findings on both boards.

This is a **design-file verification**, not a report of tested hardware. Actual servo connector fit, installed servo voltage limits, transient voltage drop, temperature rise, signal margins and robot mounting remain physical acceptance work. See [servo identification evidence](../docs/SERVO_IDENTIFICATION.md) for what is confirmed and what remains unknown.

## Checks actually run

| Check | Method | Result and scope |
|---|---|---|
| Signal assignment | Compare each distribution port's upstream connector and pin with `rev_b/source/design.json` | All 17 agree with the frozen baseline |
| Schematic connectivity | Independently export both native schematics with `kicad-cli sch export netlist --format kicadxml`; compare every electrical node with the source pin map | Front 56 pins; rear 44 pins; no missing, extra or mismatched electrical pins |
| PCB pad connectivity | Load native boards through `pcbnew`; compare every numbered electrical pad with source and schematic | All 100 agree; intentionally unnetted GH mechanical mounting pads named `MP` are excluded from the electrical count |
| Supply-bank allocation | Inspect every servo pad 2 and power-input pad | Six VLEG ports on each board; four front VAUX ports; one rear VAUX port; no PWM pad assigned to a power rail |
| Native DRC and schematic parity | Independent CLI run with `--all-track-errors --schematic-parity --severity-all --exit-code-violations` | Both exit 0; zero violations, unconnected items and parity issues under the project rules |
| Header pitch and direction | Measure actual native pad coordinates and footprint rotation | All 17 ports: 2.54 mm adjacent contact pitch; 5.08 mm outer-contact span; consistent 180° footprint rotation |
| Reference plug-envelope clearance | Intersect the declared JR reference rectangles with one another and other front-courtyard geometries | No overlaps; this uses a published reference envelope, not a measurement of the user's plugs |
| Printed labels | Read native geometry and visually inspect the final front/rear mechanical renders | Every joint alias and G/+/S direction agrees with the corresponding pad nets; J90/J91 polarity labels agree |

| Board | Electrical pins checked | Mapping mismatches | DRC violations | Unconnected items | Schematic parity issues |
|---|---:|---:|---:|---:|---:|
| Front | 56 | 0 | 0 | 0 | 0 |
| Rear | 44 | 0 | 0 | 0 | 0 |

The final package also contains [front DRC](front_pcb_drc.json), [rear DRC](rear_pcb_drc.json), [front netlist](front_netlist.xml), [rear netlist](rear_netlist.xml), and [connectivity summary](connectivity.json). Those package reports are additional evidence; the independent runs described above were separately executed against the same final native designs.

## All 17 port assignments

Every port uses **pin 1 = GND**, **pin 2 = rated servo drive supply V+**, and **pin 3 = PWM signal**. `3.3 V PWM` describes the signal's intended high level from the controller; it is not the servo drive supply voltage. These passive distribution boards do not generate or regulate either supply rail.

| Board | Port | Printed alias | Joint | Rev B signal source | Pin 2 supply | Pin 3 signal |
|---|---|---|---|---|---|---|
| Front | J101 | `FL_C` | FL_COXA | J2.1 | VLEG | `PWM_FL_COXA` |
| Front | J102 | `FL_F` | FL_FEMUR | J2.2 | VLEG | `PWM_FL_FEMUR` |
| Front | J103 | `FL_T` | FL_TIBIA | J2.3 | VLEG | `PWM_FL_TIBIA` |
| Front | J104 | `FR_C` | FR_COXA | J2.4 | VLEG | `PWM_FR_COXA` |
| Front | J105 | `FR_F` | FR_FEMUR | J2.5 | VLEG | `PWM_FR_FEMUR` |
| Front | J106 | `FR_T` | FR_TIBIA | J2.6 | VLEG | `PWM_FR_TIBIA` |
| Front | J107 | `EAR_L` | EAR_L | J3.1 | VAUX | `PWM_EAR_L` |
| Front | J108 | `EAR_R` | EAR_R | J3.2 | VAUX | `PWM_EAR_R` |
| Front | J109 | `HEAD` | HEAD | J3.3 | VAUX | `PWM_HEAD` |
| Front | J110 | `NECK` | NECK | J3.4 | VAUX | `PWM_NECK` |
| Rear | J201 | `RL_C` | RL_COXA | J4.1 | VLEG | `PWM_RL_COXA` |
| Rear | J202 | `RL_F` | RL_FEMUR | J4.2 | VLEG | `PWM_RL_FEMUR` |
| Rear | J203 | `RL_T` | RL_TIBIA | J4.3 | VLEG | `PWM_RL_TIBIA` |
| Rear | J204 | `RR_C` | RR_COXA | J4.4 | VLEG | `PWM_RR_COXA` |
| Rear | J205 | `RR_F` | RR_FEMUR | J4.5 | VLEG | `PWM_RR_FEMUR` |
| Rear | J206 | `RR_T` | RR_TIBIA | J4.6 | VLEG | `PWM_RR_TIBIA` |
| Rear | J207 | `TAIL` | TAIL | J4.7 | VAUX | `PWM_TAIL` |

The four front auxiliary ports share one VAUX bank. Their installed servo models must therefore accept a common supply voltage. Rear VAUX is a separate input for the tail. VLEG and VAUX remain separate positive nets; GND is intentionally common locally.

## Mechanical and polarity check

The front board is **64 × 42 mm**, the rear board **50 × 42 mm**; each native PCB has **four copper layers**. Coordinates below use the nominal upper-left board origin, with x to the right and y toward the servo-edge side. KiCad's absolute origin for this layout is offset by +100 mm on each axis.

All servo ports are placed at x = **9.50 + 5.08 × i mm**, with i beginning at zero independently on each board. Their pad centres are:

| Contact | Net function | y coordinate | Direction from the lower board edge inward |
|---|---|---:|---|
| 1 | GND | 38.00 mm | First; square pad; printed `G` |
| 2 | VLEG or VAUX | 35.46 mm | Middle; printed `+` |
| 3 | Individual PWM | 32.92 mm | Inner; printed `S` |

Thus the visible order **from the lower/servo board edge toward the interior is G / + / S**. Reversing the plug swaps signal and ground, so the unshrouded header requires the printed direction to be followed. The reference factory plug is female; the board connector is male.

| Board / input | Pin 1: positive supply, x/y | Pin 2: GND, x/y |
|---|---|---|
| Front J90, VLEG | 15.00 / 9.00 mm | 9.92 / 9.00 mm |
| Front J91, VAUX | 54.30 / 9.00 mm | 49.22 / 9.00 mm |
| Rear J90, VLEG | 15.00 / 9.00 mm | 9.92 / 9.00 mm |
| Rear J91, VAUX | 40.30 / 9.00 mm | 35.22 / 9.00 mm |

### Reference housing envelope: a CAD check, not actual plug confirmation

The declared envelope is **8.15 mm along the three contacts × 3.00 mm across adjacent ports × 14.25 mm in housing length**, derived from the upper tolerances of the [Pololu JR reference drawing](https://www.pololu.com/product/1924/pictures). In the PCB top view, a rectangle of 3.00 × 8.15 mm centred on pad 2 leaves **2.08 mm between adjacent reference housings** and **2.465 mm to the lower nominal board edge**. These rectangles do not overlap another port's reference envelope or another component's front courtyard.

The actual SPT5435LV-180, tail and head plug housings have not been measured. This check does not establish actual key/tab clearance, connector insertion depth, contact fit, cable bend clearance, enclosure clearance, or the current capability of the existing female contacts. The 14.25 mm housing dimension also does not define the complete installed height above the PCB; insertion depth and wire exit must be checked on hardware.

## Physical acceptance items that file checks cannot resolve

1. **Voltage and model identity.** A prototype photo identifies the leg servo as SPT5435LV-180, but the available 4.8–6 V and 3.3–5 V signal listing is a supplier source. Tail SG90 identification comes from CAD location, not a photographed installed label. The four head/ear models remain unknown. Keep the front VAUX voltage unassigned until all four ratings are known; validate VLEG and rear VAUX against the installed servos. See the separate evidence record for the TowerPro specification and its 4.8–6 V support reply distinction.
2. **Passive supply inputs.** J90/J91 expect externally regulated motor rails. Connecting the raw approximately 12 V battery to these servo-rail inputs would also apply that voltage to the relevant servo V+ contacts. The separate HAT battery input is a different function.
3. **Current and thermal performance.** Six-leg simultaneous demand flows through each board's J90 supply pair and local distribution copper, not through the HAT's PWM connectors. A zero DRC count does not establish safe continuous or stall current for copper, terminals, factory servo contacts, wiring, buck converters or fuses. Measure rail drop and temperature on an assembled prototype at realistic simultaneous load and set current limits accordingly.
4. **Ground and signal reference.** Common external grounding remains required. The local servo return and buck supply return must use the intended power path; the actual off-board return impedance, ground bounce and 3.3 V logic margins are not simulated or measured by this review.
5. **Previously modified leads.** The original PWM-only three-position housings had power and ground removed. Those particular leads need intact original terminals restored, or intact factory/replacement leads, before they can use a full three-contact powered port. A cut lead is not made plug-and-play by the PCB change. Remove the old duplicate servo power connection when migrating a servo to the new powered port.
6. **Assembly and installation.** Verify the actual plug and cable orientation on one unpowered port before wiring all 17. Confirm the board standoffs, upper housing and cable space against the actual robot body. The present check covers the declared connector envelope and PCB geometry, not a complete robot assembly fit.

## Reviewed-file SHA-256

These hashes identify the reviewed electrical source and native design files. Later documentation-only changes do not invalidate their result; any change to these listed design files requires the corresponding checks to be repeated or the exact non-electrical change to be reviewed.

| File, relative to `rev_c/` | SHA-256 |
|---|---|
| `front/source/design.json` | `f41f1f4499cc4683d8eb40711f1b38ef3a2485c600507c144d16ea051d815612` |
| `front/kicad/servo_front_rev_c.kicad_sch` | `297c7060f424f4fddc9e347ab881fb772208e794656ce55f8ce8a4b1e39d84a5` |
| `front/kicad/servo_front_rev_c.kicad_pcb` | `cc47eb65c86021eb4bcd320324611ef94db54ee8c023b302c10bea842c0e87c8` |
| `front/kicad/servo_front_rev_c.kicad_pro` | `dad7aa12d5903e9c96e0594bce2f3f054595c9cb5676e30fad10cf3c2ed268b1` |
| `rear/source/design.json` | `5c45d5406ef7887da6a4c6e0f4ec0ffda594123d3c9054ee38cf9e12dc61996a` |
| `rear/kicad/servo_rear_rev_c.kicad_sch` | `ed3ef4efb47301b5f2ae1ef7cba7e6b31b4b6a3cdee33bbcca765533e9ada9ce` |
| `rear/kicad/servo_rear_rev_c.kicad_pcb` | `6d045be4f9fcbb37df0bd62a0e0fb50d6ba41e9e8d6d8467b4ee5a6639f574e4` |
| `rear/kicad/servo_rear_rev_c.kicad_pro` | `c2467132d5aaf31dfccef4dbb4e7202ae13ea52c1e6aa5843c69547fa8f39493` |
| `../rev_b/source/design.json` — baseline | `516e412ab3636aa70b8466e1c4387c50afd8dd66630579b73575831e5b687967` |
