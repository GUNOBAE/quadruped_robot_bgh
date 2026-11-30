# Gerber visual readback — Rev B.0

The final exported Gerber and Excellon files were rendered independently with gerbonara and visually inspected. The renderer does not use KiCad plot images or a PCB 3D model. The preview manifest records hashes of all input fabrication files.

**Source PCB SHA-256:** `eeeceb920d5cfa37a9331faa7a6eb1a2f85b8ad674011e4e6a4a34e542653ec3`.

## Reviewed views

- [Top fabrication view](../../docs/images/gerber_top.png), with [vector SVG](../../docs/images/gerber_top.svg).
- [Bottom fabrication view](../../docs/images/gerber_bottom.png), with [vector SVG](../../docs/images/gerber_bottom.svg). The bottom view is deliberately mirrored as viewed from underneath the board.
- [Detailed registration review](../../docs/images/gerber_detail_qa.png): MCU thermal land, buck-controller pads, USB-C shell slots and audio pads beside the camera notch.

The previews show **raw drill locations before filling**, as their captions state. Electrical vias will be epoxy-filled and copper-capped according to the fabrication process lists; the small black drill markers are not a prediction of the finished via surface. Display colors identify mask, copper and silk geometry.

## Observations

| Area | Result |
|---|---|
| Overall profile | 75.000 × 56.500 mm centerline outline; chamfered corners and both cable notches are preserved. |
| Cable notches | Left 5.0 × 17.5 mm notch and lower 10.0 × 16.5 mm camera notch appear in the correct positions; bottom view mirrors them consistently. |
| Mask and copper registration | Exposed connector, passive, QFN/TSSOP and power pads align with their mask openings; no whole-layer offset or mirror error is visible. |
| GPIO and battery contacts | All 40 J1 and both J10 drill circles are centered in their corresponding annuli in the two side views. |
| USB-C | Four plated shell slots and two NPTH locator holes align with the copper/connector geometry. |
| MCU thermal pad | All nine U10 thermal holes lie within the exposed thermal-land region, in the intended 3 × 3 pattern. Their special fill/cap classification is retained. |
| Audio / camera edge | The audio footprint and its routed escape geometry remain on the board tongue beside the cutout; the cutout contour is not obscured by an export artifact. |
| Polarity handling | Gerber clear-polarity objects are retained. PNGs were composed from monochrome layer rasters instead of relying on CairoSVG support for the decorative SVG filter effects. |

No additional plotting-registration defect was found in these views. Fine clearance checks remain the responsibility of the numerical DRC/readback reports; visual review does not replace them.

## Final numerical readback binding

The canonical manufacturing readback reports **PASS**:

- **374 / 374** drilled holes/slots matched to the board, including six NPTH holes and four plated slots.
- **322** holes in `ALL_FILL_CAP.csv`: 313 PCB vias and nine U10 thermal PTH pad holes.
- **40** of those holes in `VIP_SUBSET.csv`: 31 PCB vias intersecting SMT lands and nine U10 thermal holes.
- **52** holes/slots in `DO_NOT_FILL.csv`: 42 connector contacts, four USB shell slots and six NPTH holes.
- **170** SMT instances, **75** grouped BOM rows and **170** placement records, with corrected body-center positions verified.

## Reproduction

From the revision directory:

```sh
python tools/render_gerber_readback.py \
  --gerbers manufacturing/gerbers \
  --out docs/images \
  --board-reference kicad/robot_hat_rev_b.kicad_pcb
```

`--board-reference` is used only to record the source-board hash. Rendering geometry comes exclusively from the exported fabrication files. Required Python packages are gerbonara, CairoSVG and Pillow.
