# Servo identity and connector evidence

**Review date:** 2026-12-01  
**Scope:** Rev C replacement of Rev B J2–J4 with individual three-pin servo ports.

The leg-servo family is supported by both an actual prototype photograph and the user's CAD. The tail has a specific CAD model, but its installed part has not been checked. The four head/ear servos remain unidentified. This record distinguishes those evidence levels so a familiar three-pin plug does not become an unsupported voltage or current assumption.

## What was identified

| Group | Evidence | Conclusion | Remaining uncertainty |
|---|---|---|---|
| Twelve leg ports | A readable prototype label says **SPT5435LV-180**. The complete assembly contains twelve `spt5435LV` instances. | Use the SPT5435LV family as the leg design candidate. | Every installed unit has not been individually checked; CAD omits the angle/waterproof suffix. |
| Tail port | One `SG90 - Micro Servo 9g - Tower Pro` instance appears at the rear of the complete assembly. | SG90 is the CAD tail candidate. | Rear/tail assignment is inferred from placement. Physical model and Analog/Digital variant are unverified. |
| Four head/ear ports | No readable model labels or identifiable servo product names were found in the accessible head material. | Keep each model and its drive-voltage rating **unresolved**. | Do not assign SG90, 6 V, or a stall current merely because another group uses it. |

### Physical leg label

![Leg servo label from the original prototype photograph](images/leg-servo-label.png)

Source: `KakaoTalk_20260409_221747780.jpg` inside `Quadruped Robot dog(1).zip`. This image is a tightly cropped, rotated and scaled excerpt; its lettering was not generated or rewritten. The readable label supports **SPT5435LV-180 / 35KG** on the pictured leg servo. The force marking is not an electrical current rating.

The archive's Fusion file independently contains `spt5435LV` and the component names `FL_Coxa_motor`, `FR_Coxa_motor`, `BL_Coxa_motor`, and `BR_Coxa_motor`.

### CAD count and tail placement

In `assamble(완성형)(1).step`, the twelve SPT instances comprise two within each FL, FR, BR and BL leg subassembly, plus four root-level coxa instances. The SG90 has one root occurrence and one nested geometry occurrence; these are **one servo, not two**.

The SG90 root transform is approximately **(-23.15, +128.10, +44.30) mm**. Rear-leg assembly origins are at y ≈ +118.66 mm, while the front-leg origins are at y ≈ −104.64 mm and the cameras are at y ≈ −161 to −174 mm. This supports a rear/tail placement inference. It does not confirm the fitted servo's label.

The separate `head&gear.stp` has a generic `Document` product name and supplies no model identity for the four head/ear ports.

## Voltage, current and signal: evidence levels

### Leg servos: model found, manufacturer electrical limits still open

