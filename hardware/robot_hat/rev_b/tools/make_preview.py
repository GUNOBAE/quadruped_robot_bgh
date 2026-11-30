#!/usr/bin/env python3
"""Make a labelled placement overview from actual KiCad PCB geometry.

Run with the Python interpreter that provides KiCad's pcbnew module, for example:
  /usr/bin/python3 make_preview.py robot_hat_rev_b.kicad_pcb --out preview/placement --png

Outputs SVG and a JSON geometry/provenance manifest. --png additionally uses
CairoSVG, either in this interpreter or in the interpreter selected by --rasterizer.
No board, footprint, or component position is changed. Pads come from pcbnew's
effective copper polygons, bodies from Fab geometry, and the outline from Edge.Cuts.
Routing and planes are intentionally omitted from this placement illustration.
The labelled references are specific to Robot Controller Rev B; their positions
are always read from the input board. Missing required references cause an error.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew


COLORS = {
    "paper": "#f3f6f7", "ink": "#162b37", "muted": "#536a76",
    "board": "#153f3b", "board_edge": "#41695e", "pad": "#e1bd71",
    "silk": "#e2e9e3", "body": "#0d2928", "fab": "#8caaa0",
    "connector": "#d7dfd9", "control": "#6452a8", "sensor": "#007e8b",
    "power": "#af5b13", "audio": "#a23d66", "mechanical": "#697d86",
    "host": "#2a6d9e",
}
PAGE_W, PAGE_H = 1360, 1095
SCALE, BOARD_X, BOARD_Y = 10.0, 285.0, 240.0


def mm(value):
    return float(pcbnew.ToMM(value))


def point(value):
    return mm(value.x), mm(value.y)


def key(p):
    return round(p[0], 5), round(p[1], 5)


def polygon_points(chain):
    return [point(chain.CPoint(i)) for i in range(chain.PointCount())]


def shape_paths(shape):
    """Return board-coordinate polylines; sampled arcs have <=0.05 mm segments."""
    kind = shape.GetShapeStr()
    if kind == "Line":
        return [[point(shape.GetStart()), point(shape.GetEnd())]]
    if kind == "Rect":
        pts = [point(p) for p in shape.GetRectCorners()]
        return [pts + [pts[0]]]
    if kind == "Polygon":
        ps = shape.GetPolyShape()
        return [polygon_points(ps.COutline(i)) for i in range(ps.OutlineCount())]
    if kind == "Circle":
        c, radius = point(shape.GetCenter()), mm(shape.GetRadius())
        count = max(32, math.ceil(2 * math.pi * radius / 0.05))
        return [[(c[0] + radius * math.cos(i * 2 * math.pi / count),
                  c[1] + radius * math.sin(i * 2 * math.pi / count))
                 for i in range(count + 1)]]
    if kind == "Arc":
        c = point(shape.GetCenter())
        s, mid, e = map(point, (shape.GetStart(), shape.GetArcMid(), shape.GetEnd()))
        start, middle, end = [math.atan2(p[1] - c[1], p[0] - c[0]) for p in (s, mid, e)]
        sweep = (end - start) % (2 * math.pi)
        if (middle - start) % (2 * math.pi) > sweep + 1e-9:
            sweep -= 2 * math.pi
        radius = math.dist(c, s)
        count = max(8, math.ceil(abs(sweep) * radius / 0.05))
        return [[(c[0] + radius * math.cos(start + sweep * i / count),
                  c[1] + radius * math.sin(start + sweep * i / count))
                 for i in range(count + 1)]]
    raise ValueError(f"Unsupported geometry: {kind}; refusing to invent a shape")


def join_paths(paths):
    """Join Fab/outline segments by exact endpoints, without changing geometry."""
    remaining = [p[:] for p in paths if len(p) >= 2]
    result = []
    while remaining:
        chain = remaining.pop(0)
        while key(chain[0]) != key(chain[-1]):
            found = False
            for index, other in enumerate(remaining):
                if key(chain[-1]) == key(other[0]):
                    chain.extend(other[1:])
                elif key(chain[-1]) == key(other[-1]):
                    chain.extend(list(reversed(other))[1:])
                else:
                    continue
                remaining.pop(index)
                found = True
                break
            if not found:
                break
        result.append(chain)
    return result


def area(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1]
                   for a, b in zip(points, points[1:] + points[:1])) / 2)


class Drawing:
    def __init__(self, xmin, ymin):
        self.xmin, self.ymin = xmin, ymin
        self.parts = []

    def xy(self, p):
        return BOARD_X + (p[0] - self.xmin) * SCALE, BOARD_Y + (p[1] - self.ymin) * SCALE

    def path(self, pts, fill="none", stroke="none", width=1, close=False,
             dash=None, opacity=None, board=True):
        coords = [self.xy(p) for p in pts] if board else pts
        d = "M " + " L ".join(f"{x:.3f},{y:.3f}" for x, y in coords)
        if close:
            d += " Z"
        attrs = f'fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}"'
        if dash:
            attrs += f' stroke-dasharray="{dash}"'
        if opacity is not None:
            attrs += f' opacity="{opacity}"'
        self.parts.append(f'<path d="{d}" {attrs} stroke-linejoin="round" stroke-linecap="round"/>')

    def circle(self, p, radius, fill, stroke="none", width=1, board=True):
        x, y = self.xy(p) if board else p
        self.parts.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def text(self, x, y, text, size=14, color=None, weight=400, anchor="start", rotate=None):
        transform = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
        self.parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{color or COLORS["ink"]}" '
                          f'text-anchor="{anchor}"{transform}>{html.escape(text)}</text>')


def fab_paths(footprint, back=False):
    layer = pcbnew.B_Fab if back else pcbnew.F_Fab
    result = []
    for g in footprint.GraphicalItems():
        if isinstance(g, pcbnew.PCB_SHAPE) and g.GetLayer() == layer:
            result.extend(shape_paths(g))
    return result


def center(footprint):
    paths = fab_paths(footprint, back=footprint.GetLayer() == pcbnew.B_Cu)
    closed = [p for p in join_paths(paths) if key(p[0]) == key(p[-1])]
    if closed:
        p = max(closed, key=area)
        return (min(a[0] for a in p) + max(a[0] for a in p)) / 2, (min(a[1] for a in p) + max(a[1] for a in p)) / 2
    return point(footprint.GetPosition())


def notches(outline, xmin, ymin, xmax, ymax):
    pts = outline[:-1] if key(outline[0]) == key(outline[-1]) else outline
    result = {}
    for i in range(len(pts)):
        a, b, c, d = [pts[(i + j) % len(pts)] for j in range(4)]
        if abs(a[0] - xmin) < 1e-5 and abs(d[0] - xmin) < 1e-5 and b[0] > xmin and key((b[0], 0)) == key((c[0], 0)):
            result["pcie"] = {"anchor": ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2),
                              "width_mm": b[0] - xmin, "height_mm": abs(b[1] - c[1])}
        if abs(a[1] - ymax) < 1e-5 and abs(d[1] - ymax) < 1e-5 and b[1] < ymax and key((0, b[1])) == key((0, c[1])):
            result["camera"] = {"anchor": ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2),
                                "width_mm": abs(b[0] - c[0]), "height_mm": ymax - b[1]}
    return result


def callouts(footprints, cutouts):
    # x/y positions below are caption positions on the page, never component positions.
    # The electrical/connector descriptions reflect the Rev B interface contract.
    items = [
        ("J1", "40-pin Pi header", "J1 · UART · SPI · I²S · power", "Underside socket · manual fit", "host", "top", 335, 125),
        ("J5", "Face OLED", "J5 · 7-pin JST GH · SPI0", "Top entry · switched 3.3 V", "host", "top", 665, 125),
        ("J6", "Status OLED", "J6 · 7-pin JST GH · SPI0", "Top entry · switched 3.3 V", "host", "top", 885, 125),
        ("J7", "USB-C service", "J7 · USB 2.0 Full Speed", "Data only · board power required", "host", "left", 30, 293),
        ("U10", "RP2354A MCU", "U10 · actuator controller", "Pi UART + two local I²C buses", "control", "left", 30, 385),
        ("U11", "Leg PWM controller", "U11 · PCA9685 · I²C0", "12 leg channels", "control", "left", 30, 585),
        ("U12", "Expression PWM", "U12 · PCA9685 · I²C1", "Head / neck, ears and tail", "control", "left", 30, 680),
        ("J8", "Programming / debug", "J8 · 3-pin JST GH · SWD", "SWCLK · GND · SWDIO", "host", "left", 30, 770),
        ("J11", "Battery sense", "J11 · 3-pin JST GH", "External shunt · Kelvin sensing", "sensor", "right", 1080, 260),
        ("U13", "BNO085 IMU", "U13 · dedicated Pi SPI5", "Interrupt + reset + wake", "sensor", "right", 1080, 350),
        ("U1", "Onboard 5.1 V buck", "U1 · TPS56838", "Battery → Pi + board supplies", "power", "right", 1080, 440),
        ("U4", "Battery monitor", "U4 · INA229 · MCU SPI", "Current / voltage / energy", "sensor", "right", 1080, 530),
        ("U5", "I²S audio amplifier", "U5 · MAX98357A", "Direct Pi I²S input", "audio", "right", 1080, 620),
        ("J12", "Speaker output", "J12 · 2-pin JST PH", "SPK+ / SPK− · neither is GND", "audio", "right", 1080, 710),
        ("J10", "Battery input", "J10 · 2-pin JST VH", "3S / “12 V” · + and GND", "power", "right", 1080, 800),
        ("J2", "Front legs", "J2 · 6 PWM signals", "Signal only · JST GH", "control", "bottom", 325, 875),
        ("J3", "Head / neck / ears", "J3 · 4 PWM signals", "Signal only · JST GH", "control", "bottom", 510, 875),
        ("J4", "Rear legs + tail", "J4 · 7 PWM signals", "Signal only · JST GH", "control", "bottom", 700, 875),
    ]
    output = []
    for ref, title, line2, line3, color, side, x, y in items:
        if ref not in footprints:
            raise ValueError(f"Required Rev B reference missing: {ref}")
        output.append(dict(ref=ref, title=title, line2=line2, line3=line3, color=color,
                           side=side, x=x, y=y, anchor=center(footprints[ref])))
    for name, title, side, x, y in [("pcie", "PCIe cable opening", "left", 30, 485),
                                   ("camera", "Camera cable opening", "bottom", 905, 875)]:
        notch = cutouts.get(name)
        if notch is None:
            raise ValueError(f"Expected {name} notch was not found in Edge.Cuts")
        output.append(dict(ref=name, title=title,
                           line2=f'{notch["width_mm"]:g} × {notch["height_mm"]:g} mm cutout',
                           line3="Native Pi port · verify cable fit", color="mechanical", side=side,
                           x=x, y=y, anchor=notch["anchor"]))
    return output


def draw_callout_leaders(drawing, labels, board_w, board_h):
    for item in labels:
        ax, ay = drawing.xy(item["anchor"])
        x, y, side = item["x"], item["y"], item["side"]
        if side == "left":
            pts = [(ax, ay), (BOARD_X - 18, ay), (BOARD_X - 32, y - 5), (244, y - 5)]
        elif side == "right":
            pts = [(ax, ay), (BOARD_X + board_w + 17, ay),
                   (BOARD_X + board_w + 31, y - 5), (x - 12, y - 5)]
        elif side == "top":
            pts = [(ax, ay), (ax, BOARD_Y - 20), (x + 75, BOARD_Y - 48), (x + 75, y + 50)]
        else:
            pts = [(ax, ay), (ax, BOARD_Y + board_h + 18),
                   (x + 35, BOARD_Y + board_h + 38), (x + 35, y - 18)]
        drawing.path(pts, stroke=COLORS[item["color"]], width=1.1, opacity=0.74, board=False)


def draw_callout_captions(drawing, labels):
    for item in labels:
        color = COLORS[item["color"]]
        x, y = item["x"], item["y"]
        drawing.circle(item["anchor"], 3.3, COLORS["paper"], color, 1.2)
        drawing.path([(x, y + 8), (x + 34, y + 8)], stroke=color, width=2.7, board=False)
        drawing.text(x, y, item["title"], 16.5, color=color, weight=700)
        drawing.text(x, y + 29, item["line2"], 12.1, weight=600)
        drawing.text(x, y + 47, item["line3"], 11.5, color=COLORS["muted"])


def draw_footprints(drawing, footprints):
    # Draw exact component outlines before copper pads. Bottom-side Fab is ghosted.
    for ref, fp in sorted(footprints.items()):
        back = fp.GetLayer() == pcbnew.B_Cu
        paths = fab_paths(fp, back=back)
        loops = [p for p in join_paths(paths) if key(p[0]) == key(p[-1])]
        if loops and not back and not ref.startswith(("H", "TP")):
            outer = max(loops, key=area)
            fill = COLORS["connector"] if ref.startswith("J") else COLORS["body"]
            drawing.path(outer, fill=fill, close=True)
        for pts in paths:
            drawing.path(pts, stroke=COLORS["fab"] if not ref.startswith("J") else "#82968c",
                         width=0.85, dash="5 3" if back else None, opacity=0.85)
    # Actual copper pad polygons, including pad rotation and custom pad geometry.
    for ref, fp in sorted(footprints.items()):
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            if not pad.IsOnLayer(pcbnew.F_Cu):
                continue
            polyset = pad.GetEffectivePolygon(pcbnew.F_Cu)
            for i in range(polyset.OutlineCount()):
                drawing.path(polygon_points(polyset.COutline(i)), fill=COLORS["pad"], close=True)
    # Drill holes are shown at their actual sizes and orientations.
    for ref, fp in sorted(footprints.items()):
        for pad in fp.Pads():
            drill = pad.GetDrillSize()
            if drill.x <= 0:
                continue
            x, y = drawing.xy(point(pad.GetPosition()))
            w, h = mm(drill.x) * SCALE, mm(drill.y) * SCALE
            drawing.parts.append(f'<rect x="{x-w/2:.3f}" y="{y-h/2:.3f}" width="{w:.3f}" '
                                 f'height="{h:.3f}" rx="{min(w,h)/2:.3f}" fill="{COLORS["paper"]}" '
                                 f'transform="rotate({-pad.GetOrientationDegrees():.3f} {x:.3f} {y:.3f})"/>')
    # Existing silkscreen geometry, without dense reference/value text.
    for ref, fp in sorted(footprints.items()):
        for graphic in fp.GraphicalItems():
            if isinstance(graphic, pcbnew.PCB_SHAPE) and graphic.GetLayer() == pcbnew.F_SilkS:
                for pts in shape_paths(graphic):
                    drawing.path(pts, stroke=COLORS["silk"], width=max(0.55, mm(graphic.GetWidth())*SCALE), opacity=0.80)
    # Small connector pad numbers keep the real pin orientation visible.
    numbered = {"J2", "J3", "J4", "J5", "J6", "J8", "J10", "J11", "J12"}
    for ref in numbered | {"J1"}:
        fp = footprints.get(ref)
        if fp is None:
            continue
        for pad in fp.Pads():
            number = pad.GetNumber()
            if not number.isdigit() or (ref == "J1" and number not in {"1", "2", "39", "40"}):
                continue
            x, y = drawing.xy(point(pad.GetPosition()))
            drawing.text(x, y + 2.6, number, 7.5, color="#082b2e", weight=700, anchor="middle")


def dimension(drawing, a, b, label, vertical=False):
    drawing.path([a, b], stroke="#8c9ea5", width=0.8, board=False)
    if vertical:
        for x, y in (a, b):
            drawing.path([(x - 5, y), (x + 5, y)], stroke="#8c9ea5", width=1, board=False)
        drawing.text(a[0] - 7, (a[1] + b[1]) / 2, label, 11, color=COLORS["muted"], anchor="middle", rotate=-90)
    else:
        for x, y in (a, b):
            drawing.path([(x, y - 5), (x, y + 5)], stroke="#8c9ea5", width=1, board=False)
        drawing.text((a[0] + b[0]) / 2, a[1] - 8, label, 11, color=COLORS["muted"], anchor="middle")


def render(board_path, output_stem, png=False, rasterizer="python", png_scale=1.8):
    raw = board_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    # Parse the exact bytes we hashed, even if a concurrent layout build replaces
    # the live file during rendering. All footprints are embedded in the PCB.
    with tempfile.TemporaryDirectory(prefix="robot-hat-preview-") as directory:
        snapshot = Path(directory) / board_path.name
        snapshot.write_bytes(raw)
        board = pcbnew.LoadBoard(str(snapshot))
    outlines = join_paths([p for item in board.GetDrawings()
                          if isinstance(item, pcbnew.PCB_SHAPE) and item.GetLayer() == pcbnew.Edge_Cuts
                          for p in shape_paths(item)])
    if not outlines or any(key(p[0]) != key(p[-1]) for p in outlines):
        raise ValueError("Edge.Cuts is not a closed outline")
    outer = max(outlines, key=area)
    xmin, xmax = min(p[0] for p in outer), max(p[0] for p in outer)
    ymin, ymax = min(p[1] for p in outer), max(p[1] for p in outer)
    width, height = xmax - xmin, ymax - ymin
    if abs(width - 75) > 0.1 or abs(height - 56.5) > 0.1:
        raise ValueError(f"Caption layout expects 75 × 56.5 mm Rev B, found {width} × {height}")
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    cuts = notches(outer, xmin, ymin, xmax, ymax)
    labels = callouts(footprints, cuts)
    d = Drawing(xmin, ymin)
    d.parts.append(f'<rect width="{PAGE_W}" height="{PAGE_H}" fill="{COLORS["paper"]}"/>')
    d.text(30, 49, "ROBOT CONTROLLER", 29, weight=700)
    d.text(30, 80, "REV B  /  ACTUAL PCB PLACEMENT", 16, color=COLORS["muted"], weight=500)
    d.text(1330, 45, "TOP VIEW · 4 LAYERS", 15, weight=700, anchor="end")
    d.text(1330, 72, "75 × 56.5 mm · custom HAT-style width", 13, color=COLORS["muted"], anchor="end")
    d.path([(30, 98), (1330, 98)], stroke="#d4dfe2", width=1, board=False)
    d.path(outer, fill=COLORS["board"], stroke=COLORS["board_edge"], width=1.8, close=True)
    for hole in outlines:
        if hole is not outer:
            d.path(hole, fill=COLORS["paper"], close=True)
    draw_callout_leaders(d, labels, width*SCALE, height*SCALE)
    draw_footprints(d, footprints)
    dimension(d, (BOARD_X, BOARD_Y-20), (BOARD_X+width*SCALE, BOARD_Y-20), f"{width:g} mm")
    dimension(d, (BOARD_X-16, BOARD_Y), (BOARD_X-16, BOARD_Y+height*SCALE), f"{height:g} mm", True)
    draw_callout_captions(d, labels)
    d.path([(30, 965), (1330, 965)], stroke="#d4dfe2", width=1, board=False)
    legend = [(35, COLORS["pad"], "Actual copper pads"), (280, COLORS["fab"], "Fab component outlines"),
              (570, COLORS["host"], "Connector / interface"), (860, COLORS["mechanical"], "Cable opening")]
    for x, color, label in legend:
        d.circle((x+6, 990), 5, color, board=False)
        d.text(x+22, 995, label, 12, color=COLORS["muted"])
    d.text(30, 1027, "Placement geometry is read from KiCad. Routing and planes are omitted for legibility; underside J1 is ghosted.", 12, color=COLORS["muted"])
    d.text(30, 1048, "Mechanical fit and electrical operation still require validation on the assembled prototype.", 12, color=COLORS["muted"])
    d.text(30, 1075, f"Source: {board_path.name}   ·   SHA-256 {digest[:16]}   ·   KiCad {pcbnew.GetBuildVersion()}", 10.5, color="#798b94")
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}" height="{PAGE_H}" viewBox="0 0 {PAGE_W} {PAGE_H}" '
           'font-family="DejaVu Sans, Arial, sans-serif">\n'
           '<title>Robot Controller Rev B — actual KiCad PCB placement</title>\n'
           '<desc>Top view from editable CAD geometry, with external connector and major component callouts. '
           'Copper routing and planes are hidden for readability.</desc>\n'
           + "\n".join(d.parts) + "\n</svg>\n")
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    svg_path = output_stem.with_suffix(".svg")
    svg_path.write_text(svg)
    manifest = {
        "source_file": board_path.name, "source_sha256": digest, "kicad_version": pcbnew.GetBuildVersion(),
        "board_bounds_mm": {"xmin": xmin, "ymin": ymin, "xmax": xmax, "ymax": ymax,
                            "width": width, "height": height},
        "cutouts": cuts, "footprint_count": len(footprints),
        "geometry": "Edge.Cuts outline; effective top-copper pad polygons; actual drills; F.Fab component geometry; B.Fab ghosted",
        "omitted": ["copper routing", "copper zones", "dense reference and value text"],
        "callouts": [{"reference": x["ref"], "anchor_mm": x["anchor"], "label": x["title"]} for x in labels],
        "footprints": [{"reference": ref, "value": fp.GetValue(), "position_mm": point(fp.GetPosition()),
                        "rotation_degrees": fp.GetOrientationDegrees(), "layer": fp.GetLayerName()}
                       for ref, fp in sorted(footprints.items())],
    }
    output_stem.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n")
    if png:
        png_path = output_stem.with_suffix(".png")
        try:
            import cairosvg
            cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), scale=png_scale)
        except ImportError:
            python = shutil.which(rasterizer) or rasterizer
            subprocess.run([python, "-c", "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2],scale=float(sys.argv[3]))",
                            str(svg_path), str(png_path), str(png_scale)], check=True)
    print(json.dumps({"svg": str(svg_path), "png": str(output_stem.with_suffix('.png')) if png else None,
                      "size_mm": [width, height], "footprints": len(footprints), "sha256": digest}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("board", type=Path, help="Input .kicad_pcb; read only")
    parser.add_argument("--out", required=True, type=Path, help="Output stem, without extension")
    parser.add_argument("--png", action="store_true", help="Also rasterize the SVG with CairoSVG")
    parser.add_argument("--rasterizer", default="python", help="Fallback Python interpreter with CairoSVG")
    parser.add_argument("--png-scale", type=float, default=1.8)
    args = parser.parse_args()
    render(args.board.resolve(), args.out.resolve(), args.png, args.rasterizer, args.png_scale)


if __name__ == "__main__":
    main()
