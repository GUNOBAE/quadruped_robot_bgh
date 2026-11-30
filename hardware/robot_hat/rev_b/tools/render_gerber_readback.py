#!/usr/bin/env python3
"""Render exported Gerber/Excellon geometry without loading KiCad.

SVG uses standards-based luminance masks. PNG is independently composed from
monochrome layer rasters so CairoSVG's limited SVG filter/mask support cannot
silently discard Gerber clear-polarity geometry. Drill locations are intentionally
shown before filling; this is a fabrication-readback view, not a finish prediction.
"""
from pathlib import Path
import argparse, hashlib, html, io, json, warnings
from gerbonara import LayerStack
from gerbonara.utils import MM
import cairosvg
from PIL import Image, ImageChops, ImageDraw, ImageFont


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gerbers',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--board-reference',type=Path,help='Optional PCB file hash for provenance only; never used for rendering')
    ap.add_argument('--pixels-per-mm',type=int,default=30)
    args=ap.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always'); stack=LayerStack.open(args.gerbers)
    # These dimensions are checked by the independent readback gate. Extract
    # centerline endpoints rather than the outline's stroke-inclusive bounds.
    outline=stack.outline.instance
    xs=[];ys=[]
    for obj in outline.objects:
        obj=obj.converted(MM)
        for name in ['x1','x2']:
            if hasattr(obj,name):xs.append(getattr(obj,name))
        for name in ['y1','y2']:
            if hasattr(obj,name):ys.append(getattr(obj,name))
    xmin,xmax,ymin,ymax=min(xs),max(xs),min(ys),max(ys)
    width,height=xmax-xmin,ymax-ymin
    assert abs(xmin)<1e-6 and abs(ymin)<1e-6, 'This project renderer expects the board lower-left auxiliary origin.'
    scale=args.pixels_per_mm; size=(round(width*scale),round(height*scale))
    palette={'substrate':'#174832','covered_copper':'#327354','exposed_copper':'#d8b75d','silk':'#f6f6e8','drill':'#10191e'}
    outline_path=stack.outline_svg_d(unit=MM)
    metadata={'source':'Gerbonara parsed Gerber/Excellon only; no KiCad graphics used',
        'board_centerline_dimensions_mm':[width,height],'pixels_per_mm':scale,
        'raw_drills_shown_before_fill':True,'warnings':[str(x.message) for x in caught],
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.gerbers.iterdir()) if p.is_file()},'outputs':{}}
    if args.board_reference:
        metadata['canonical_board_sha256']=hashlib.sha256(args.board_reference.read_bytes()).hexdigest()
    font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(font_path,round(scale*1.15));small=ImageFont.truetype(font_path,round(scale*.72))
    def body(layer,fg='white',bg='black'):
        return ''.join(str(x) for x in layer.instance.svg_objects(svg_unit=MM,fg=fg,bg=bg))
    def raster(svg):
        data=cairosvg.svg2png(bytestring=svg.encode(),output_width=size[0],output_height=size[1])
        return Image.open(io.BytesIO(data)).convert('L')
    for side in ['top','bottom']:
        transform=f'translate({width if side=="bottom" else 0} {height}) scale({-1 if side=="bottom" else 1} -1)'
        layers={name:body(stack[(side,name)]) for name in ['copper','mask','silk']}
        layers['board']=f'<path d="{outline_path}" fill="white" fill-rule="evenodd"/>'
        layers['drill']=''.join(body(layer) for layer in stack.drill_layers)
        rasters={}
        for name,content in layers.items():
            svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" fill="black"/><g transform="{transform}">{content}</g></svg>'
            rasters[name]=raster(svg)
        board=rasters['board'];copper=ImageChops.multiply(board,rasters['copper']);exposed=ImageChops.multiply(copper,rasters['mask']);silk=ImageChops.multiply(board,rasters['silk']);drill=ImageChops.multiply(board,rasters['drill'])
        img=Image.new('RGB',size,'white')
        for color,mask in [(palette['substrate'],board),(palette['covered_copper'],copper),(palette['exposed_copper'],exposed),(palette['silk'],silk),(palette['drill'],drill)]:
            img.paste(Image.new('RGB',size,color),mask=mask)
        margin=round(scale*4);head=round(scale*8);foot=round(scale*10)
        canvas=Image.new('RGB',(size[0]+2*margin,size[1]+head+foot),'#f7f9fa');canvas.paste(img,(margin,head));draw=ImageDraw.Draw(canvas)
        draw.text((margin,round(scale*1.6)),f'{side.upper()} — GERBER + DRILL READBACK',font=font,fill='#17303a')
        y=head+size[1]+round(scale*1.5)
        draw.text((margin,y),f'{width:.2f} × {height:.2f} mm   |   4 copper layers   |   '+('Component side' if side=='top' else 'Underside, mirrored view'),font=small,fill='#29434e')
        draw.text((margin,y+round(scale*1.5)),'Raw drill locations shown before filling; electrical vias are specified epoxy-filled and copper-capped.',font=small,fill='#475d66')
        png=args.out/f'gerber_{side}.png';canvas.save(png)
        # Standards-compliant SVG, with the same layer semantics as the PNG.
        definitions=[]
        for name in ['board','copper','mask','silk','drill']:
            definitions.append(f'<mask id="{name}" maskUnits="userSpaceOnUse" x="0" y="0" width="{width}" height="{height}" style="mask-type:luminance"><rect width="{width}" height="{height}" fill="black"/>{layers[name]}</mask>')
        rect=lambda color,mask: f'<rect width="{width}" height="{height}" fill="{color}" mask="url(#{mask})"/>'
        drawing=rect(palette['substrate'],'board')
        drawing+=f'<g mask="url(#board)">{rect(palette["covered_copper"],"copper")}<g mask="url(#copper)">{rect(palette["exposed_copper"],"mask")}</g>{rect(palette["silk"],"silk")}{rect(palette["drill"],"drill")}</g>'
        pagew,pageh=width+8,height+18
        svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{pagew}mm" height="{pageh}mm" viewBox="0 0 {pagew} {pageh}">
