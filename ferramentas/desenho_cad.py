"""Gera o desenho técnico (DXF) de cada ponta a partir do modelo 3D:
projeções com remoção de linhas ocultas (HLR), cotas DIMENSION reais e carimbo."""
import math, json, sys, datetime
import cadquery as cq
import ezdxf
from ezdxf.enums import TextEntityAlignment
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from modelo import modelo, comprimento_ponta, HEX_S, enc_de

SHEET_W, SHEET_H = 297.0, 210.0  # A4 paisagem
DEFL = 0.02


def br(v, d=None):
    if d is None:
        s = ('%.2f' % v).rstrip('0').rstrip('.')
    else:
        s = '%.*f' % (d, v)
    return s.replace('.', ',')


# ------------------------------------------------------------ HLR
def hlr(shape, direction, xdir):
    algo = HLRBRep_Algo()
    algo.Add(shape)
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*direction), gp_Dir(*xdir))
    algo.Projector(HLRAlgo_Projector(ax))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    out = {'vis': [], 'hid': []}
    def safe(fn):
        try:
            return fn()
        except Exception:
            return None
    for key, comps in (('vis', [safe(h.VCompound), safe(h.OutLineVCompound), safe(h.Rg1LineVCompound)]),
                       ('hid', [safe(h.HCompound), safe(h.OutLineHCompound)])):
        for c in comps:
            if c is None or c.IsNull():
                continue
            ex = TopExp_Explorer(c, TopAbs_EDGE)
            while ex.More():
                e = TopoDS.Edge_s(ex.Current())
                ad = BRepAdaptor_Curve(e)
                disc = GCPnts_QuasiUniformDeflection(ad, DEFL)
                if disc.IsDone() and disc.NbPoints() > 1:
                    pts = []
                    for i in range(1, disc.NbPoints() + 1):
                        p = disc.Value(i)
                        pts.append((round(p.X(), 3), round(p.Y(), 3)))
                    out[key].append(pts)
                ex.Next()
    return out


def bbox(views):
    xs = [p[0] for k in ('vis',) for pl in views[k] for p in pl]
    ys = [p[1] for k in ('vis',) for pl in views[k] for p in pl]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------ interrupção de peças longas
def interromper(solid, L, dmax, fam, r):
    tl = comprimento_ponta(fam, r)
    if L / dmax <= 13 or fam.get('dupla'):
        return solid, None
    keep = dmax * 13
    a = keep * 0.5
    b = L - keep * 0.5
    big = dmax * 4
    left = solid.intersect(cq.Workplane('XY').box(a + 10, big, big).translate(((a - 10) / 2, 0, 0)))
    right = solid.intersect(cq.Workplane('XY').box(L - b + 10, big, big).translate((b + (L - b + 10) / 2 - 0, 0, 0)))
    gap = max(dmax * 0.9, 2.0)
    right = right.translate((-(b - a) + gap, 0, 0))
    return left.union(right) if False else cq.Workplane('XY').add(left.vals() + right.vals()), (a, b, gap)


def fx(x, brk):
    if not brk or x <= brk[0]:
        return x
    return x - (brk[1] - brk[0]) + brk[2]


# ------------------------------------------------------------ DXF
def novo_doc():
    doc = ezdxf.new('R2010', setup=False)
    doc.units = ezdxf.units.MM
    lt = doc.linetypes
    lt.add('HIDDEN', pattern=[2.0, 1.25, -0.75], description='Oculta __ __ __')
    lt.add('CENTER', pattern=[6.0, 4.0, -0.75, 0.5, -0.75], description='Centro ____ _ ____')
    for name, color, ltype, lw in (('VISIVEL', 7, 'Continuous', 50), ('OCULTA', 8, 'HIDDEN', 25), ('CENTRO', 1, 'CENTER', 18),
                                   ('COTAS', 5, 'Continuous', 18), ('TEXTO', 7, 'Continuous', 25), ('CARIMBO', 7, 'Continuous', 35),
                                   ('QUEBRA', 7, 'Continuous', 25)):
        doc.layers.add(name, color=color, linetype=ltype, lineweight=lw)
    st = doc.dimstyles.new('FEROMAX')
    st.dxf.dimtxt = 3.0
    st.dxf.dimasz = 3.0
    st.dxf.dimexo = 0.8
    st.dxf.dimexe = 1.2
    st.dxf.dimgap = 0.8
    st.dxf.dimdec = 2
    st.dxf.dimzin = 8  # suprime zeros à direita
    st.dxf.dimdsep = ord(',')
    st.dxf.dimtad = 1
    st.dxf.dimclrd = 5
    st.dxf.dimclre = 5
    st.dxf.dimclrt = 5
    st.dxf.dimtix = 0
    doc.styles.new('ISO', dxfattribs={'font': 'arial.ttf'})
    st.dxf.dimtxsty = 'ISO'
    return doc


