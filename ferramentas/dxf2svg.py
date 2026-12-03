"""Converte os DXF-modelo em SVG leve, mantendo os textos como <text> (com os campos #CHAVE#)."""
import sys, glob, os, math, html
import ezdxf

W, H = 297.0, 210.0
STY = {
    'VISIVEL': ('#14202B', 0.35, None),
    'OCULTA': ('#7A8794', 0.18, '1.4 0.8'),
    'CENTRO': ('#D0453A', 0.13, '5 1 0.6 1'),
    'COTAS': ('#0057FF', 0.16, None),
    'CARIMBO': ('#14202B', 0.3, None),
    'QUEBRA': ('#14202B', 0.22, None),
    'TEXTO': ('#14202B', 0.2, None),
}


def P(x, y):
    return '%.2f,%.2f' % (x, H - y)


def fmt(v):
    return ('%.2f' % v).rstrip('0').rstrip('.')


def path_for(e):
    t = e.dxftype()
    if t == 'LINE':
        return 'M' + P(e.dxf.start.x, e.dxf.start.y) + 'L' + P(e.dxf.end.x, e.dxf.end.y)
    if t == 'LWPOLYLINE':
        pts = list(e.get_points('xy'))
        s = 'M' + P(*pts[0]) + 'L' + ' '.join(P(*p) for p in pts[1:])
        return s + ('Z' if e.closed else '')
    if t in ('SPLINE', 'ARC'):
        pts = list(e.flattening(0.05))
        return 'M' + P(pts[0].x, pts[0].y) + 'L' + ' '.join(P(p.x, p.y) for p in pts[1:])
    return None


def text_el(s, x, y, h, rot=0.0, anchor='start', vshift=0.0, color='#14202B', bold=False):
    s = s.replace('%%c', 'ø').replace('%%C', 'ø').replace('\\P', ' ')
    fs = h * 1.42
    # deslocamento vertical (em coordenadas do texto) aplicado antes da rotação
    attrs = 'x="%s" y="%s" font-size="%s" text-anchor="%s" fill="%s"' % (fmt(x), fmt(H - y), fmt(fs), anchor, color)
    tr = ''
    if rot:
        tr = ' transform="rotate(%s %s %s)"' % (fmt(-rot), fmt(x), fmt(H - y))
    dy = ' dy="%s"' % fmt(vshift * h) if vshift else ''
    return '<text %s%s%s%s>%s</text>' % (attrs, dy, tr, ' font-weight="bold"' if bold else '', html.escape(s))


ANCH = {1: ('start', 1.0), 2: ('middle', 1.0), 3: ('end', 1.0), 4: ('start', 0.5), 5: ('middle', 0.5), 6: ('end', 0.5),
        7: ('start', 0.0), 8: ('middle', 0.0), 9: ('end', 0.0)}


def converter(fn, out):
    doc = ezdxf.readfile(fn)
    msp = doc.modelspace()
    groups = {}
    texts = []
    fills = []

    def handle(e, layer=None):
        layer = layer or e.dxf.layer
        t = e.dxftype()
        if t in ('LINE', 'LWPOLYLINE', 'SPLINE', 'ARC'):
            d = path_for(e)
            if d:
                groups.setdefault(layer, []).append(d)
        elif t == 'CIRCLE':
            c, r = e.dxf.center, e.dxf.radius
            groups.setdefault(layer, []).append('M%sa%s,%s 0 1,0 %s,0a%s,%s 0 1,0 %s,0' % (
                P(c.x - r, c.y), fmt(r), fmt(r), fmt(2 * r), fmt(r), fmt(r), fmt(-2 * r)))
        elif t == 'SOLID':
            pts = [e.dxf.vtx0, e.dxf.vtx1, e.dxf.vtx3, e.dxf.vtx2]
            fills.append('M' + 'L'.join(P(p.x, p.y) for p in pts) + 'Z')
        elif t == 'TEXT':
            pl = e.get_placement()
            align, pt = pl[0], pl[1]
            name = align.name
            anchor = 'middle' if 'CENTER' in name or 'MIDDLE' == name else ('end' if 'RIGHT' in name else 'start')
            color = STY['COTAS'][0] if layer == 'COTAS' else '#14202B'
            texts.append(text_el(e.dxf.text, pt.x, pt.y, e.dxf.height, e.dxf.rotation, anchor, 0, color))
        elif t == 'MTEXT':
            anchor, frac = ANCH.get(e.dxf.attachment_point, ('middle', 0.5))
            ins = e.dxf.insert
            rot = e.dxf.get('rotation', 0.0)
            if e.dxf.hasattr('text_direction'):
                v = e.dxf.text_direction
                rot = math.degrees(math.atan2(v.y, v.x))
            raw = e.text
            txt = e.plain_text()
            if '%%c' in raw.lower() and 'ø' not in txt.lower() and '%%c' not in txt.lower():
                txt = 'ø' + txt
            texts.append(text_el(txt, ins.x, ins.y, e.dxf.char_height, rot, anchor, frac * 0.72 * 1.42, STY['COTAS'][0]))
        elif t in ('DIMENSION', 'INSERT'):
            for ve in e.virtual_entities():
                handle(ve, 'COTAS' if t == 'DIMENSION' or layer == 'COTAS' else layer)
        elif t in ('HATCH',):
            for p in e.paths.rendering_paths(e.dxf.hatch_style) if False else []:
                pass

    for e in msp:
        handle(e)

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="297mm" height="210mm" font-family="helvetica, Arial, sans-serif">' % (fmt(W), fmt(H)),
             '<rect width="%s" height="%s" fill="#FFFFFF"/>' % (fmt(W), fmt(H))]
    for layer in ('CENTRO', 'OCULTA', 'CARIMBO', 'VISIVEL', 'QUEBRA', 'COTAS', 'TEXTO'):
        if layer not in groups:
            continue
        c, w, dash = STY[layer]
        parts.append('<path fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s d="%s"/>' % (
            c, w, (' stroke-dasharray="%s"' % dash) if dash else '', ''.join(groups[layer])))
    if fills:
        parts.append('<path fill="%s" stroke="none" d="%s"/>' % (STY['COTAS'][0], ''.join(fills)))
    parts += texts
    parts.append('</svg>')
    open(out, 'w').write('\n'.join(parts))


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for fn in sorted(glob.glob(src + '/*.dxf')):
        out = dst + '/' + os.path.basename(fn)[:-4] + '.svg'
        converter(fn, out)
        print(os.path.basename(out), os.path.getsize(out))