<title>{side.capitalize()} Gerber and Excellon readback</title><desc>Actual fabrication-file geometry. All drill operations are shown before electrical via filling. Bottom view is mirrored.</desc>
<defs>{''.join(definitions)}</defs><rect width="{pagew}" height="{pageh}" fill="#f7f9fa"/>
<text x="4" y="3.3" font-family="DejaVu Sans,sans-serif" font-size="1.15" fill="#17303a">{side.upper()} — GERBER + DRILL READBACK</text>
<g transform="translate(4 8)"><rect width="{width}" height="{height}" fill="white"/><g transform="{transform}">{drawing}</g></g>
<text x="4" y="{height+10.3}" font-family="DejaVu Sans,sans-serif" font-size=".72" fill="#29434e">{width:.2f} × {height:.2f} mm | 4 copper layers | {'Component side' if side=='top' else 'Underside, mirrored view'}</text>
<text x="4" y="{height+11.8}" font-family="DejaVu Sans,sans-serif" font-size=".72" fill="#475d66">Raw drills shown before filling; electrical vias are specified epoxy-filled and copper-capped.</text></svg>'''
        svg_path=args.out/f'gerber_{side}.svg';svg_path.write_text(svg)
        metadata['outputs'][side]={'png':png.name,'svg':svg_path.name,'png_pixels':list(canvas.size),'view':'top' if side=='top' else 'bottom mirrored'}
        if side=='top':
            panels=[('MCU land / nine thermal holes',(20.5,19.5,27.5,26.5)),('Buck controller / input loop',(53.5,19.5,60.5,26.5)),('USB-C pads / shell slots',(2.5,7.0,9.5,18.0)),('Audio pads / camera notch',(57.5,40.0,64.5,47.0))]
            zoom=Image.new('RGB',(1500,1700),'#f7f9fa');zd=ImageDraw.Draw(zoom);zfont=ImageFont.truetype(font_path,22)
            for index,(label,(x1,y1,x2,y2)) in enumerate(panels):
                crop=img.crop(tuple(round(v*scale) for v in [x1,y1,x2,y2]));zoom_scale=min(700/crop.width,730/crop.height);crop=crop.resize((round(crop.width*zoom_scale),round(crop.height*zoom_scale)),Image.Resampling.LANCZOS)
                col=index%2;row=index//2;xx=25+col*750;yy=55+row*830
                zd.text((xx,yy-35),label,font=zfont,fill='#17303a');zoom.paste(crop,(xx,yy))
            zoom.save(args.out/'gerber_detail_qa.png')
    (args.out/'gerber_preview_manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps({'dimensions_mm':[width,height],'outputs':metadata['outputs']},indent=2))


if __name__=='__main__':main()