def encadear(pls, tol=1e-3):
    """junta segmentos consecutivos em polilinhas"""
    pls = [list(p) for p in pls if len(p) > 1]
    out = []
    while pls:
        cur = pls.pop()
        grew = True
        while grew:
            grew = False
            for i, p in enumerate(pls):
                if abs(p[0][0] - cur[-1][0]) < tol and abs(p[0][1] - cur[-1][1]) < tol:
                    cur += p[1:]
                elif abs(p[-1][0] - cur[-1][0]) < tol and abs(p[-1][1] - cur[-1][1]) < tol:
                    cur += p[-2::-1]
                elif abs(p[-1][0] - cur[0][0]) < tol and abs(p[-1][1] - cur[0][1]) < tol:
                    cur = p[:-1] + cur
                elif abs(p[0][0] - cur[0][0]) < tol and abs(p[0][1] - cur[0][1]) < tol:
                    cur = p[::-1][:-1] + cur
                else:
                    continue
                pls.pop(i); grew = True
                break
        out.append(cur)
    return out


def simplificar(pl, tol):
    if len(pl) < 3:
        return pl
    out = [pl[0]]
    for i in range(1, len(pl) - 1):
        a, b, c = out[-1], pl[i], pl[i + 1]
        cross = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if cross > tol * max(1e-9, ((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2) ** 0.5):
            out.append(b)
    out.append(pl[-1])
    return out


def add_view(msp, views, ox, oy, k, mirror=False):
    for key, layer in (('hid', 'OCULTA'), ('vis', 'VISIVEL')):
        for pl in encadear(views[key]):
            pl = simplificar(pl, 0.004)
            pts = [(ox + (-x if mirror else x) * k, oy + y * k) for x, y in pl]
            if len(pts) == 2:
                msp.add_line(pts[0], pts[1], dxfattribs={'layer': layer})
            else:
                msp.add_lwpolyline(pts, dxfattribs={'layer': layer})


def dim_lin(msp, p1, p2, base, angle, k, text=None):
    d = msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle='FEROMAX',
                           override={'dimlfac': 1.0 / k}, text=text if text else '<>',
                           dxfattribs={'layer': 'COTAS'})
    d.render()


def texto(msp, s, x, y, h=2.5, align=TextEntityAlignment.LEFT, layer='TEXTO', bold=False):
    t = msp.add_text(s, height=h, dxfattribs={'layer': layer, 'style': 'ISO'})
    t.set_placement((x, y), align=align)
    return t


def chamada(msp, x, y, x2, y2, s):
    msp.add_line((x, y), (x2, y2), dxfattribs={'layer': 'COTAS', 'color': 5})
    msp.add_line((x2, y2), (x2 + 2 + len(s) * 1.75, y2), dxfattribs={'layer': 'COTAS', 'color': 5})
    msp.add_circle((x, y), 0.45, dxfattribs={'layer': 'COTAS', 'color': 5})
    texto(msp, s, x2 + 1, y2 + 0.8, 2.8, layer='COTAS')


def rotulo(fam, r):
    p = fam['perfil']
    if p == 'fenda': return 'Fenda %s x %s' % (br(r['larg'], 1), br(r['esp'], 1))
    if p in ('allen', 'allen-abaulado'): return 'Allen ' + r['tam']
    if p == 'xzn': return 'XZN ' + r['tam']
    if p == 'pentalobular': return 'Pentalobular ' + r['tam'].replace('TS', '')
    if p == 'hexalobular-furo': return r['tam'] + ' c/ furo guia'
    if p == 'torqset': return 'Torq Set ' + r['tam'].replace('TS', '')
    if p == 'combinada': return 'PH2 / Fenda 7,0 x 1,0'
    return r['tam']


