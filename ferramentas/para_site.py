"""Junta as famílias das seções 03-09 (fam2_final.json) ao data/pontas.js do site."""
import json, re, sys

SITE = '/home/claude/satnop/data/pontas.js'
txt = open(SITE).read()
old = json.loads(txt[txt.index('['):txt.rindex(']') + 1])
old = [f for f in old if f.get('secao', 'pontas') == 'pontas']
for f in old:
    f['secao'] = 'pontas'
F2 = json.load(open('/home/claude/src/fam2_final.json'))


def num(s):
    if s in (None, '', '—'): return None
    try: return float(str(s).replace(',', '.'))
    except ValueError: return None


def pol(s):
    return s.replace('.', ' ') + '"' if s else s


def rosca(s):
    m = re.match(r'M(\d+)\D+?(\d)\D+?(\d+)$', s.strip())
    return 'M%s x %s,%s' % m.groups() if m else s


ENC_FAM = {
    'canhao': ('sext-1/4', 'Sextavado 1/4"'),
}
out = []
for f in F2:
    g = {k: v for k, v in f.items() if k not in ('rows', 'quad', 'bullets', 'cols')}
    g['cols'] = f['cols']
    g['bullets'] = f.get('bullets') or []
    g['foto'] = 'img/' + f['id'] + '.jpg'
    p = f['perfil']
    if f['tipo'] == 'canhao' or f['id'] in ('adapt-soq', 'chave-t-suporte', 'chave-suporte-cabo'):
        g['encaixe'] = 'sext-1/4'
    rows = []
    inch = False
    for r in f['rows']:
        r = dict(r)
        med = r.get('med')
        if f['id'] == 'canhao' and med == '55': med = r['med'] = '5,5'
        if r.get('rosca'): r['rosca'] = rosca(r['rosca'])
        if r.get('paraf'): r['paraf'] = re.sub(r'M(\d+) (\d)\b', r'M\1,\2', r['paraf'])
        if med:
            if '/' in med: inch = True
            elif inch and num(med) is not None and num(med) <= 2.5 and '.' not in med: pass
            elif num(med) is not None: inch = False
        # medida exibida
        if p == 'fenda' and r.get('larg'):
            r['larg'] = num(r['larg']); r['esp'] = num(r['esp'])
            tam = None
        elif not med:
            if r.get('q') and r.get('q2'):
                tam = pol(r['q']) + ' → ' + pol(r['q2'])
            elif r.get('q') and r.get('sx'):
                tam = pol(r['q']) + ' → ' + pol(r['sx'])
            elif r.get('q'):
                tam = pol(r['q'])
            elif r.get('rosca'):
                tam = r['rosca']
            else:
                tam = 'Sextavado 1/4"'
        elif p in ('hexalobular', 'hexalobular-furo'):
            tam = 'T' + med
        elif p == 'phillips':
            tam = 'PH' + med
        elif p in ('xzn', 'ribe'):
            tam = med if med.startswith('M') else 'M' + med
        elif p == 'hexalobular-int' or med.startswith('E'):
            tam = med
        elif p in ('hitorque', 'prisioneiro'):
            tam = med
        else:
            tam = (med.replace('.', ' ') + '"') if (inch or '/' in med) else med + ' mm'
        if p == 'prisioneiro' and r.get('rosca'):
            tam = r['rosca']
        if tam is not None:
            r['tam'] = tam
        else:
            r['tam'] = '%s x %s' % (str(r['larg']).replace('.', ','), str(r['esp']).replace('.', ','))
        if inch and med: r['inch'] = 1
        L = num(r.get('L'))
        if L is None: L = num(r.get('L2'))
        r['L'] = L
        r['peso'] = r.pop('kg', None) if r.get('kg') not in ('—',) else (r.pop('kg') and None)
        r.pop('med', None) if False else None
        rows.append(r)
    g['rows'] = rows
    out.append(g)

allf = old + out
open(SITE, 'w').write('window.PONTAS=' + json.dumps(allf, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(len(allf), sum(len(f['rows']) for f in allf))
for f in out[:3] + out[-6:]:
    print(f['id'], [r['tam'] for r in f['rows']][:12])
