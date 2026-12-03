"""Modelos 3D (CadQuery/OpenCascade) das pontas do catálogo Feromax.
Formas de encaixe e de ponta seguem as normas usuais (ISO 1173, ISO 8764, ISO 10664);
as medidas que aparecem cotadas no desenho são só as do catálogo."""
import math
import cadquery as cq

HEX_S = {'sext-1/4': 6.35, 'sext-5/16': 7.94, 'sext-7/16': 11.11, 'sext-5mm': 5.0, 'sext-3mm': 3.0}
EPS = 0.01


def enc_de(fam, r):
    return 'sext-5/16' if r.get('pol') == '5/16"' else fam['encaixe']


def X(wp_offset=0):
    """plano YZ, extrusão ao longo de +X"""
    return cq.Workplane('YZ', origin=(wp_offset, 0, 0))


def hexa(x0, length, S, chamf=True):
    e = S / math.cos(math.radians(30))
    s = X(x0).polygon(6, e).extrude(length)
    if chamf:
        try:
            s = s.faces('<X').chamfer(min(0.35 * S / 6.35 * 1.4, length * 0.2))
        except Exception:
            pass
    return s


def cil(x0, length, d):
    return X(x0).circle(d / 2).extrude(length)


def anel(x0, width, d_ext, d_int):
    return X(x0).circle(d_ext / 2).circle(d_int / 2).extrude(width)


def friso(body, x0, tipo, S):
    """friso de retenção: C = estreito (anel do adaptador), E = largo (esfera da parafusadeira)"""
    e = S / math.cos(math.radians(30)) + 1
    if tipo == 'E':
        r = 0.27 * S  # raio do canal da esfera
        dmin = 0.76 * S
        tor = cq.Solid.makeTorus(dmin / 2 + r, r, cq.Vector(x0, 0, 0), cq.Vector(1, 0, 0))
        return body.cut(cq.Workplane('XY').add(tor))
    w = 0.22 * S
    return body.cut(anel(x0, w, e, 0.82 * S))


# ------------------------------------------------------------------ perfis de ponta
def lobulos(R, n, prof, rot=0.0, N=96):
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        rr = R * (1 - prof * (0.5 - 0.5 * math.cos(n * a + rot)))
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def ponta_cruz(x0, L, d, pozi=False):
    """Phillips/Pozidriv: cone + 4 canais"""
    tip_d = max(d * 0.12, 0.35)
    cone = X(x0).circle(d / 2).workplane(offset=L).circle(tip_d / 2).loft()
    w = max(d * 0.16, 0.35)
    for k in range(4):
        cut = (cq.Workplane('XY').box(L * 1.3, w, d, centered=(False, True, False))
               .translate((x0 + L * 0.28, 0, d * 0.09))
               .rotate((x0, 0, 0), (x0 + 1, 0, 0), 90 * k + 45))
        # canal inclinado: mais fundo na ponta
        cut = cut.rotate((x0 + L * 0.28, 0, 0), (x0 + L * 0.28, 1, 0), 0)
        cone = cone.cut(cut)
    if pozi:
        for k in range(4):
            rib = (cq.Workplane('XY').box(L * 0.6, w * 0.35, d, centered=(False, True, False))
                   .translate((x0 + L * 0.45, 0, d * 0.32)).rotate((x0, 0, 0), (x0 + 1, 0, 0), 90 * k))
            cone = cone.cut(rib)
    return cone


def ponta_extrudada(x0, L, d_corpo, pts, chanfro=True):
    prof = None
    if len(pts) > 30:
        try:
            prof = X(x0 + min(L * 0.25, 1.5)).spline(pts[::3], periodic=True).close().extrude(L - min(L * 0.25, 1.5))
            prof.val()
        except Exception:
            prof = None
    if prof is None:
        prof = X(x0 + min(L * 0.25, 1.5)).polyline(pts).close().extrude(L - min(L * 0.25, 1.5))
    trans = X(x0).circle(d_corpo / 2).workplane(offset=min(L * 0.25, 1.5)).circle(
        max(math.hypot(*p) for p in pts) * 0.98).loft()
    s = trans.union(prof)
    if chanfro:
        try:
            s = s.faces('>X').chamfer(min(0.25, L * 0.05))
        except Exception:
            pass
    return s


