"""Modelos 3D das famílias das seções 03 a 09 (canhão, adaptadores, soquetes, engates,
reduções, juntas, extensões e chaves). Forma pelas normas usuais (DIN 3129, ISO 1174);
cotas do desenho vêm do catálogo."""
import math, re
import cadquery as cq
from modelo import hexa, cil, X, lobulos, ponta_cruz, ponta_extrudada, ponta_fenda, ponta_xzn, friso, EPS

QUAD = {'1/4': 6.35, '3/8': 9.53, '1/2': 12.7, '5/8': 15.88, '3/4': 19.05, '1': 25.4, '1.1/2': 38.1, '2.1/2': 63.5}
SEXT = {'1/4': 6.35, '5/16': 7.94, '7/16': 11.11}


def num(s, d=0.0):
    if s is None: return d
    s = str(s).replace(',', '.').strip()
    m = re.match(r'^(\d+)\.(\d+)/(\d+)$', s)
    if m: return int(m.group(1)) + int(m.group(2)) / int(m.group(3))
    m = re.match(r'^(\d+)/(\d+)$', s)
    if m: return int(m.group(1)) / int(m.group(2))
    try: return float(re.sub(r'[^\d\.]', '', s))
    except ValueError: return d


def med_mm(v):
    """medida da ponta em mm (aceita polegadas)"""
    if v is None: return None
    s = str(v)
    if '/' in s or s in ('1', '2', '3', '4', '5', '6') and False:
        return num(s) * 25.4
    if re.match(r'^E\d+', s):
        return {4: 3.84, 5: 4.72, 6: 5.69, 7: 6.17, 8: 7.47, 10: 9.37, 11: 10.05, 12: 11.12, 14: 12.96, 16: 14.71, 18: 16.64, 20: 18.41, 22: 20.24, 24: 22.1, 28: 25.6, 32: 29.4}.get(int(s[1:]), int(s[1:]) * 0.93)
    return num(s)


def quad_col(fam, r):
    q = r.get('q') or (fam.get('quad') or '1/2').split(',')[0].split(' e ')[0].strip()
    return QUAD.get(q, 12.7)


def furo_quadrado(L, s, depth, x0=0.0):
    return cq.Workplane('YZ', origin=(x0, 0, 0)).rect(s * 1.0, s * 1.0).extrude(depth)


def furo_perfil(fam, med, depth, x1):
    """cavidade do lado da ponta (porca) terminando em x1"""
    p = fam.get('perfil')
    m = med
    x0 = x1 - depth
    if p == 'estriado-int':
        pts = []
        R = m / math.cos(math.radians(15)) / 2 * 1.02
        for j in range(24):
            a = j * math.pi / 12
            rr = R if j % 2 == 0 else m / 2 * 1.0
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        return cq.Workplane('YZ', origin=(x0, 0, 0)).polyline(pts).close().extrude(depth + 0.1)
    if p == 'quadrado-int':
        return cq.Workplane('YZ', origin=(x0, 0, 0)).rect(m, m).extrude(depth + 0.1)
    if p == 'hexalobular-int':
        return cq.Workplane('YZ', origin=(x0, 0, 0)).spline(lobulos(m / 2 * 1.08, 6, -0.25)[::3], periodic=True).close().extrude(depth + 0.1)
    e = m / math.cos(math.radians(30))
    return cq.Workplane('YZ', origin=(x0, 0, 0)).polygon(6, e).extrude(depth + 0.1)


def ponta_bit(fam, r, x0, Lb, dcorpo):
    """ponta das famílias de soquete com bit (allen, torx, phillips, fenda...)"""
    p = fam['perfil']
    m = med_mm(r.get('med'))
    if p in ('allen', 'allen-abaulado'):
        b = hexa(x0, Lb, m, chamf=True)
        if p == 'allen-abaulado':
            e = m / math.cos(math.radians(30))
            rb = e * 0.55
            bola = cq.Workplane('XY').sphere(rb).translate((x0 + Lb - rb, 0, 0))
            b = hexa(x0, Lb - rb, m, chamf=False).union(cq.Workplane('XY').add(bola.val().intersect(hexa(x0 + Lb - 2 * rb - 0.5, 2 * rb + 1, m * 1.06, chamf=False).val())))
        return b
    if p == 'hexalobular':
        d = num(r.get('A')) or m or 4
        hast = max(d * 1.3, 4)
        b = cil(x0, Lb * 0.55, hast)
        return b.union(ponta_extrudada(x0 + Lb * 0.55 - EPS, Lb * 0.45, hast, lobulos(d / 2, 6, 0.27)))
    if p == 'phillips':
        d = {'0': 3, '1': 4.5, '2': 6, '3': 8, '4': 10}.get(str(r.get('med')), 6)
        return cil(x0, Lb * 0.7, d).union(ponta_cruz(x0 + Lb * 0.7 - EPS, Lb * 0.3, d))
    if p == 'fenda':
        lg = num(r.get('larg'), 6); es = num(r.get('esp'), 1)
        d = max(lg * 0.7, 4)
        return cil(x0, Lb * 0.5, d).union(ponta_fenda(x0 + Lb * 0.5 - EPS, Lb * 0.5, d, lg, es))
    if p in ('xzn', 'ribe'):
        mm = num(re.sub(r'[^\d]', '', str(r.get('med'))) or 10)
        d = mm * 1.05
        return cil(x0, Lb * 0.55, max(d * 0.8, 4)).union(ponta_xzn(x0 + Lb * 0.55 - EPS, Lb * 0.45, d))
    if p == 'hitorque':
        return cil(x0, Lb, dcorpo * 0.5)
    return cil(x0, Lb, m or 6)


