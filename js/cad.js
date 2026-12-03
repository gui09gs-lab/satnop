/* Desenhos técnicos em CAD: um desenho-modelo por família (cad/<familia>.svg e .dxf),
   gerado do modelo 3D da medida principal. As cotas são campos #CHAVE# que recebem
   os valores de cada referência. */
(function (global) {
  'use strict';
  var HEX_S = { 'sext-1/4': 6.35, 'sext-5/16': 7.94, 'sext-7/16': 11.11, 'sext-5mm': 5, 'sext-3mm': 3 };
  var cache = {};
  var V = '202612031754';

  function br(n, d) {
    if (n == null || n === '' || isNaN(n)) return '—';
    var s = d == null ? String(Math.round(n * 100) / 100) : Number(n).toFixed(d);
    return s.replace('.', ',');
  }
  function encDe(fam, r) { return r.pol === '5/16"' ? 'sext-5/16' : fam.encaixe; }

  function rotulo(fam, r) {
    var p = fam.perfil;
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
    var mm = r.mm != null ? (r.tam.indexOf('"') > 0 ? r.tam + ' (' + br(r.mm, 2) + ')' : br(r.mm)) : '—';
    return {
      L: br(r.L), S: S ? br(S, 2) : '—', ROT: rotulo(fam, r), REF: r.ref, ENC: encTxt(fam, r), PESO: r.peso || '—',
      DP: br(r.dPonta, 2), DH: br(r.dHaste, 1), DE: br(r.dEncaixe, 1), DX: br(r.dExt, 1), DG: br(r.dGuia, 1),
      LARG: br(r.larg, 1), ESP: br(r.esp, 1), MM: mm, ROSCA: r.rosca || '—', NL: nl, ND: nd
    };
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

  global.Cad = { svg: svg, dxf: dxf, valores: valores, rotulo: rotulo, encTxt: encTxt, br: br };
})(window);