def ponta_fenda(x0, L, d, larg, esp):
    """lâmina: transição do corpo cilíndrico para a fenda (largura x espessura)"""
    D = max(d, larg)
    l1 = L * 0.3
    trans = X(x0).circle(d / 2).workplane(offset=l1).circle(D / 2).loft()
    lam = X(x0 + l1 - EPS).circle(D / 2).workplane(offset=L - l1 + EPS).rect(larg, esp).loft(ruled=True)
    lam = lam.intersect(cq.Workplane('XY').box(L * 2, larg, D * 2).translate((x0 + L, 0, 0)))
    return trans.union(lam)


def ponta_triwing(x0, L, d):
    R = d / 2
    pts = []
    for t in range(3):
        a = -math.pi / 2 + t * 2 * math.pi / 3
        pts += [(R * 0.30 * math.cos(a - 1.05), R * 0.30 * math.sin(a - 1.05)),
                (R * math.cos(a - 0.22), R * math.sin(a - 0.22)), (R * math.cos(a + 0.22), R * math.sin(a + 0.22))]
    return ponta_extrudada(x0, L, d, pts)


def ponta_torqset(x0, L, d):
    R = d / 2
    pts = []
    for q in range(4):
        a = q * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for (u, v) in ((0.0, 0.10), (0.95, 0.10), (0.95, 0.30), (0.25, 0.30)):
            pts.append((R * (u * c - v * s), R * (u * s + v * c)))
    return ponta_extrudada(x0, L, d, pts)


def ponta_xzn(x0, L, d):
    R = d / 2
    pts = [((R if j % 2 == 0 else R * 0.82) * math.cos(j * math.pi / 12), (R if j % 2 == 0 else R * 0.82) * math.sin(j * math.pi / 12)) for j in range(24)]
    return ponta_extrudada(x0, L, d, pts)


# ------------------------------------------------------------------ montagem
def comprimento_ponta(fam, r):
    p, L = fam['perfil'], r['L']
    if p == 'fenda':
        return min(max(r['larg'] * 1.6, 6), L * 0.4)
    if p in ('phillips', 'pozidriv'):
        return min(max((r.get('dPonta') or 5) * 1.15, 4), L * 0.35)
    if p == 'xzn':
        return min(8, L * 0.35)
    if p in ('torqset', 'triwing'):
        return min(5, L * 0.3)
    return min(max((r.get('dPonta') or 3) * 1.2, 3.5), L * 0.3)


def ponta(fam, r, x0, L, d_corpo):
    p = fam['perfil']
    dP = r.get('dPonta')
    if p in ('phillips', 'pozidriv'):
        return ponta_cruz(x0, L, min(dP or d_corpo * 0.95, d_corpo), p == 'pozidriv')
    if p in ('hexalobular', 'hexalobular-furo'):
        d = min(dP or d_corpo * 0.8, d_corpo)
        s = ponta_extrudada(x0, L, d_corpo, lobulos(d / 2, 6, 0.27))
        if p == 'hexalobular-furo':
            s = s.cut(cil(x0 + L * 0.4, L, d * 0.24))
        return s
    if p == 'pentalobular':
        d = d_corpo * 0.8
        return ponta_extrudada(x0, L, d_corpo, lobulos(d / 2, 5, 0.28, math.pi / 2)).cut(cil(x0 + L * 0.4, L, d * 0.22))
    if p == 'xzn':
        return ponta_xzn(x0, L, min(d_corpo, float(r['tam'][1:]) * 0.9 + 0.5))
    if p == 'torqset':
        return ponta_torqset(x0, L, d_corpo * 0.85)
    if p == 'triwing':
        return ponta_triwing(x0, L, d_corpo * 0.85)
    if p == 'fenda':
        return ponta_fenda(x0, L, d_corpo, r['larg'], r['esp'])
    return cil(x0, L, d_corpo)


