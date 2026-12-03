import json, sys, re, time
import cadquery as cq
from ezdxf.enums import TextEntityAlignment
import desenho_cad as dc
from modelo2 import modelo2, num, QUAD

ROT_PERFIL = {'sextavado-int': 'Sextavado', 'estriado-int': 'Estriado', 'quadrado-int': 'Quadrado', 'hexalobular-int': 'Hexalobular interno',
              'hexalobular': 'Hexalobular', 'allen': 'Allen', 'allen-abaulado': 'Allen abaulado', 'phillips': 'Phillips', 'fenda': 'Fenda',
              'xzn': 'XZN', 'ribe': 'Ribe', 'hitorque': 'Hi-Torque', 'prisioneiro': 'Prisioneiro', 'quadrado-ext': 'Quadrado', 'hexalobular-furo': 'Hexalobular c/ furo'}


def carimbo2(msp, fam):
    x0, y0, w, h = dc.SHEET_W - 10 - 175, 10, 175, 34
    msp.add_lwpolyline([(10, 10), (dc.SHEET_W - 10, 10), (dc.SHEET_W - 10, dc.SHEET_H - 10), (10, dc.SHEET_H - 10)], close=True, dxfattribs={'layer': 'CARIMBO'})
    msp.add_lwpolyline([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)], close=True, dxfattribs={'layer': 'CARIMBO'})
    for yy in (y0 + 10, y0 + 22):
        msp.add_line((x0, yy), (x0 + w, yy), dxfattribs={'layer': 'CARIMBO'})
    msp.add_line((x0 + 62, y0), (x0 + 62, y0 + 22), dxfattribs={'layer': 'CARIMBO'})
    msp.add_line((x0 + 120, y0), (x0 + 120, y0 + 22), dxfattribs={'layer': 'CARIMBO'})
    T = dc.texto
    T(msp, 'GRUPO FEROMAX', x0 + 3, y0 + 26.5, 4.2)
    T(msp, fam['nome'].upper(), x0 + 3, y0 + 23.3, 2.2)
    T(msp, 'REFERÊNCIA', x0 + 3, y0 + 18.5, 1.6); T(msp, '#REF#', x0 + 3, y0 + 13, 4.0)
    T(msp, 'MEDIDA', x0 + 65, y0 + 18.5, 1.6); T(msp, '#ROT#', x0 + 65, y0 + 13, 3.0)
    T(msp, 'COMPRIMENTO', x0 + 123, y0 + 18.5, 1.6); T(msp, '#L# mm', x0 + 123, y0 + 13, 3.0)
    T(msp, 'Unidade: mm   ·   Escala: sem escala', x0 + 3, y0 + 4, 2.0)
    T(msp, 'Encaixe: #ENC#', x0 + 65, y0 + 4, 2.0)
    T(msp, 'Peso: #PESO# kg', x0 + 123, y0 + 4, 2.0)
    T(msp, 'Forma conforme normas usuais (DIN 3129 / ISO); cotas conforme Catálogo Feromax.', 12, 12.5, 1.8)