A [Reacher SPT5435LV-180 listing](https://www.reacherbrushless.com/product/product-80-792.html) publishes 4.8–6.0 V supply, 3.3–5.0 V PWM, 1.4 A rated current, 3.5 A blocking current, and brown/red/orange for ground/power/signal.

**These are provisional supplier claims.** Reacher's relationship to the SPT manufacturer was not established, and an authoritative SPT model datasheet could not be retrieved. The listing also contains inconsistent timing fields and an idle-current unit error. It is therefore not sufficient evidence for guaranteed stall current, logic thresholds, or production release.

If 3.5 A is used in a preliminary load calculation, label it an assumption sourced from that listing. Six such servos produce a **21 A arithmetic case**, before any head/tail load; that is not a measured robot current and does not validate a converter advertised as “20 A.” Final current limits require the exact model's documentation or measured transient data with justified margin.

### Tail candidate: avoid an oversimplified SG90 voltage rule

TowerPro's official [SG90 Analog](https://towerpro.com.tw/product/sg90-analog/) and [SG90 Digital](https://towerpro.com.tw/product/sg90-7/) specification sections list **4.8 V** and a **JR plug** compatible with JR/Futaba interfaces.

There is a material qualification: on the Digital product page, the manufacturer's admin reply dated 2021-11-07 accepts **4.8–6 V** and describes operation current of approximately **0.5–2 A**. Consequently:

- The headline 4.8 V value alone is not proof that all SG90 versions prohibit 6 V.
- The Digital-page reply is not a guaranteed stall-current specification.
- The CAD does not establish which Analog/Digital version, clone, or later replacement is installed.
- Confirm the installed tail variant before selecting its rail. Do not extend its rating to the four unidentified head/ear servos.

Neither official product specification supplies a guaranteed input-high/input-low threshold table for validating every installed servo at 3.3 V.

### PWM and drive power are separate

Each proposed port assigns **pin 1 = GND, pin 2 = V_SERVO, pin 3 = PWM**. V_SERVO is the motor's drive supply, selected for that servo model. PWM is the board's **3.3 V logic signal**. The two must remain distinct in the schematic, silkscreen, wiring diagram and acceptance measurements.

A 3.3 V control output does not imply a 3.3 V motor supply, and a 6 V motor supply does not justify applying 6 V to a GPIO or PWM input.

## Factory connector: reference convention versus measured fit

[Pololu's first-party servo-interface documentation](https://www.pololu.com/blog/16/electrical-characteristics-of-servos-and-introduction-to-the-servo-control-interface) describes the common RC interface: a three-contact female plug at **0.1 inch = 2.54 mm pitch**, with power in the middle and ground/signal at the outer positions. It also distinguishes JR and Futaba housings. Its [JR extension cable documentation](https://www.pololu.com/product/786) confirms mating to 0.1-inch male headers.

That supports a **2.54 mm, 1×3 male-header design proposal**. It does not measure this robot's plugs.

| Item | Reference-supported | Verified on the robot |
|---|---|---|
| Common RC contact pitch | 2.54 mm | No |
| Common centre pin | Drive V+ | No direct continuity/pin-order check |
| Selected board pin order | 1 GND / 2 V+ / 3 PWM | Proposed, pending actual-plug check |
| Factory housing/key clearance | Depends on JR/Futaba/other housing | No |
| Female contact current rating | Model and contact dependent | No |
| All models accept 3.3 V PWM | Cannot be inferred from pitch or wire colours | No |

Before fixing the connector footprint, measure adjacent contact centres and the span across the two outer contacts: nominal values are 2.54 mm and 5.08 mm. Verify actual wire functions, trial-fit an intact plug, and check key clearance, insertion depth and retention. A bare header does not provide the polarization features of a matching receiver housing. Printed pin direction helps assembly but is not mechanical reverse-insertion protection.

## Migration from the existing de-pinned wiring

Earlier wiring removed GND and V+ terminals from some servo housings and connected those conductors directly to the external bucks. A new full-power three-pin port cannot turn that PWM-only housing back into an intact factory plug by itself.

- If the original GND and V+ terminals were only removed and are undamaged, return them to their correct original housing positions.
- If a wire was cut or a terminal damaged, use an intact factory lead, an approved replacement lead, or a deliberate repair. Do not describe that condition as zero-modification plug-and-play.
- Remove the superseded direct power feed before supplying the same servo through the new port. Duplicate wiring must not unintentionally parallel converters or leave an unprotected alternate feed.
- Verify continuity and polarity with all supplies disconnected.

The promised no-crimp assembly method applies to **intact factory three-wire leads whose actual pitch, pin order and current capacity match the board**. Extending those leads with a compatible premade extension is a separate, reviewable harness choice.

## Source traceability

| Source | SHA-256 |
|---|---|
| `Quadruped Robot dog(1).zip` | `a45734ef7bcbc70b507fcc31c0e8c8af55e2e2c38b6c4a75976c102287515228` |
| Original prototype photograph | `4f13b68749926879229a306416bcf514fdcbcb179c85850f60e17cdf1d749c78` |
| `assamble(완성형)(1).step` | `ea26d19e247a7fa959e377f34445e4c12c8e204c94ec02c421df790ceabe4af8` |
| Archive `assamble.f3d` | `ea21782ab0fa70eed1fe3554391d6569aa79b3777de997ea58221608b2a874d5` |

The full original inputs are not duplicated here. Machine-readable claims, CAD occurrence IDs, evidence limits and crop processing are recorded in [servo_evidence.json](../source/servo_evidence.json).