def modelo2(fam, r):
    t = fam['tipo']
    L = num(r.get('L'), 50)
    info = {'L': L}
    p = fam['perfil']

    # ---------------- ponteira canhão
    if t == 'canhao':
        sh = min(14, L * 0.3)
        b = friso(hexa(0, sh + EPS, 6.35), sh * 0.6, 'E', 6.35)
        D = num(r.get('D') or r.get('D2'), 12)
        m = med_mm(r.get('med')) or 8
        if fam.get('articulado'):
            D1 = num(r.get('D1'), 12); D2 = num(r.get('D2'), 16)
            nl = L - sh - 21
            b = b.union(cil(sh, nl - 5 + EPS, 6.0))
            b = b.union(cq.Workplane('XY').sphere(4.5).translate((sh + nl - 1, 0, 0)))
            sock = cil(L - 21, 21, D1).union(cil(L - 21, 9, D2))
            sock = sock.cut(furo_perfil(fam, m, 9, L))
            info.update(cotas=[('D', 'DUM', L - 10, L, D1, 'D1'), ('D', 'DUM', L - 21, L - 12, D2, 'D2')])
            return b.union(sock), info
        tubo_l = L - sh
        b = b.union(X(sh).circle(5.0 / 2).workplane(offset=3).circle(D / 2).loft())
        b = b.union(cil(sh + 3 - EPS, tubo_l - 3 + EPS, D))
        P = num(r.get('P'), m * 0.4)
        F = num(r.get('F'), P + 8)
        b = b.cut(cil(L - F, F + 0.1, m * 0.7))
        b = b.cut(furo_perfil(fam, m, max(P, 2), L))
        info.update(cotas=[('D', None, sh + 4, L, D, 'D')], P=P, F=F, med=m)
        return b, info

    # ---------------- adaptador para soquetes (sextavado 1/4 -> quadrado macho)
    if fam['id'] == 'adapt-soq':
        q = QUAD.get(r.get('q'), 6.35)
        sh = min(14, L * 0.3)
        b = friso(hexa(0, sh + EPS, 6.35), sh * 0.6, 'E', 6.35)
        body = max(q * 1.45, 9)
        b = b.union(cil(sh, L - sh - q * 1.1 + EPS, body))
        b = b.union(cq.Workplane('YZ', origin=(L - q * 1.1, 0, 0)).rect(q, q).extrude(q * 1.1))
        info.update(cotas=[('D', None, sh, L - q, body, 'Dc')], qm=q)
        return b, info

    # ---------------- adaptador para bits tipo A / B / magnético / engates de ponteiras
    if fam['id'] in ('adapt-bits-a', 'adapt-bits-b', 'adapt-bits-mag', 'engate-pont', 'chave-t-suporte'):
        q = QUAD.get(r.get('q'), 9.53)
        sx = SEXT.get(r.get('sx'), 6.35)
        D1 = num(r.get('D1') or r.get('D'), max(q * 1.6, sx * 2))
        D2 = num(r.get('D2'), D1)
        b = X(0).circle(D2 / 2).workplane(offset=L).circle(D1 / 2).loft()
        if fam['id'] != 'chave-t-suporte':
            b = b.cut(furo_quadrado(L, q, min(q * 1.1, L * 0.45)))
        b = b.cut(cq.Workplane('YZ', origin=(L - min(L * 0.5, 14), 0, 0)).polygon(6, sx / math.cos(math.radians(30))).extrude(min(L * 0.5, 14) + 0.1))
        info.update(cotas=[('D', None, L * 0.5, L, D1, 'D1')], qf=q, sxf=sx)
        return b, info

    # ---------------- engate troca rápida para soquetes
    if fam['id'] == 'engate-soq':
        q = QUAD.get(r.get('q'), 12.7); q2 = QUAD.get(r.get('q2'), q)
        D = q * 2.6
        b = cil(0, L * 0.45, q * 1.9).union(cil(L * 0.45 - EPS, L * 0.35, D))
        b = b.cut(furo_quadrado(L, q, q * 1.1))
        b = b.union(cq.Workplane('YZ', origin=(L * 0.8 - EPS, 0, 0)).rect(q2, q2).extrude(L * 0.2))
        info.update(qf=q, qm=q2)
        return b, info

    # ---------------- redução / extensão / junta (quadrado fêmea -> macho)
    if t in ('reducao', 'extensao', 'junta'):
        q = QUAD.get(r.get('q'), 12.7); q2 = QUAD.get(r.get('q2'), q)
        Df = max(q * 1.55, q2 * 1.2, 10)
        cab = min(max(q * 1.4, 10), L * 0.4)
        b = cil(0, cab, Df).cut(furo_quadrado(L, q, q * 1.05))
        if t == 'junta':
            jl = L - cab - q2 * 1.2
            b = b.union(cq.Workplane('XY').sphere(Df * 0.45).translate((cab + jl * 0.5, 0, 0)))
            b = b.union(cil(cab - EPS, jl * 0.3, Df * 0.75)).union(cil(cab + jl * 0.7, jl * 0.3 + EPS, Df * 0.75))
        elif t == 'extensao':
            b = b.union(X(cab - EPS).circle(Df / 2).workplane(offset=3).circle(q2 * 0.65).loft())
            b = b.union(cil(cab + 3 - EPS, L - cab - 3 - q2 * 1.2 + EPS, q2 * 1.3))
        else:
            b = b.union(X(cab - EPS).circle(Df / 2).workplane(offset=L - cab - q2 * 1.2).circle(q2 * 0.75).loft())
        b = b.union(cq.Workplane('YZ', origin=(L - q2 * 1.2, 0, 0)).rect(q2, q2).extrude(q2 * 1.2))
        info.update(qf=q, qm=q2, cotas=[('D', None, 0, cab, Df, 'Df')])
        return b, info

    # ---------------- chaves L / T / Z / biela / suporte cabo
    if t == 'chave':
        if r.get('A'): d = num(r['A'])
        elif r.get('D'): d = num(r['D'])
        else: d = med_mm(r.get('med')) or num(r.get('larg'), 6)
        d = max(d, 3)
        L1 = num(r.get('L1'), 30); L2 = num(r.get('L2'), L1 * 3)
        if fam['id'] == 'chave-suporte-cabo':
            b = cil(0, 95, 24).union(cil(95, L, 7))
            return b.cut(cq.Workplane('YZ', origin=(95 + L - 12, 0, 0)).polygon(6, 7.33).extrude(12.1)), info
        if fam['id'] in ('chave-t-sext', 'chave-t-tx'):
            dh = max(d * 0.9, 6) if fam['id'] == 'chave-t-tx' else max(d * 1.25, 8)
            haste = cil(0, L2, dh)
            cabo = cq.Workplane('XY', origin=(0, 0, 0)).circle(max(dh * 0.6, 4)).extrude(L1 / 2, both=True)
            b = haste.union(cabo)
            if fam['id'] == 'chave-t-sext':
                b = b.cut(cq.Workplane('YZ', origin=(L2 - num(r.get('P'), 10), 0, 0)).polygon(6, d / math.cos(math.radians(30))).extrude(30))
            info.update(L1=L1, L2=L2, chave='T')
            return b, info
        def perna(x0, z0, z1):
            zz = min(z0, z1)
            return cq.Workplane('XY', origin=(x0, 0, zz)).circle(d / 2).extrude(abs(z1 - z0))
        canto = lambda x, z: cq.Workplane('XY').sphere(d / 2).translate((x, 0, z))
        b = cil(0, L2, d).union(perna(L2, 0, L1)).union(canto(L2, 0))
        if fam['id'] in ('chave-z-ph', 'chave-z-fenda'):
            b = b.union(perna(0, 0, -L1)).union(canto(0, 0))
        info.update(L1=L1, L2=L2, chave='L', d=d)
        return b, info

    # ---------------- soquetes
    q = quad_col(fam, r)
    m = med_mm(r.get('med'))
    perfil_bit = p in ('allen', 'allen-abaulado', 'hexalobular', 'phillips', 'fenda', 'xzn', 'ribe', 'hitorque', 'prisioneiro')
    if perfil_bit or fam['id'] in ('soq-tx-14', 'soq-tx-38', 'soq-tx-12'):
        Dc = max(q * 1.75, 12)
        Lc = min(L * 0.5, q * 2.6)
        b = cil(0, Lc, Dc).cut(furo_quadrado(L, q, q * 1.1))
        if p == 'prisioneiro':
            mr = num(re.sub(r'[^\d,]', '', (r.get('rosca') or 'M10').split('x')[0]), 10)
            b = cil(0, L, max(mr * 1.9, Dc)).cut(furo_quadrado(L, q, q * 1.1)).cut(cil(L - L * 0.5, L * 0.5 + 0.1, mr * 0.9))
            info.update(qf=q, cotas=[])
            return b, info
        if p == 'hitorque':
            D = num(r.get('D'), 12.7)
            b = cil(0, L, D).cut(furo_quadrado(L, q, q * 1.1)).cut(cil(L - 5, 5.1, D * 0.45))
            info.update(qf=q, cotas=[('D', None, L * 0.3, L, D, 'D')])
            return b, info
        b = b.union(ponta_bit(fam, r, Lc - EPS, L - Lc + EPS, Dc))
        info.update(qf=q, cotas=[('D', None, 0, Lc, Dc, None)])
        return b, info

    D1 = num(r.get('D1') or r.get('D'), max((m or 10) * 1.5 + 3, q * 1.6))
    D2 = num(r.get('D2'), D1)
    P = num(r.get('P'), (m or 10) * 0.6)
    longo = fam.get('longo')
    if fam.get('articulado'):
        D = num(r.get('D'), D1)
        meio = L * 0.45
        b = cil(0, meio - 2, max(q * 1.7, D * 0.9)).cut(furo_quadrado(L, q, q * 1.1))
        b = b.union(cq.Workplane('XY').sphere(max(q * 0.7, D * 0.35)).translate((meio, 0, 0)))
        sock = cil(meio + 2, L - meio - 2, D).cut(furo_perfil(fam, m or 10, P, L))
        info.update(qf=q, cotas=[('D', None, meio + 2, L, D, 'D')], P=P, med=m)
        return b.union(sock), info
    if re.search('rbx', fam['id']):
        D = num(r.get('D') or r.get('D1'), D1)
        Dd = num(r.get('D2'), D * 1.3) if r.get('D2') else max(q * 1.7, D * 1.1)
        b = cil(0, q * 1.6, Dd).union(X(q * 1.6 - EPS).circle(Dd / 2).workplane(offset=4).circle(D * 0.7 / 2).loft())
        b = b.union(cil(q * 1.6 + 4 - EPS, L - q * 1.6 - 4 - D * 1.4 + 2 * EPS, D * 0.7)).union(X(L - D * 1.4 - 3).circle(D * 0.35).workplane(offset=3).circle(D / 2).loft())
        b = b.union(cil(L - D * 1.4, D * 1.4, D))
        b = b.cut(furo_quadrado(L, q, q * 1.1)).cut(furo_perfil(fam, m or 10, P, L))
        info.update(qf=q, cotas=[('D', None, L - D * 1.4, L, D, 'D')], P=P, med=m)
        return b, info
    # soquete comum curto/longo: D2 no encaixe, D1 na porca
    Ld = min(q * 1.4, L * 0.45)
    if longo:
        Ld = min(q * 1.6, L * 0.3)
    b = cil(0, Ld, D2)
    if abs(D1 - D2) > 0.3:
        b = b.union(X(Ld - EPS).circle(D2 / 2).workplane(offset=2.5).circle(D1 / 2).loft())
        b = b.union(cil(Ld + 2.5 - EPS, L - Ld - 2.5 + EPS, D1))
    else:
        b = b.union(cil(Ld - EPS, L - Ld + EPS, D1))
    # alojamento do pino/anel
    b = b.cut(anel_ranhura(q * 0.6, D2))
    b = b.cut(furo_quadrado(L, q, q * 1.15))
    if m:
        b = b.cut(furo_perfil(fam, m, max(P, 2), L))
        b = b.cut(cil(q * 1.15 - 0.1, L - q * 1.15 - P + 0.3, m * 0.75))
    info.update(qf=q, cotas=[('D', None, Ld + 2.5, L, D1, 'D1'), ('D', None, 0, Ld, D2, 'D2')], P=P, med=m)
    return b, info


def anel_ranhura(x, D):
    return cq.Workplane('YZ', origin=(x, 0, 0)).circle(D / 2 + 1).circle(D / 2 - 0.6).extrude(1.6)