def modelo(fam, r):
    """retorna (sólido, info) com x=0 no encaixe e x=L na ponta"""
    enc = enc_de(fam, r)
    S = HEX_S.get(enc)
    L = float(r['L'])
    p = fam['perfil']
    tl = comprimento_ponta(fam, r)
    info = {'S': S, 'L': L}

    if fam['id'] in ('suporte-mag', 'suporte-14'):
        sh = min(14, L * 0.3)
        b = friso(hexa(0, sh + 1, 6.35), sh * 0.6, 'E', 6.35)
        tubo = cil(sh, L - sh, r['dExt']).cut(X(L - 12).polygon(6, 6.35 / math.cos(math.radians(30)) + 0.1).extrude(12.1))
        info['tubo'] = (sh, L, r['dExt'])
        return b.union(tubo), info

    if fam.get('dupla'):
        mid = min(L * 0.36, 22)
        side = (L - mid) / 2
        if fam['id'] == 'fenda-ph-comb':
            b = hexa(side, mid, 6.35, chamf=False)
            b = b.union(ponta_cruz(side + mid - EPS, side, 6.0))
            fen = ponta_fenda(0, side + EPS, 6.0, 7.0, 1.0).rotate((side / 2, 0, 0), (side / 2, 0, 1), 180)
            return b.union(fen), info
        dd = max(S * 0.62, 3)
        tl2 = min(tl, side * 0.5)
        b = friso(hexa(side, mid, S, chamf=False), side + mid / 2 - 0.7, 'C', S)
        b = b.union(cil(tl2 - EPS, side - tl2 + 2 * EPS, dd)).union(cil(side + mid - EPS, side - tl2 + 2 * EPS, dd))
        b = b.union(ponta(fam, r, L - tl2, tl2, dd))
        b = b.union(ponta(fam, r, 0, tl2, dd).mirror('YZ', (tl2 / 2, 0, 0)).translate((0, 0, 0)))
        info['dupla'] = True
        return b, info

    if enc == 'rosca':
        m = float(r['rosca'][1:])
        tr = min(7, L * 0.2)
        corpo = r.get('dCorpo') or max(m + 1.5, (r.get('dPonta') or 3) + 1.2)
        b = cil(0, tr + EPS, m).union(cil(tr, L - tr - tl + EPS, corpo)).union(ponta(fam, r, L - tl, tl, corpo))
        info.update(rosca=(0, tr, m), corpo=corpo)
        return b, info

    if enc == 'hios':
        d = r['dEncaixe']
        neck, neckL = None, 0
        if 'x' in (r.get('ponta') or ''):
            a, bb = r['ponta'].split('x')
            neck, neckL = float(a.replace(',', '.')), float(bb)
        body_len = L - neckL - tl
        b = cil(0, body_len + EPS, d)
        b = b.cut(anel(3.0, 1.6, d + 1, d * 0.78))
        b = b.cut(cq.Workplane('XY').box(3.0, d * 2, d).translate((1.5, 0, d / 2 + d * 0.34)))  # chato
        dn = neck or d
        if neck:
            b = b.union(cil(body_len, neckL + EPS, neck))
            info['pescoco'] = (body_len, body_len + neckL, neck)
        b = b.union(ponta(fam, r, L - tl, tl, dn))
        info['corpo'] = d
        return b, info

    if enc == 'automatico':
        d = r['dEncaixe']
        nd = max(d * 0.62, r['larg'] * 0.6 if p == 'fenda' else 3)
        c1 = L * 0.55
        b = cil(0, c1 + EPS, d)
        b = b.cut(cq.Workplane('XY').box(c1 * 0.4, d * 2, d).translate((c1 * 0.2, 0, d / 2 + d * 0.3)))
        b = b.union(X(c1).circle(d / 2).workplane(offset=2).circle(nd / 2).loft())
        b = b.union(cil(c1 + 2 - EPS, L - c1 - 2 - tl + 2 * EPS, nd)).union(ponta(fam, r, L - tl, tl, nd))
        info['corpo'] = d
        return b, info

    if enc == 'quadrado-8mm':
        b = X(0).rect(8, 8).extrude(L - tl + EPS).faces('<X').chamfer(0.5)
        return b.union(ponta(fam, r, L - tl, tl, 8.0)), info

    if enc in ('sext-3mm', 'sext-5mm'):
        hd = r.get('dHaste') or S
        hl = min(L * 0.45, 30)
        b = hexa(0, hl + EPS, S)
        b = b.union(cil(hl, L - hl - tl + EPS, hd)).union(ponta(fam, r, L - tl, tl, hd))
        info['haste'] = (hl, L - tl, hd) if r.get('dHaste') else None
        return b, info

    # sextavados 1/4", 5/16", 7/16"
    if fam['tipo'] == 'bit':
        if fam.get('haste') and 'cil' in fam['haste']:
            hx = L * 0.5
            dn = max(S * 0.68, (r.get('dPonta') or 3) * 0.9)
            b = friso(hexa(0, hx + EPS, S), hx * 0.45, 'C', S)
            b = b.union(cil(hx, L - hx - tl + EPS, dn)).union(ponta(fam, r, L - tl, tl, dn))
            return b, info
        if p == 'allen':
            ah = min(L * 0.5, 16)
            b = friso(hexa(0, L - ah + EPS, S), (L - ah) * 0.45, 'C', S)
            b = b.union(hexa(L - ah, ah, r['mm']))
            info['allen'] = (L - ah, L, r['mm'])
            return b, info
        tipo = 'E' if r.get('tipoEnc') == 'E' else 'C'
        b = hexa(0, L - tl + EPS, S)
        b = friso(b, (L - tl) * 0.45 if tipo == 'C' else min(9.5, (L - tl) * 0.5), tipo, S)
        return b.union(ponta(fam, r, L - tl, tl, S)), info

    # ponteiras tipo E
    sh = min(15 * S / 6.35, L * 0.32)
    b = friso(hexa(0, sh + EPS, S), sh * 0.6, 'E', S)
    if fam['id'] == 'pont-ph-longa-14':
        b = friso(hexa(0, L - 50 + EPS, S), 9.5, 'E', S)
        dn = max(r['dPonta'] * 0.95, 3.5)
        return b.union(cil(L - 50, 50 - tl + EPS, dn)).union(ponta(fam, r, L - tl, tl, dn)), info
    guia = fam.get('guia')
    if guia:
        sd = r['dExt'] if guia == 'telhado' else ((r.get('dGuia') or 9) + 3.2)
        sl = L - sh - (18 if guia == 'telhado' else 14)
        b = b.union(cil(sh, L - sh - sl + EPS, max(S * 0.9, 5)))
        tubo = cil(L - sl, sl, sd).cut(cil(L - sl - 1, sl + 2, sd - 2.4))
        if guia == 'conico':
            tubo = tubo.cut(X(L - 4).circle(sd / 2 - 1.2).workplane(offset=4.01).circle(sd / 2 - 0.3).loft())
        dn = max(S * 0.75, 4)
        b = b.union(cil(L - sl, sl - 6, dn)).union(ponta(fam, r, L - 6, 5.5, dn))
        info['guia'] = (L - sl, L, sd)
        return b.union(tubo), info
    if p in ('allen', 'allen-abaulado'):
        at = min(L * 0.35, 22)
        nd = min(max(r['mm'] * 1.15, 3.2), S)
        b = b.union(cil(sh, L - sh - at + EPS, nd))
        tip = hexa(L - at, at, r['mm'], chamf=p == 'allen')
        if p == 'allen-abaulado':
            e = r['mm'] / math.cos(math.radians(30))
            rb = e * 0.55
            bola = cq.Workplane('XY').sphere(rb).translate((L - rb, 0, 0))
            corte = hexa(L - 2 * rb - 0.5, 2 * rb + 1, r['mm'] * 1.06, chamf=False)
            tip = hexa(L - at, at - rb, r['mm'], chamf=False).union(cq.Workplane('XY').add(bola.val().intersect(corte.val())))
        info['allen'] = (L - at, L, r['mm'])
        return b.union(tip), info
    dh = r.get('dHaste')
    if not dh:
        if p == 'fenda':
            dh = min(max(r['larg'] * 0.62, 3.2), S * 0.95)
        elif r.get('dPonta'):
            dh = min(max(r['dPonta'] * 0.95, 3), S * 0.95)
        else:
            dh = S * 0.7
    b = b.union(cil(sh, L - sh - tl + EPS, dh)).union(ponta(fam, r, L - tl, tl, dh))
    info['haste'] = (sh, L - tl, dh) if r.get('dHaste') else None
    return b, info