def carimbo(msp, fam, r):
    x0, y0, w, h = SHEET_W - 10 - 175, 10, 175, 34
    msp.add_lwpolyline([(10, 10), (SHEET_W - 10, 10), (SHEET_W - 10, SHEET_H - 10), (10, SHEET_H - 10)], close=True, dxfattribs={'layer': 'CARIMBO'})
    msp.add_lwpolyline([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)], close=True, dxfattribs={'layer': 'CARIMBO'})
    for yy in (y0 + 10, y0 + 22):
        msp.add_line((x0, yy), (x0 + w, yy), dxfattribs={'layer': 'CARIMBO'})
    msp.add_line((x0 + 62, y0), (x0 + 62, y0 + 22), dxfattribs={'layer': 'CARIMBO'})
    msp.add_line((x0 + 120, y0), (x0 + 120, y0 + 22), dxfattribs={'layer': 'CARIMBO'})
    texto(msp, 'GRUPO FEROMAX', x0 + 3, y0 + 26.5, 4.2)
    texto(msp, fam['nome'].upper(), x0 + 3, y0 + 23.3, 2.2)
    texto(msp, 'REFERÊNCIA', x0 + 3, y0 + 18.5, 1.6)
    texto(msp, '#REF#', x0 + 3, y0 + 13, 4.0)
    texto(msp, 'MEDIDA', x0 + 65, y0 + 18.5, 1.6)
    texto(msp, '#ROT#', x0 + 65, y0 + 13, 3.0)
    texto(msp, 'COMPRIMENTO', x0 + 123, y0 + 18.5, 1.6)
    texto(msp, '#L# mm', x0 + 123, y0 + 13, 3.0)
    texto(msp, 'Unidade: mm   ·   Escala: sem escala', x0 + 3, y0 + 4, 2.0)
    texto(msp, 'Encaixe: #ENC#', x0 + 65, y0 + 4, 2.0)
    texto(msp, 'Peso: #PESO# kg', x0 + 123, y0 + 4, 2.0)
    texto(msp, 'Forma conforme normas de encaixe e de ponta; cotas conforme Catálogo Feromax.', 12, 12.5, 1.8)


def enc_txt(fam, r):
    if r.get('pol'): return 'Sextavado ' + r['pol'] + (' tipo ' + r['tipoEnc'] if r.get('tipoEnc') else '')
    if fam['encaixe'] == 'rosca': return 'Rosca ' + r['rosca']
    if fam['encaixe'] == 'hios': return 'Hios ø ' + br(r['dEncaixe'], 1)
    if fam['encaixe'] == 'automatico': return 'Automático ø ' + br(r['dEncaixe'], 1)
    t = fam['encaixeTxt'].split(' (')[0]
    if fam.get('tipoEncaixe') in ('C', 'E'): t += ' tipo ' + fam['tipoEncaixe']
    return t