def desenhar2(fam, r, out):
    solid, info = modelo2(fam, r)
    cols = fam['cols'].split()
    bb = solid.val().BoundingBox()
    L = bb.xlen
    dmax = max(bb.ylen, bb.zlen)
    chave = info.get('chave')
    fam_d = dict(fam, dupla=False, tipo='ponteira')
    rr = dict(r, L=L, larg=1, tam='')
    shown, brk = (solid, None) if chave else dc.interromper(solid, L, dmax, dict(fam_d, perfil='x'), dict(rr, dPonta=None))
    shape = cq.Compound.makeCompound([v for v in shown.vals()]).wrapped
    full = solid.val().wrapped
    lat = dc.hlr(shape, (0, -1, 0), (1, 0, 0))
    if chave:
        dd = info.get('d') or 8
        if chave == 'L':
            tip = solid.intersect(cq.Workplane('XY').box(dd * 4, dd * 4, dd * 3, centered=(True, True, False)).translate((info['L2'], 0, info['L1'] - dd * 3)))
            pt = dc.hlr(tip.val().wrapped, (0, 0, 1), (1, 0, 0))
            ca = solid.intersect(cq.Workplane('XY').box(dd * 2, dd * 4, dd * 4).translate((-dd * 0.1 + dd, 0, 0)))
            en = dc.hlr(ca.val().wrapped, (-1, 0, 0), (0, -1, 0))
        else:
            tip = solid.intersect(cq.Workplane('XY').box(30, 60, 60).translate((bb.xmax - 15, 0, 0)))
            pt = dc.hlr(tip.val().wrapped, (1, 0, 0), (0, 1, 0))
            en = dc.hlr(full, (-1, 0, 0), (0, -1, 0))
    else:
        pt = dc.hlr(full, (1, 0, 0), (0, 1, 0))
        en = dc.hlr(full, (-1, 0, 0), (0, -1, 0))
    iso = dc.hlr(full, (1, -1.4, 0.9), (1, 0.714, 0))
    Lv = dc.fx(L, brk)
    zmin, zmax = bb.zmin, bb.zmax
    alt = zmax - zmin
    k = min(205.0 / Lv, (60.0 if chave else 34.0) / max(alt, 1), 12)
    doc = dc.novo_doc()
    msp = doc.modelspace()
    ox, oy = 30, 128
    if chave:
        oy = min(185 - zmax * k, max(100 - zmin * k, 100))
    dc.add_view(msp, lat, ox, oy, k)
    if not chave:
        msp.add_line((ox - 4, oy), (ox + Lv * k + 4, oy), dxfattribs={'layer': 'CENTRO'})
    if brk:
        xa = ox + brk[0] * k
        for xx in (xa, xa + brk[2] * k):
            hh = dmax / 2 * k + 1.5
            msp.add_spline([(xx, oy - hh), (xx + 1.6, oy - hh / 2), (xx - 1.6, oy + hh / 2), (xx, oy + hh)], dxfattribs={'layer': 'QUEBRA'})
    top = oy + zmax * k
    bot = oy + zmin * k
    D = dc.dim_lin
    if chave == 'L':
        D(msp, (ox, bot), (ox + L * k, bot), (0, bot - 9), 0, k, text='#L2#')
        D(msp, (ox + L * k, oy), (ox + L * k, top), (ox + L * k + 9, 0), 90, k, text='#L1#')
    elif chave == 'T':
        D(msp, (ox, bot), (ox + L * k, bot), (0, bot - 9), 0, k, text='#L2#')
        D(msp, (ox + 0.01, oy - info['L1'] / 2 * k), (ox + 0.01, oy + info['L1'] / 2 * k), (ox - 9, 0), 90, k, text='#L1#')
    else:
        D(msp, (ox, bot), (ox + Lv * k, bot), (0, bot - 9), 0, k, text='#L#')
    # diâmetros do catálogo
    usados = set()
    for c in info.get('cotas', []):
        _, _, a, b, d, key = c
        if not key or key not in cols or key in usados:
            continue
        usados.add(key)
        xm = ox + dc.fx(min(b - 1, a + (b - a) * 0.5), brk) * k
        D(msp, (xm, oy - d / 2 * k), (xm, oy + d / 2 * k), (xm + 0.01, 0), 90, k, text='%%c#' + key + '#')
    if 'P' in cols and info.get('P'):
        P = info['P']
        D(msp, (ox + dc.fx(L - P, brk) * k, top), (ox + dc.fx(L, brk) * k, top), (0, top + 7), 0, k, text='#P#')
    if 'F' in cols and info.get('F'):
        F = info['F']
        D(msp, (ox + dc.fx(L - F, brk) * k, top), (ox + dc.fx(L, brk) * k, top), (0, top + 15), 0, k, text='#F#')
    if not chave:
        dc.chamada(msp, ox + Lv * k - 0.6, oy + min(alt / 4 * k, 2), ox + Lv * k + 6, top + 6, '#ROT#')
    # vistas
    if chave:
        b0 = dc.bbox(pt); b1 = dc.bbox(en)
        vmax = max(b0[2] - b0[0], b0[3] - b0[1], b1[2] - b1[0], b1[3] - b1[1], 1)
        dmax = vmax
    k2 = min(26.0 / dmax, 9)
    cy = 62; cx1, cx2 = 40, 96
    if chave:
        c0 = ((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2); c1 = ((b1[0] + b1[2]) / 2, (b1[1] + b1[3]) / 2)
    else:
        c0 = c1 = (0, 0)
    dc.add_view(msp, pt, cx1 - c0[0] * k2, cy - c0[1] * k2, k2)
    if not chave or chave == 'L':
        dc.add_view(msp, en, cx2 - c1[0] * k2, cy - c1[1] * k2, k2)
    for cx in ((cx1,) if chave == 'T' else (cx1, cx2)):
        msp.add_line((cx - dmax / 2 * k2 - 3, cy), (cx + dmax / 2 * k2 + 3, cy), dxfattribs={'layer': 'CENTRO'})
        msp.add_line((cx, cy - dmax / 2 * k2 - 3), (cx, cy + dmax / 2 * k2 + 3), dxfattribs={'layer': 'CENTRO'})
    dc.texto(msp, 'VISTA DA PONTA CURTA' if chave == 'L' else 'VISTA DA PONTA', cx1, cy + dmax / 2 * k2 + 7, 2.2, TextEntityAlignment.CENTER)
    if chave != 'T':
        dc.texto(msp, 'VISTA DA PONTA LONGA' if chave == 'L' else 'VISTA DO ENCAIXE', cx2, cy + dmax / 2 * k2 + 7, 2.2, TextEntityAlignment.CENTER)
    dc.texto(msp, 'VISTA LATERAL', ox, 186, 2.6)
    ybot = cy - dmax / 2 * k2
    if 'A' in cols and r.get('A'):
        a = num(r['A'])
        D(msp, (cx1 - a / 2 * k2, cy), (cx1 + a / 2 * k2, cy), (0, ybot - 6), 0, k2, text='%%c#A#')
    elif 'larg' in cols and not chave:
        lg = num(r.get('larg'), 6)
        D(msp, (cx1 - lg / 2 * k2, cy), (cx1 + lg / 2 * k2, cy), (0, ybot - 6), 0, k2, text='#LARG# x #ESP#')
    if info.get('qf'):
        q = info['qf']
        D(msp, (cx2 + 0.01, cy - q / 2 * k2), (cx2 + 0.01, cy + q / 2 * k2), (cx2 + dmax / 2 * k2 + 5, 0), 90, k2, text='#QF#')
    elif fam.get('encaixe') == 'sext-1/4' or fam['tipo'] == 'canhao':
        D(msp, (cx2 + 0.01, cy - 6.35 / 2 * k2), (cx2 + 0.01, cy + 6.35 / 2 * k2), (cx2 + dmax / 2 * k2 + 5, 0), 90, k2, text='6,35')
    if info.get('qm'):
        q = info['qm']
        D(msp, (cx1 + 0.01, cy - q / 2 * k2), (cx1 + 0.01, cy + q / 2 * k2), (cx1 + dmax / 2 * k2 + 5, 0), 90, k2, text='#QM#')
    # perspectiva
    bx0, by0, bx1, by1 = dc.bbox(iso)
    ki = min(80.0 / (bx1 - bx0), 34.0 / (by1 - by0))
    dc.add_view(msp, {'vis': iso['vis'], 'hid': []}, 205 - (bx0 + bx1) / 2 * ki, 72 - (by0 + by1) / 2 * ki, ki)
    dc.texto(msp, 'PERSPECTIVA', 205, 72 + (by1 - by0) / 2 * ki + 5, 2.2, TextEntityAlignment.CENTER)
    carimbo2(msp, fam)
    doc.saveas(out)


def representante(fam):
    rows = [r for r in fam['rows'] if r.get('L') and r.get('L') != '—']
    if not rows: rows = fam['rows']
    def ok(r):
        return all(r.get(c) not in (None, '—', '') for c in ('D', 'D1', 'D2', 'P') if c in fam['cols'].split())
    met = []
    for r in rows:
        if '/' in str(r.get('med', '')): break
        met.append(r)
    cand = [r for r in (met or rows) if ok(r)] or met or rows
    return cand[len(cand) // 2]


if __name__ == '__main__':
    F = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    only = sys.argv[3:]
    reps = {}
    for fam in F:
        if not fam['rows'] or (only and fam['id'] not in only):
            continue
        r = representante(fam)
        t = time.time()
        try:
            desenhar2(fam, r, out + '/' + fam['id'] + '.dxf')
            reps[fam['id']] = r['ref']
            print('ok', fam['id'], r['ref'], round(time.time() - t, 1), flush=True)
        except Exception as e:
            import traceback
            print('ERRO', fam['id'], r['ref'], repr(e)[:160], flush=True)
    json.dump(reps, open(out + '/_rep2.json', 'w'), ensure_ascii=False)
