/* Desenhos técnicos em CAD: um desenho-modelo por família (cad/<familia>.svg e .dxf),
   gerado do modelo 3D da medida principal. As cotas são campos #CHAVE# que recebem
   os valores de cada referência. */
(function (global) {
  'use strict';
  var HEX_S = { 'sext-1/4': 6.35, 'sext-5/16': 7.94, 'sext-7/16': 11.11, 'sext-5mm': 5, 'sext-3mm': 3 };
  var cache = {};
  var V = '202612032040';

  function br(n, d) {
    if (n == null || n === '' || isNaN(n)) return '—';
    var s = d == null ? String(Math.round(n * 100) / 100) : Number(n).toFixed(d);
    return s.replace('.', ',');
  }
  function encDe(fam, r) { return r.pol === '5/16"' ? 'sext-5/16' : fam.encaixe; }
  function pol(s) { return s ? String(s).replace('.', ' ') + '"' : '—'; }

  function rotulo(fam, r) {
    var p = fam.perfil;
    if (fam.cols) {
      if (p === 'fenda' && r.larg) return 'Fenda ' + br(r.larg, 1) + ' x ' + br(r.esp, 1);
      if ((p === 'allen' || p === 'allen-abaulado') && r.med) return 'Allen ' + r.tam;
      if (p === 'xzn' && r.med) return 'XZN ' + r.tam;
      if (p === 'ribe' && r.med) return 'Ribe ' + r.tam;
      if (p === 'hitorque') return 'Hi-Torque ' + r.tam;
      if (p === 'hexalobular-furo') return r.tam + ' c/ furo guia';
      return r.tam;
    }
    if (p === 'fenda') return 'Fenda ' + br(r.larg, 1) + ' x ' + br(r.esp, 1);
    if (p === 'allen' || p === 'allen-abaulado') return 'Allen ' + r.tam;
    if (p === 'xzn') return 'XZN ' + r.tam;
    if (p === 'pentalobular') return 'Pentalobular ' + r.tam.replace('TS', '');
    if (p === 'hexalobular-furo') return r.tam + ' c/ furo guia';
    if (p === 'torqset') return 'Torq Set ' + r.tam.replace('TS', '');
    if (p === 'combinada') return 'PH2 / Fenda 7,0 x 1,0';
    if (p === 'suporte') return 'Encaixe interno 1/4"';
    return r.tam;
  }
  function encTxt(fam, r) {
    if (fam.cols) {
      var id = fam.id;
      if (fam.tipo === 'canhao') return 'Sextavado ' + (r.sx ? pol(r.sx) : '1/4"');
      if (id === 'adapt-soq') return 'Sextavado 1/4" → quadrado ' + pol(r.q) + ' macho';
      if (/^adapt-bits|^engate-pont/.test(id)) return 'Quadrado ' + pol(r.q) + ' fêmea · porta-bits sextavado ' + pol(r.sx);
      if (r.q && r.q2) return 'Quadrado ' + pol(r.q) + ' fêmea → ' + pol(r.q2) + ' macho';
      if (r.q) return 'Quadrado ' + pol(r.q) + ' fêmea';
      if (id === 'chave-t-suporte' || id === 'chave-suporte-cabo') return 'Porta-bits sextavado 1/4"';
      return 'Ferramenta manual';
    }
    if (r.pol) return 'Sextavado ' + r.pol + (r.tipoEnc ? ' tipo ' + r.tipoEnc : (fam.tipoEncaixe === 'C' ? ' tipo C' : ''));
    if (fam.encaixe === 'rosca' && r.rosca) return 'Rosca ' + r.rosca;
    if (fam.encaixe === 'hios') return 'Hios ø ' + br(r.dEncaixe, 1);
    if (fam.encaixe === 'automatico') return 'Automático ø ' + br(r.dEncaixe, 1);
    var t = fam.encaixeTxt.replace(/ \(.*\)/, '');
    if (fam.tipoEncaixe === 'C' || fam.tipoEncaixe === 'E') t += ' tipo ' + fam.tipoEncaixe;
    return t;
  }

  function valores(fam, r) {
    var S = HEX_S[encDe(fam, r)];
    var nl = '—', nd = '—';
    var m = /([\d,]+)\s*x\s*(\d+)/.exec(r.ponta || '');
    if (m) { nd = m[1]; nl = m[2]; } else if (r.ponta) { nd = r.ponta; }
    var mm = r.mm != null && r.tam ? (r.tam.indexOf('"') > 0 ? r.tam + ' (' + br(r.mm, 2) + ')' : br(r.mm)) : '—';
    return {
      L: br(r.L), S: S ? br(S, 2) : '—', ROT: rotulo(fam, r), REF: r.ref, ENC: encTxt(fam, r), PESO: r.peso || '—',
      DP: br(r.dPonta, 2), DH: br(r.dHaste, 1), DE: br(r.dEncaixe, 1), DX: br(r.dExt, 1), DG: br(r.dGuia, 1),
      LARG: br(r.larg, 1), ESP: br(r.esp, 1), MM: mm, ROSCA: r.rosca || '—', NL: nl, ND: nd,
      P: r.P || '—', F: r.F || '—', D: r.D || '—', D1: r.D1 || '—', D2: r.D2 || '—', A: r.A || '—', L1: r.L1 || '—', L2: r.L2 || '—',
      QF: r.q ? pol(r.q) : '—', QM: (r.q2 || r.q) ? pol(r.q2 || r.q) : '—'
    };
  }

  /* especificações das famílias das seções 03 a 09 (colunas do catálogo) */
  var ROT = { q: 'Encaixe quadrado', q2: 'Quadrado de saída', sx: 'Sextavado (porta-bits)', P: 'P – profundidade do sextavado', F: 'F – profundidade do furo',
    D: 'ø D', D1: 'ø D1 (lado da porca)', D2: 'ø D2 (lado do encaixe)', A: 'A – medida da ponta', L1: 'L1', L2: 'L2', paraf: 'Parafuso indicado',
    enc: 'Retenção do soquete', apl: 'Aplicação', rosca: 'Rosca' };
  var MM = { P: 1, F: 1, D: 1, D1: 1, D2: 1, A: 1, L1: 1, L2: 1 };
  function specs(fam, r) {
    var out = [];
    fam.cols.split(' ').forEach(function (k) {
      if (!ROT[k] || r[k] == null || r[k] === '' || r[k] === '—') return;
      if (k === 'q' || k === 'q2' || k === 'sx') return; // já aparecem no campo Encaixe
      if (k === 'rosca' && fam.perfil === 'prisioneiro') return;
      var lbl = ROT[k];
      if (fam.tipo === 'chave' && (k === 'L1' || k === 'L2')) lbl = k === 'L1' ? (/^chave-t/.test(fam.id) ? 'L1 – largura do cabo' : 'L1 – perna curta') : (/^chave-t/.test(fam.id) ? 'L2 – comprimento' : 'L2 – perna longa');
      out.push([lbl, (k === 'q' || k === 'q2' || k === 'sx') ? pol(r[k]) : r[k] + (MM[k] ? ' mm' : '')]);
    });
    return out;
  }

  function preencher(txt, v, esc) {
    return txt.replace(/#([A-Z]+)#/g, function (all, k) {
      if (!(k in v)) return all;
      var s = String(v[k]);
      return esc ? s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') : s;
    });
  }

  function carregar(path) {
    if (!cache[path]) {
      cache[path] = fetch(path + '?v=' + V).then(function (res) {
        if (!res.ok) throw new Error('Não encontrei ' + path);
        return res.text();
      });
    }
    return cache[path];
  }

  function svg(fam, r) {
    return carregar('cad/' + fam.id + '.svg').then(function (t) { return preencher(t, valores(fam, r), true); });
  }
  function dxf(fam, r) {
    return carregar('cad/' + fam.id + '.dxf').then(function (t) { return preencher(t, valores(fam, r), false); });
  }

  global.Cad = { svg: svg, dxf: dxf, valores: valores, rotulo: rotulo, encTxt: encTxt, br: br, pol: pol, specs: specs };
})(window);