def desenhar(fam, r, out_dxf):
    solid, info = modelo(fam, r)
    L = float(r['L'])
    bb = solid.val().BoundingBox()
    dmax = max(bb.ylen, bb.zlen)
    shown, brk = interromper(solid, L, dmax, fam, r)
    shape = cq.Compound.makeCompound([v for v in shown.vals()]).wrapped
    full = solid.val().wrapped

    lat = hlr(shape, (0, -1, 0), (1, 0, 0))     # vista lateral: x → x, z → y
    pt = hlr(full, (1, 0, 0), (0, 1, 0))        # vista da ponta (olhando de +X)
    en = hlr(full, (-1, 0, 0), (0, -1, 0))      # vista do encaixe (olhando de -X)
    iso = hlr(full, (1, -1.4, 0.9), (1, 0.714, 0))

    Lv = fx(L, brk)
    # escala do desenho na folha
    k = min(205.0 / Lv, 34.0 / dmax, 12)
    doc = novo_doc()
    msp = doc.modelspace()
    ox, oy = 30, 128
    add_view(msp, lat, ox, oy, k)
    # linha de centro
    msp.add_line((ox - 4, oy), (ox + Lv * k + 4, oy), dxfattribs={'layer': 'CENTRO'})
    # símbolo de interrupção
    if brk:
        xa = ox + brk[0] * k
        for xx in (xa, xa + brk[2] * k):
            hh = dmax / 2 * k + 1.5
            msp.add_spline([(xx, oy - hh), (xx + 1.6, oy - hh / 2), (xx - 1.6, oy + hh / 2), (xx, oy + hh)], dxfattribs={'layer': 'QUEBRA'})

    top = oy + dmax / 2 * k
    bot = oy - dmax / 2 * k
    # cota L total
    dim_lin(msp, (ox, bot), (ox + Lv * k, bot), (0, bot - 9), 0, k, text='#L#')
    # encaixe na vista lateral
    S = info.get('S')
    enc = enc_de(fam, r)
    if S and not fam.get('dupla') and fam['perfil'] != 'suporte':
        h = S / 2 * k
        dim_lin(msp, (ox, oy - h), (ox, oy + h), (ox - 8, 0), 90, k, text='#S#')
    elif info.get('rosca'):
        _, tr, m = info['rosca']
        dim_lin(msp, (ox, oy - m / 2 * k), (ox, oy + m / 2 * k), (ox - 8, 0), 90, k, text='#ROSCA#')
    elif info.get('corpo') and enc in ('hios', 'automatico'):
        d = info['corpo']
        dim_lin(msp, (ox, oy - d / 2 * k), (ox, oy + d / 2 * k), (ox - 8, 0), 90, k, text='%%c#DE#')
    elif enc == 'quadrado-8mm':
        dim_lin(msp, (ox, oy - 4 * k), (ox, oy + 4 * k), (ox - 8, 0), 90, k, text='8,0')
    if info.get('haste'):
        a, b, d = info['haste']
        xm = ox + fx((a + b) / 2, brk) * k
        dim_lin(msp, (xm, oy - d / 2 * k), (xm, oy + d / 2 * k), (xm + 0.01, 0), 90, k, text='%%c#DH#')
    if info.get('pescoco'):
        a, b, d = info['pescoco']
        dim_lin(msp, (ox + fx(a, brk) * k, oy + d / 2 * k), (ox + fx(b, brk) * k, oy + d / 2 * k), (0, top + 7), 0, k, text='#NL#')
        xm = ox + fx((a + b) / 2, brk) * k
        dim_lin(msp, (xm, oy - d / 2 * k), (xm, oy + d / 2 * k), (xm + 0.01, 0), 90, k, text='%%c#ND#')
    if info.get('guia'):
        a, b, d = info['guia']
        lab = ('%%c ext. #DX#' if fam.get('guia') == 'telhado' else ('%%c int. D2 #DG#' if r.get('dGuia') else None))
        if lab:
            dd = d if fam.get('guia') == 'telhado' else d
            dim_lin(msp, (ox + Lv * k, oy - dd / 2 * k), (ox + Lv * k, oy + dd / 2 * k), (ox + Lv * k + 8, 0), 90, k, text=lab)
    if info.get('tubo'):
        a, b, d = info['tubo']
        dim_lin(msp, (ox + Lv * k, oy - d / 2 * k), (ox + Lv * k, oy + d / 2 * k), (ox + Lv * k + 8, 0), 90, k, text='%%c#DX#')
    if info.get('allen') and fam['tipo'] == 'bit':
        pass
    # rótulo da ponta
    if fam['perfil'] != 'suporte':
        chamada(msp, ox + Lv * k - 0.6, oy + min(dmax / 4 * k, 2), ox + Lv * k + 6, top + 6, '#ROT#')

    # vistas frontais
    k2 = min(26.0 / dmax, 9)
    cy = 62
    cx1, cx2, cx3 = 40, 96, 152
    add_view(msp, pt, cx1, cy, k2)
    add_view(msp, en, cx2, cy, k2)
    for cx in (cx1, cx2):
        msp.add_line((cx - dmax / 2 * k2 - 3, cy), (cx + dmax / 2 * k2 + 3, cy), dxfattribs={'layer': 'CENTRO'})
        msp.add_line((cx, cy - dmax / 2 * k2 - 3), (cx, cy + dmax / 2 * k2 + 3), dxfattribs={'layer': 'CENTRO'})
    texto(msp, 'VISTA DA PONTA', cx1, cy + dmax / 2 * k2 + 7, 2.2, TextEntityAlignment.CENTER)
    texto(msp, 'VISTA DO ENCAIXE', cx2, cy + dmax / 2 * k2 + 7, 2.2, TextEntityAlignment.CENTER)
    texto(msp, 'VISTA LATERAL', ox, 186, 2.6)
    ybot = cy - dmax / 2 * k2
    p = fam['perfil']
    if p == 'fenda':
        lg, es = r['larg'], r['esp']
        dim_lin(msp, (cx1 - lg / 2 * k2, cy), (cx1 + lg / 2 * k2, cy), (0, ybot - 6), 0, k2, text='#LARG#')
        dim_lin(msp, (cx1 + lg / 2 * k2, cy - es / 2 * k2), (cx1 + lg / 2 * k2, cy + es / 2 * k2), (cx1 + dmax / 2 * k2 + 5, 0), 90, k2, text='#ESP#')
    elif p in ('allen', 'allen-abaulado'):
        m = r['mm']
        dim_lin(msp, (cx1 - 1, cy - m / 2 * k2), (cx1 - 1, cy + m / 2 * k2), (cx1 - dmax / 2 * k2 - 5, 0), 90, k2, text='#MM#')
    elif r.get('dPonta'):
        d = r['dPonta']
        dim_lin(msp, (cx1 - d / 2 * k2, cy), (cx1 + d / 2 * k2, cy), (0, ybot - 6), 0, k2, text='%%c#DP#')
    if S and fam['perfil'] != 'suporte':
        dim_lin(msp, (cx2 + 0.01, cy - S / 2 * k2), (cx2 + 0.01, cy + S / 2 * k2), (cx2 + dmax / 2 * k2 + 5, 0), 90, k2, text='#S#')
    elif enc in ('hios', 'automatico') and info.get('corpo'):
        d = info['corpo']
        dim_lin(msp, (cx2 - d / 2 * k2, cy), (cx2 + d / 2 * k2, cy), (0, ybot - 6), 0, k2, text='%%c#DE#')
    elif fam['perfil'] == 'suporte':
        dim_lin(msp, (cx1 - r['dExt'] / 2 * k2, cy), (cx1 + r['dExt'] / 2 * k2, cy), (0, ybot - 6), 0, k2, text='%%c#DX#')
        dim_lin(msp, (cx2 + 0.01, cy - 6.35 / 2 * k2), (cx2 + 0.01, cy + 6.35 / 2 * k2), (cx2 + dmax / 2 * k2 + 5, 0), 90, k2, text='6,35')

    # perspectiva isométrica (sem cotas)
    bx0, by0, bx1, by1 = bbox(iso)
    ki = min(80.0 / (bx1 - bx0), 34.0 / (by1 - by0))
    add_view(msp, {'vis': iso['vis'], 'hid': []}, 205 - (bx0 + bx1) / 2 * ki, 72 - (by0 + by1) / 2 * ki, ki)
    texto(msp, 'PERSPECTIVA', 205, 72 + (by1 - by0) / 2 * ki + 5, 2.2, TextEntityAlignment.CENTER)

    carimbo(msp, fam, r)
    doc.saveas(out_dxf)
    return True


def representante(fam):
    rows = fam['rows']
    Ls = sorted(set(r['L'] for r in rows))
    Lm = Ls[(len(Ls) - 1) // 2]
    cand = [r for r in rows if r['L'] == Lm]
    mm = [r for r in cand if '"' not in r['tam']]
    cand = mm or cand
    pref = [r for r in cand if r.get('dPonta') or r.get('ponta', '').find('x') > 0]
    c = pref or cand
    return c[len(c) // 2]


if __name__ == '__main__':
    import time
    D = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    only = sys.argv[3:]
    reps = {}
    for fam in D:
        if only and fam['id'] not in only:
            continue
        r = representante(fam)
        t = time.time()
        try:
            desenhar(fam, r, out + '/' + fam['id'] + '.dxf')
            reps[fam['id']] = r['ref']
            print('ok', fam['id'], r['ref'], round(time.time() - t, 2), flush=True)
        except Exception as e:
            print('ERRO', fam['id'], r['ref'], repr(e)[:200], flush=True)
    json.dump(reps, open(out + '/_representantes.json', 'w'), ensure_ascii=False, indent=0)
