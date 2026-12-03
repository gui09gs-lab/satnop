(function () {
  'use strict';
  var FAM = window.PONTAS;
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var ITENS = [];
  FAM.forEach(function (f) { f.rows.forEach(function (r) { ITENS.push({ fam: f, row: r }); }); });
  var porRef = {};
  ITENS.forEach(function (it) { porRef[it.row.ref] = it; });

  /* ---------------------------------------------------------------- armazenamento */
  function ler(k, def) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : def; } catch (e) { return def; } }
  function gravar(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* sem armazenamento */ } }
  var sel = ler('satnop.sel', []).filter(function (r) { return porRef[r]; });
  var vend = ler('satnop.vend', { nome: 'Guilherme Gomes', emp: 'Comercial Feromax', email: 'gomes@feromax.com.br', zap: '(11) 99027-3096' });
  var cli = ler('satnop.cli', { empresa: '', contato: '', obs: '' });

  // seleção recebida por link (#s=REF1,REF2)
  (function () {
    var m = /[#&]s=([^&]+)/.exec(location.hash);
    if (!m) return;
    var refs = decodeURIComponent(m[1]).split('|').filter(function (r) { return porRef[r]; });
    if (refs.length) { sel = refs; gravar('satnop.sel', sel); }
  })();

  /* ---------------------------------------------------------------- seções do catálogo */
  var SECOES = [['pontas', 'Pontas e Bits', 'Ponteiras e Bits'], ['canhao', 'Ponteiras Canhão', 'Ponteiras Canhão'], ['adaptadores', 'Adaptadores', 'Adaptadores'],
    ['soquetes', 'Soquetes', 'Soquetes'], ['engates', 'Engates Rápidos', 'Engates Rápidos'], ['reducao', 'Redução e Junta', 'Redução e Junta Universal'],
    ['extensoes', 'Extensões', 'Extensões'], ['manuais', 'Ferramentas Manuais', 'Ferramentas Manuais']];
  var secSel = ler('satnop.sec', 'pontas');
  if (!SECOES.some(function (x) { return x[0] === secSel; })) secSel = 'pontas';
  var secEl = $('#secoes');
  SECOES.forEach(function (x) {
    var n = ITENS.filter(function (it) { return it.fam.secao === x[0]; }).length;
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'sec'; b.dataset.s = x[0];
    b.innerHTML = esc(x[1]) + ' <small>' + n + '</small>';
    b.addEventListener('click', function () { mudarSecao(x[0]); });
    secEl.appendChild(b);
  });
  function mudarSecao(s) {
    secSel = s; gravar('satnop.sec', s);
    $('#filtros').reset(); perfilSel = '';
    secEl.querySelectorAll('.sec').forEach(function (x) { x.setAttribute('aria-pressed', String(x.dataset.s === s)); });
    $('#titSec').textContent = SECOES.filter(function (x) { return x[0] === s; })[0][2];
    $('#fsTipo').hidden = s !== 'pontas';
    $('#lgPerfil').textContent = s === 'pontas' ? 'Perfil da ponta' : s === 'soquetes' ? 'Perfil do soquete' : 'Perfil';
    perfisEl.querySelectorAll('.perfil').forEach(function (x) {
      x.setAttribute('aria-pressed', 'false');
      var n = ITENS.filter(function (it) { return it.fam.secao === s && x.dataset.list.split(',').indexOf(it.fam.perfil) >= 0; }).length;
      x.hidden = !n; x.querySelector('small').textContent = n;
    });
    $('#fsPerfil').hidden = perfisEl.querySelectorAll('.perfil:not([hidden])').length < 2;
    var encs = {};
    ITENS.forEach(function (it) { if (it.fam.secao === s) { var e = encDeRow(it.fam, it.row); if (e) encs[e] = 1; } });
    var ks = Object.keys(encs).sort(function (a, b) { return ENC_ORD(a) - ENC_ORD(b); });
    opcoes($('#enc'), ks.map(function (k) { return [k, encLabel(k)]; }), 'Todos', '');
    $('#enc').closest('label').hidden = ks.length < 2;
    $('#paraf').closest('label').hidden = !ITENS.some(function (it) { return it.fam.secao === s && faixa(it.row, it.fam); });
    abertas = {}; grupoAberto = {};
    atualizar();
    window.scrollTo({ top: 0 });
  }
  var ENC_TXT = { 'sext-1/4': 'Sextavado 1/4"', 'sext-5/16': 'Sextavado 5/16"', 'sext-7/16': 'Sextavado 7/16"', 'sext-5mm': 'Sextavado 5 mm', 'sext-3mm': 'Sextavado 3 mm',
    'hios': 'Hios', 'automatico': 'Automático', 'rosca': 'Rosca', 'quadrado-8mm': 'Quadrado 8 mm' };
  function fracao(q) { var m = /^(?:(\d+)\.)?(\d+)\/(\d+)$/.exec(q); return m ? (+(m[1] || 0)) + m[2] / m[3] : parseFloat(q); }
  function ENC_ORD(k) { return k.indexOf('quad-') === 0 ? 100 + fracao(k.slice(5)) : Object.keys(ENC_TXT).indexOf(k); }
  function encLabel(k) { return k.indexOf('quad-') === 0 ? 'Quadrado ' + Cad.pol(k.slice(5)) : (ENC_TXT[k] || k); }
  function encDeRow(f, r) {
    if (f.cols) return r.q ? 'quad-' + r.q : (f.encaixe || '');
    return r.pol === '5/16"' ? 'sext-5/16' : f.encaixe;
  }

  /* ---------------------------------------------------------------- perfis */
  var PERFIS = [
    ['phillips', 'Phillips', ['phillips', 'combinada']], ['pozidriv', 'Pozidriv', ['pozidriv']],
    ['hexalobular', 'Torx', ['hexalobular']], ['hexalobular-furo', 'Torx c/ furo', ['hexalobular-furo']],
    ['pentalobular', 'Pentalobular', ['pentalobular']], ['allen', 'Allen', ['allen', 'allen-abaulado']],
    ['fenda', 'Fenda', ['fenda', 'combinada']], ['torqset', 'Torq Set', ['torqset']], ['triwing', 'Tri-Wing', ['triwing']],
    ['xzn', 'XZN', ['xzn']], ['suporte', 'Suporte', ['suporte']],
    ['sextavado-int', 'Sextavado', ['sextavado-int']], ['estriado-int', 'Estriado', ['estriado-int']], ['quadrado-int', 'Quadrado', ['quadrado-int']],
    ['hexalobular-int', 'Torx externo (E)', ['hexalobular-int']], ['ribe', 'Ribe', ['ribe']], ['hitorque', 'Hi-Torque', ['hitorque']], ['prisioneiro', 'Prisioneiro', ['prisioneiro']]
  ];
  function icone(p) {
    var c = 'currentColor', s = '<svg viewBox="-12 -12 24 24" aria-hidden="true">';
    if (p === 'phillips' || p === 'pozidriv') {
      s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><path d="M-2 -8h4v6h6v4h-6v6h-4v-6h-6v-4h6z" fill="' + c + '"/>';
      if (p === 'pozidriv') s += '<path d="M3.5 -3.5l3 -3M-3.5 -3.5l-3 -3M3.5 3.5l3 3M-3.5 3.5l-3 3" stroke="' + c + '" stroke-width="1.4"/>';
    } else if (p.indexOf('hexalobular') === 0 || p === 'pentalobular') {
      var n = p === 'pentalobular' ? 5 : 6, d = '';
      for (var i = 0; i <= 72; i++) { var a = i / 72 * Math.PI * 2, r = 10 * (1 - 0.26 * (0.5 - 0.5 * Math.cos(n * a))); d += (i ? 'L' : 'M') + (r * Math.cos(a)).toFixed(2) + ' ' + (r * Math.sin(a)).toFixed(2); }
      s += '<path d="' + d + 'Z" fill="' + c + '"/>';
      if (p !== 'hexalobular') s += '<circle r="2.6" fill="var(--azul)"/>';
    } else if (p === 'allen') s += '<path d="M10 0L5 8.66L-5 8.66L-10 0L-5 -8.66L5 -8.66Z" fill="' + c + '"/>';
    else if (p === 'fenda') s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><rect x="-8" y="-1.8" width="16" height="3.6" fill="' + c + '"/>';
    else if (p === 'torqset') s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><path d="M0 -1h8v3h-8zM1 0v8h-3v-8zM0 1h-8v-3h8zM-1 0v-8h3v8z" fill="' + c + '"/>';
    else if (p === 'triwing') s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><path d="M0 0L-2 -2.5L0 -9L2 -2.5ZM0 0L3.2 -0.5L7.8 4.5L1.2 3.2ZM0 0L-1.2 3.2L-7.8 4.5L-3.2 -0.5Z" fill="' + c + '"/>';
    else if (p === 'xzn') { var e = ''; for (var j = 0; j < 24; j++) { var b = j * Math.PI / 12, rr = j % 2 ? 7.8 : 10; e += (j ? 'L' : 'M') + (rr * Math.cos(b)).toFixed(2) + ' ' + (rr * Math.sin(b)).toFixed(2); } s += '<path d="' + e + 'Z" fill="' + c + '"/>'; }
    else if (p === 'sextavado-int') s += '<path d="M10 0L5 8.66L-5 8.66L-10 0L-5 -8.66L5 -8.66Z" fill="' + c + '"/><path d="M5.5 0L2.75 4.76L-2.75 4.76L-5.5 0L-2.75 -4.76L2.75 -4.76Z" fill="var(--azul)"/>';
    else if (p === 'estriado-int') { var st = ''; for (var q = 0; q < 24; q++) { var aa = q * Math.PI / 12, ra = q % 2 ? 4.6 : 6.2; st += (q ? 'L' : 'M') + (ra * Math.cos(aa)).toFixed(2) + ' ' + (ra * Math.sin(aa)).toFixed(2); } s += '<circle r="10" fill="' + c + '"/><path d="' + st + 'Z" fill="var(--azul)"/>'; }
    else if (p === 'quadrado-int') s += '<circle r="10" fill="' + c + '"/><rect x="-4.5" y="-4.5" width="9" height="9" fill="var(--azul)"/>';
    else if (p === 'ribe') { var rb = ''; for (var u = 0; u < 12; u++) { var ab = u * Math.PI / 6, rr2 = u % 2 ? 7 : 10; rb += (u ? 'L' : 'M') + (rr2 * Math.cos(ab)).toFixed(2) + ' ' + (rr2 * Math.sin(ab)).toFixed(2); } s += '<path d="' + rb + 'Z" fill="' + c + '"/>'; }
    else if (p === 'hitorque') s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><path d="M-7 -2.2a3 3 0 0 1 14 0v4.4a3 3 0 0 1 -14 0z" fill="' + c + '"/>';
    else if (p === 'prisioneiro') s += '<circle r="10" fill="none" stroke="' + c + '" stroke-width="1.6"/><circle r="5" fill="none" stroke="' + c + '" stroke-width="1.4" stroke-dasharray="2 1.4"/>';
    else if (p === 'suporte') s += '<circle r="10" fill="' + c + '"/><path d="M5 0L2.5 4.33L-2.5 4.33L-5 0L-2.5 -4.33L2.5 -4.33Z" fill="var(--azul)"/>';
    return s + '</svg>';
  }
  var perfilSel = '';
  var perfisEl = $('#perfis');
  PERFIS.forEach(function (p) {
    var n = ITENS.filter(function (it) { return p[2].indexOf(it.fam.perfil) >= 0; }).length;
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'perfil'; b.setAttribute('aria-pressed', 'false'); b.dataset.p = p[0]; b.dataset.list = p[2].join(',');
    b.innerHTML = '<span class="ico">' + icone(p[0]) + '</span><span>' + p[1] + '</span><small>' + n + '</small>';
    b.addEventListener('click', function () {
      perfilSel = perfilSel === p[0] ? '' : p[0];
      perfisEl.querySelectorAll('.perfil').forEach(function (x) { x.setAttribute('aria-pressed', String(x.dataset.p === perfilSel)); });
      $('#tam').value = ''; atualizar();
    });
    perfisEl.appendChild(b);
  });

  /* ---------------------------------------------------------------- parafuso */
  var PARAFS = ['M2', 'M2,5', 'M3', 'M3,5', 'M4', 'M4,5', 'M5', 'M6', 'M7', 'M8', 'M10', 'M12', 'M14', 'M16'];
  PARAFS.forEach(function (m) { var o = document.createElement('option'); o.value = m; o.textContent = m; $('#paraf').appendChild(o); });
  function faixa(row, fam) {
    if (fam.perfil === 'xzn' && /^M\d/.test(row.tam || '')) { var x = parseFloat(row.tam.slice(1)); return [x, x]; }
    if (!row.paraf) return null;
    var nums = (row.paraf.match(/\d+(?:,\d+)?/g) || []).map(function (n) { return parseFloat(n.replace(',', '.')); });
    if (!nums.length) return null;
    if (/até/i.test(row.paraf)) return [0, nums[0]];
    return [Math.min.apply(null, nums), Math.max.apply(null, nums)];
  }

  /* ---------------------------------------------------------------- filtros */
  function natural(a, b) {
    var na = parseFloat(String(a).replace(/[^\d,\.\/]/g, '').replace(',', '.')), nb = parseFloat(String(b).replace(/[^\d,\.\/]/g, '').replace(',', '.'));
    var fa = /\//.test(a), fb = /\//.test(b);
    if (fa !== fb) return fa ? 1 : -1;
    if (fa && fb) { na = eval_frac(a); nb = eval_frac(b); }
    if (isNaN(na) || isNaN(nb) || na === nb) return String(a).localeCompare(String(b), 'pt');
    return na - nb;
  }
  function valMed(t) {
    var s = String(t), m;
    if (/mm$/.test(s)) return [0, parseFloat(s.replace(',', '.'))];
    if ((m = /^(?:(\d+) )?(\d+)\/(\d+)"$/.exec(s))) return [1, (+(m[1] || 0)) + m[2] / m[3]];
    if ((m = /^(\d+)"$/.exec(s))) return [1, +m[1]];
    return null;
  }
  function cmpMed(a, b) {
    var x = valMed(a), y = valMed(b);
    if (x && y) return x[0] - y[0] || x[1] - y[1];
    return natural(a, b);
  }
  function eval_frac(s) { var m = /(\d+)\/(\d+)/.exec(s); return m ? +m[1] / +m[2] : NaN; }

  function filtrar(ignorar) {
    var q = $('#q').value.trim().toLowerCase().replace(/\s+/g, '');
    var tipo = (document.querySelector('input[name=tipo]:checked') || {}).value || '';
    var enc = $('#enc').value, tam = $('#tam').value, comp = $('#comp').value, paraf = $('#paraf').value;
    var pf = perfilSel ? PERFIS.filter(function (p) { return p[0] === perfilSel; })[0][2] : null;
    var pv = paraf ? parseFloat(paraf.slice(1).replace(',', '.')) : null;
    return ITENS.filter(function (it) {
      var f = it.fam, r = it.row;
      if (!q && f.secao !== secSel) return false;
      if (pf && pf.indexOf(f.perfil) < 0) return false;
      if (tipo && f.tipo !== tipo) return false;
      if (enc && encDeRow(f, r) !== enc) return false;
      if (ignorar !== 'tam' && tam && r.tam !== tam) return false;
      if (ignorar !== 'comp' && comp && String(r.L) !== comp) return false;
      if (pv != null) { var fx = faixa(r, f); if (!fx || pv < fx[0] - 0.001 || pv > fx[1] + 0.001) return false; }
      if (q) {
        var hay = (r.ref + '|' + r.tam + '|' + f.nome + '|' + Cad.rotulo(f, r) + '|' + (r.paraf || '')).toLowerCase().replace(/\s+/g, '');
        if (hay.indexOf(q) < 0) return false;
      }
      return true;
    });
  }

  function opcoes(selEl, valores, rotulo, atual) {
    selEl.innerHTML = '<option value="">' + rotulo + '</option>' + valores.map(function (v) {
      return '<option value="' + esc(v[0]) + '"' + (v[0] === atual ? ' selected' : '') + '>' + esc(v[1]) + '</option>';
    }).join('');
    if (atual && !valores.some(function (v) { return v[0] === atual; })) selEl.value = '';
  }

  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }

  /* ---------------------------------------------------------------- lista */
  var abertas = {};
  function atualizar() {
    var tamAtual = $('#tam').value, compAtual = $('#comp').value;
    var baseTam = filtrar('tam'), baseComp = filtrar('comp');
    var tams = {}; baseTam.forEach(function (it) { tams[it.row.tam] = 1; });
    var comps = {}; baseComp.forEach(function (it) { if (it.row.L != null) comps[it.row.L] = 1; });
    opcoes($('#tam'), Object.keys(tams).sort(cmpMed).map(function (t) { return [t, t]; }), 'Todas', tamAtual);
    opcoes($('#comp'), Object.keys(comps).sort(function (a, b) { return a - b; }).map(function (c) { return [c, c + ' mm']; }), 'Todos', compAtual);
    $('#parafHint').hidden = !$('#paraf').value;
    var res = filtrar();
    var grupos = [], idx = {};
    res.forEach(function (it) {
      if (!(it.fam.id in idx)) { idx[it.fam.id] = grupos.length; grupos.push({ fam: it.fam, rows: [] }); }
      grupos[idx[it.fam.id]].rows.push(it.row);
    });
    $('#resumo').innerHTML = '<b>' + res.length + '</b> ' + (res.length === 1 ? 'item' : 'itens') + ' em <b>' + grupos.length + '</b> ' + (grupos.length === 1 ? 'família' : 'famílias') +
      ($('#q').value.trim() ? ' · busca em todo o catálogo' : '');
    var html = grupos.map(function (g) { return cartao(g.fam, g.rows); }).join('');
    $('#lista').innerHTML = html || '<div class="empty">Nenhum item com esses filtros. Tente limpar algum filtro.</div>';
  }

  var ENC_BADGE = { 'sext-1/4': '1/4"', 'sext-5/16': '5/16"', 'sext-7/16': '7/16"', 'sext-5mm': '5 MM', 'sext-3mm': '3 MM', 'hios': 'HIOS', 'automatico': 'AUTO', 'rosca': 'ROSCA', 'quadrado-8mm': '8 MM' };
  function perfilBase(p) { return p === 'allen-abaulado' ? 'allen' : p === 'combinada' ? 'phillips' : p; }
  function lista(arr) { return arr.length > 1 ? arr.slice(0, -1).join(', ') + ' e ' + arr[arr.length - 1] : arr[0]; }
  function caracteristicas(f) {
    if (f.bullets) { var nb = f.bullets.slice(); if (f.obs) nb.push(f.obs); return nb; }
    var Ls = []; f.rows.forEach(function (r) { if (Ls.indexOf(r.L) < 0) Ls.push(r.L); });
    Ls.sort(function (a, b) { return a - b; });
    var b = ['Fabricado em aço especial para proporcionar maior resistência e durabilidade.',
      (Ls.length > 1 ? 'Comprimentos: ' : 'Comprimento: ') + lista(Ls.map(function (l) { return Cad.br(l) + ' mm'; })) + '.',
      'Encaixe ' + f.encaixeTxt.charAt(0).toLowerCase() + f.encaixeTxt.slice(1) + '.'];
    if (f.durezas) b.push('Disponível na dureza ' + lista(f.durezas.split(/,\s*/).map(function (d) { return '“' + d + '”'; })) + '.');
    if (f.normas) b.push(f.normas + '.');
    if (f.tipoEncaixe === 'C' || f.tipoEncaixe === 'E') b.push('Encaixe tipo ' + f.tipoEncaixe + '.');
    if (f.tipoEncaixe === 'C e E') b.push('Encaixe tipo C e E.');
    if (f.obs) b.push(f.obs);
    return b;
  }
  function faixaMedidas(f) {
    var t = []; f.rows.forEach(function (r) { var x = medTxt(f, r); if (t.indexOf(x) < 0) t.push(x); });
    if (f.cols && !/(^| )(med|larg)( |$)/.test(f.cols)) {
      var qs = []; f.rows.forEach(function (r) { if (r.q && qs.indexOf(r.q) < 0) qs.push(r.q); });
      if (!qs.length) return '1/4"';
      qs.sort(function (a, b) { return fracao(a) - fracao(b); });
      return Cad.pol(qs[0]) + (qs.length > 1 ? ' – ' + Cad.pol(qs[qs.length - 1]) : '');
    }
    if (f.perfil === 'fenda') { var ws = f.rows.map(function (r) { return r.larg; }); return Cad.br(Math.min.apply(null, ws)) + ' – ' + Cad.br(Math.max.apply(null, ws)) + ' mm'; }
    if (f.perfil === 'suporte') return '1/4"';
    t.sort(cmpMed);
    var mm = t.filter(function (x) { var v = valMed(x); return v && v[0] === 0; }), pol = t.filter(function (x) { var v = valMed(x); return v && v[0] === 1; });
    if (mm.length && pol.length && mm.length + pol.length === t.length) {
      return (mm.length > 1 ? mm[0].replace(' mm', '') + ' – ' + mm[mm.length - 1] : mm[0]) + ' · ' + (pol.length > 1 ? pol[0] + ' – ' + pol[pol.length - 1] : pol[0]);
    }
    return t.length > 1 ? t[0] + ' – ' + t[t.length - 1] : t[0];
  }
  function badges(f) {
    var out = [], encs = [];
    f.rows.forEach(function (r) { var e = encDeRow(f, r); if (e && encs.indexOf(e) < 0) encs.push(e); });
    encs.sort(function (a, b) { return ENC_ORD(a) - ENC_ORD(b); });
    encs.forEach(function (e) { out.push('<span class="badge' + (e.indexOf('sext') === 0 ? ' hex' : e.indexOf('quad') === 0 ? ' quad' : '') + '">' + (ENC_BADGE[e] || Cad.pol(e.slice(5))) + '</span>'); });
    var ic = icone(perfilBase(f.perfil));
    if (/<(path|circle|rect)/.test(ic)) out.push('<span class="badge" title="Perfil">' + ic + '</span>');
    if (f.perfil === 'combinada') out.push('<span class="badge">' + icone('fenda') + '</span>');
    return out.join('');
  }

  /* agrupa as referências que só mudam no comprimento (ex.: E6281… = PH1 em 50, 75, 89, 100 mm) */
  function chaveGrupo(r) {
    return [r.tam, r.pol, r.tipoEnc, r.rosca, r.dEncaixe, r.ponta, r.dHaste, r.larg, r.esp, r.dGuia, r.q, r.q2, r.sx, r.apl, r.enc, r.A, r.inch].join('|');
  }
  function agrupar(rows) {
    var gs = [], idx = {};
    rows.forEach(function (r) {
      var k = chaveGrupo(r);
      if (!(k in idx)) { idx[k] = gs.length; gs.push({ key: k, rows: [] }); }
      gs[idx[k]].rows.push(r);
    });
    gs.forEach(function (g) {
      g.rows.sort(function (x, y) { return (x.L || 0) - (y.L || 0); });
      if (g.rows.length === 1) { g.base = g.rows[0].ref; g.parcial = false; return; }
      var p = g.rows[0].ref;
      g.rows.forEach(function (r) { while (r.ref.indexOf(p) !== 0) p = p.slice(0, -1); });
      g.base = p.replace(/[\s]+$/, ''); g.parcial = true;
    });
    return gs;
  }
  var grupoAberto = {}, escolha = {};
  function lenTxt(r) { return r.L != null ? Cad.br(r.L) + ' mm' : r.ref; }
  function medTxt(f, r) { return Cad.rotulo(f, r).replace(/^Allen |^Fenda |^XZN |^Ribe |^Hi-Torque /, ''); }

  function painelEscolha(f, g, ncol) {
    var id = f.id + '§' + g.key;
    var ref = escolha[id] || (g.rows.length === 1 ? g.rows[0].ref : null);
    var Ls = g.rows.map(function (r) { return r.L; });
    var repete = Ls.some(function (l, i) { return Ls.indexOf(l) !== i; });
    var chips = g.rows.map(function (r) {
      return '<button type="button" class="len' + (r.ref === ref ? ' on' : '') + '" data-pick="' + esc(r.ref) + '" data-g="' + esc(id) + '">' + esc(repete ? r.ref + (r.L != null ? ' · ' + Cad.br(r.L) + ' mm' : '') : lenTxt(r)) + '</button>';
    }).join('');
    var res = '';
    if (ref) {
      var r = porRef[ref].row, on = sel.indexOf(ref) >= 0;
      res = '<div class="escolhido"><div><div class="esc-ref">' + esc(ref) + (r.conferir ? '<span class="warnmark" title="' + esc(r.conferir) + '">!</span>' : '') + '</div>' +
        '<div class="esc-info">' + esc(Cad.rotulo(f, r)) + (r.L != null ? ' · ' + Cad.br(r.L) + ' mm' : '') + (r.paraf ? ' · parafuso ' + esc(r.paraf) : '') + ' · ' + esc(r.peso || '—') + ' kg</div></div>' +
        '<div class="esc-acts"><button type="button" class="btn small" data-open="' + esc(ref) + '">Ver ficha e desenho</button>' +
        '<button type="button" class="btn small ghost" data-addbtn="' + esc(ref) + '">' + (on ? '✓ Na seleção' : '+ Adicionar à seleção') + '</button>' +
        '<button type="button" class="btn small ghost" data-pdf="' + esc(ref) + '">PDF</button></div></div>';
    } else {
      res = '<p class="hint">Toque no comprimento para ver a referência.</p>';
    }
    return '<tr class="exp"><td colspan="' + ncol + '"><div class="painel"><div class="lbl">' + (g.rows.length < 2 ? 'Referência' : repete ? 'Escolha a referência' : 'Escolha o comprimento' + (f.tipo === 'chave' ? ' (L2)' : '')) + '</div><div class="lens">' + chips + '</div>' + res + '</div></td></tr>';
  }

  function cartao(f, rows) {
    var LIM = 12, aberta = abertas[f.id];
    var cols = colunas(f);
    var gs = agrupar(rows);
    var ncol = cols.length + 3;
    var trs = gs.slice(0, aberta ? gs.length : LIM).map(function (g) {
      var r0 = g.rows[0], id = f.id + '§' + g.key, open = grupoAberto[f.id] === g.key;
      var nSel = g.rows.filter(function (r) { return sel.indexOf(r.ref) >= 0; }).length;
      var tr = '<tr class="grp' + (open ? ' open' : '') + '" data-grp="' + esc(g.key) + '" data-fam="' + f.id + '" aria-expanded="' + open + '">' +
        '<td class="ref">' + esc(g.base) + (g.parcial ? '<span class="dots">…</span>' : '') + '</td>' +
        cols.map(function (c, i) { return '<td' + (i ? ' data-c="' + esc(c[0]) + '"' : '') + '>' + esc(c[1](r0)) + '</td>'; }).join('') +
        '<td class="lens-mini">' + g.rows.map(function (r) { return Cad.br(r.L); }).filter(function (x, i, a) { return a.indexOf(x) === i; }).join(' · ') + '</td>' +
        '<td class="act">' + (nSel ? '<span class="nsel">' + nSel + '</span>' : '') + '<span class="chev" aria-hidden="true">▾</span></td></tr>';
      return tr + (open ? painelEscolha(f, g, ncol) : '');
    }).join('');
    return '<article class="fam" id="fam-' + f.id + '"><div class="fam-head"><div><h2>' + esc(f.nome) + '</h2><div class="badges">' + badges(f) + '</div></div>' +
      '<span class="pag">Catálogo pág. ' + String(f.pag).padStart(2, '0') + '</span></div>' +
      '<div class="fam-body"><ul class="feat">' + caracteristicas(f).map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') + '</ul>' +
      '<div class="foto"><img src="' + f.foto + '" alt="' + esc(f.nome) + '" loading="lazy"><span class="faixa-med">' + esc(faixaMedidas(f)) + '</span></div></div>' +
      '<div class="tbl"><table><thead><tr><th>Referência</th>' + cols.map(function (c) { return '<th>' + c[0] + '</th>'; }).join('') + '<th>' + (f.tipo === 'chave' ? 'L2 (mm)' : 'Comprimentos (mm)') + '</th><th></th></tr></thead><tbody>' + trs + '</tbody></table></div>' +
      (gs.length > LIM ? '<button type="button" class="more" data-more="' + f.id + '">' + (aberta ? 'Mostrar menos' : 'Ver todas as ' + gs.length + ' medidas') + '</button>' : '') +
      '</article>';
  }

  var COL_ROT = { q: 'Encaixe', q2: 'Saída', sx: 'Sextavado', P: 'P', F: 'F', D: 'ø D', D1: 'ø D1', D2: 'ø D2', A: 'A', L1: 'L1', paraf: 'Parafuso', enc: 'Retenção', apl: 'Aplicação', rosca: 'Rosca' };
  function colunas(f) {
    var br = Cad.br, c = [['Medida', function (r) { return medTxt(f, r); }]];
    if (f.cols) {
      var temMed = /(^| )(med|larg)( |$)/.test(f.cols);
      f.cols.split(' ').forEach(function (k) {
        if (!COL_ROT[k]) return;
        if ((k === 'q' || k === 'q2' || k === 'sx') && (!temMed || f.rows.every(function (r) { return r[k] === f.rows[0][k]; }))) return;
        if (k === 'rosca' && f.perfil === 'prisioneiro') return;
        if (!f.rows.some(function (r) { return r[k] && r[k] !== '—'; })) return;
        c.push([COL_ROT[k], function (r) { var v = r[k]; return v == null || v === '' ? '—' : (k === 'q' || k === 'q2' || k === 'sx') ? Cad.pol(v) : v; }]);
      });
      return c;
    }
    if (f.rows.some(function (r) { return r.paraf; })) c.push(['Parafuso', function (r) { return r.paraf || '—'; }]);
    if (f.rows.some(function (r) { return r.dPonta; })) c.push(['ø ponta', function (r) { return br(r.dPonta, 2); }]);
    if (f.rows.some(function (r) { return r.dHaste; })) c.push(['ø haste', function (r) { return br(r.dHaste, 1); }]);
    if (f.rows.some(function (r) { return r.dEncaixe; })) c.push(['ø encaixe', function (r) { return br(r.dEncaixe, 1); }]);
    if (f.rows.some(function (r) { return r.pol; })) c.push(['Encaixe', function (r) { return r.pol + (r.tipoEnc ? ' ' + r.tipoEnc : ''); }]);
    if (f.rows.some(function (r) { return r.rosca; })) c.push(['Rosca', function (r) { return r.rosca; }]);
    return c;
  }

  function redesenhar(famId) {
    var it = FAM.filter(function (f) { return f.id === famId; })[0];
    var el = document.getElementById('fam-' + famId);
    if (!el) return;
    var rows = filtrar().filter(function (x) { return x.fam.id === famId; }).map(function (x) { return x.row; });
    var tmp = document.createElement('div'); tmp.innerHTML = cartao(it, rows);
    el.replaceWith(tmp.firstChild);
  }

  $('#lista').addEventListener('click', function (e) {
    var t;
    if ((t = e.target.closest('[data-pick]'))) { escolha[t.dataset.g] = t.dataset.pick; redesenhar(t.dataset.g.split('§')[0]); return; }
    if ((t = e.target.closest('[data-open]'))) { abrir(t.dataset.open); return; }
    if ((t = e.target.closest('[data-addbtn]'))) { alternar(t.dataset.addbtn); redesenhar(porRef[t.dataset.addbtn].fam.id); return; }
    if ((t = e.target.closest('[data-pdf]'))) { (async function (b) { var f = await fazerPdf([porRef[b.dataset.pdf]], b); if (f) baixar(f); })(t); return; }
    if ((t = e.target.closest('[data-more]'))) { abertas[t.dataset.more] = !abertas[t.dataset.more]; atualizar(); return; }
    if ((t = e.target.closest('tr.grp'))) {
      var fam = t.dataset.fam, k = t.dataset.grp;
      grupoAberto[fam] = grupoAberto[fam] === k ? null : k;
      redesenhar(fam);
    }
  });

  ['#q', '#enc', '#tam', '#comp', '#paraf'].forEach(function (s) { $(s).addEventListener('input', atualizar); });
  document.querySelectorAll('input[name=tipo]').forEach(function (r) { r.addEventListener('change', atualizar); });
  $('#limpar').addEventListener('click', function () { $('#q').value = ''; mudarSecao(secSel); });
  $('#btnFiltros').addEventListener('click', function () {
    var f = $('#filtros'), fechado = f.classList.toggle('closed');
    this.setAttribute('aria-expanded', String(!fechado));
  });
  if (window.matchMedia('(max-width:900px)').matches) $('#filtros').classList.add('closed');

  /* ---------------------------------------------------------------- seleção */
  function alternar(ref) {
    var i = sel.indexOf(ref);
    if (i >= 0) sel.splice(i, 1); else sel.push(ref);
    gravar('satnop.sel', sel);
    contar();
    document.querySelectorAll('[data-add="' + CSS.escape(ref) + '"]').forEach(function (b) {
      var on = sel.indexOf(ref) >= 0;
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '✓' : '+'; b.title = on ? 'Na seleção' : 'Adicionar à seleção';
    });
    if (det.open && atualRef === ref) botaoDet();
    if (sheet.open) listaSel();
  }
  function contar() { $('#selCount').textContent = sel.length; }

  var sheet = $('#sheet');
  $('#btnSel').addEventListener('click', function () { listaSel(); sheet.showModal(); });
  function listaSel() {
    var el = $('#selList');
    if (!sel.length) { el.innerHTML = '<div class="sel-empty">Nenhuma ponta selecionada. Use o botão + na lista ou no detalhe da ponta.</div>'; }
    else el.innerHTML = sel.map(function (ref) {
      var it = porRef[ref], f = it.fam, r = it.row;
      return '<div class="sel-item"><img src="' + f.foto + '" alt=""><div><b>' + esc(ref) + '</b><small>' + esc(f.nome) + ' · ' + esc(Cad.rotulo(f, r)) + (r.L != null ? ' · ' + Cad.br(r.L) + ' mm' : '') + '</small></div>' +
        '<button type="button" class="btn ghost small" data-rem="' + esc(ref) + '">Remover</button></div>';
    }).join('');
    ['selPdf', 'selShare', 'selLink', 'selClear'].forEach(function (id) { $('#' + id).disabled = !sel.length; });
    $('#selStatus').textContent = '';
  }
  $('#selList').addEventListener('click', function (e) { var b = e.target.closest('[data-rem]'); if (b) alternar(b.dataset.rem); });
  $('#selClear').addEventListener('click', function () { sel = []; gravar('satnop.sel', sel); contar(); atualizar(); listaSel(); });
  $('#selLink').addEventListener('click', function () {
    var url = location.href.split('#')[0] + '#s=' + encodeURIComponent(sel.join('|'));
    var ok = function () { $('#selStatus').textContent = 'Link copiado. Quem abrir verá esta mesma seleção.'; };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok, function () { prompt('Copie o link:', url); });
    else prompt('Copie o link:', url);
  });

  // dados do cliente e do vendedor
  var campos = { cliEmpresa: [cli, 'empresa', 'satnop.cli'], cliContato: [cli, 'contato', 'satnop.cli'], cliObs: [cli, 'obs', 'satnop.cli'],
    vNome: [vend, 'nome', 'satnop.vend'], vEmp: [vend, 'emp', 'satnop.vend'], vEmail: [vend, 'email', 'satnop.vend'], vZap: [vend, 'zap', 'satnop.vend'] };
  Object.keys(campos).forEach(function (id) {
    var c = campos[id], el = $('#' + id);
    el.value = c[0][c[1]] || '';
    el.addEventListener('input', function () { c[0][c[1]] = el.value; gravar(c[2], c[0]); });
  });

  /* ---------------------------------------------------------------- PDF */
  function nomeArquivo(itens) {
    var base = itens.length === 1 ? 'Ficha tecnica ' + itens[0].row.ref : 'Ficha tecnica pontas' + (cli.empresa ? ' ' + cli.empresa : '');
    return base.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^A-Za-z0-9 ._-]/g, '-').replace(/\s+/g, ' ').trim() + '.pdf';
  }
  async function fazerPdf(itens, botao, status) {
    var txt = botao.textContent;
    botao.disabled = true; botao.textContent = 'Gerando…';
    try {
      var blob = await Pdf.gerar(itens, cli, vend);
      return new File([blob], nomeArquivo(itens), { type: 'application/pdf' });
    } catch (err) {
      console.error(err);
      if (status) status.textContent = 'Não consegui gerar o PDF: ' + err.message;
      return null;
    } finally { botao.disabled = false; botao.textContent = txt; }
  }
  function baixar(file) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(file); a.download = file.name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }
  var podeCompartilhar = !!(navigator.canShare && navigator.canShare({ files: [new File(['x'], 'x.pdf', { type: 'application/pdf' })] }));
  $('#selShare').hidden = !podeCompartilhar;
  $('#detShare').hidden = !podeCompartilhar;
  async function compartilhar(file) {
    try { await navigator.share({ files: [file], title: file.name.replace('.pdf', ''), text: 'Ficha técnica – Grupo Feromax' }); }
    catch (e) { if (e.name !== 'AbortError') baixar(file); }
  }
  function itensSel() { return sel.map(function (r) { return porRef[r]; }); }
  $('#selPdf').addEventListener('click', async function () {
    var f = await fazerPdf(itensSel(), this, $('#selStatus'));
    if (f) { baixar(f); $('#selStatus').textContent = 'PDF gerado: ' + f.name; }
  });
  $('#selShare').addEventListener('click', async function () { var f = await fazerPdf(itensSel(), this, $('#selStatus')); if (f) compartilhar(f); });

  /* ---------------------------------------------------------------- detalhe */
  var det = $('#det'), atualRef = null;
  document.querySelectorAll('[data-close]').forEach(function (b) { b.addEventListener('click', function () { b.closest('dialog').close(); }); });
  [det, sheet].forEach(function (d) { d.addEventListener('click', function (e) { if (e.target === d) d.close(); }); });

  function abrir(ref) {
    var it = porRef[ref], f = it.fam, r = it.row;
    atualRef = ref;
    $('#detFam').textContent = f.nome;
    $('#detTitle').textContent = r.ref + '  ·  ' + Cad.rotulo(f, r) + (r.L != null ? '  ·  ' + Cad.br(r.L) + ' mm' : '');
    $('#detImg').src = f.foto; $('#detImg').alt = f.nome;
    var v = Cad.valores(f, r);
    var specs = [['Referência', r.ref], ['Medida', Cad.rotulo(f, r)]];
    if (!f.cols || /(^| )L( |$)/.test(f.cols)) specs.push(['Comprimento', v.L + ' mm']);
    specs.push(['Encaixe', v.ENC]);
    if (f.cols) specs = specs.concat(Cad.specs(f, r));
    if (r.paraf && !f.cols) specs.push(['Parafuso', r.paraf]);
    if (r.dPonta) specs.push(['ø ponta', v.DP + ' mm']);
    if (r.dHaste) specs.push(['ø haste', v.DH + ' mm']);
    if (r.larg) specs.push(['Lâmina', v.LARG + ' x ' + v.ESP + ' mm']);
    if (r.ponta && f.encaixe === 'hios') specs.push(['Ponta', r.ponta + ' mm']);
    if (r.dExt) specs.push(['ø externo', v.DX + ' mm']);
    if (r.dGuia) specs.push(['ø guia D2', v.DG + ' mm']);
    if (f.durezas) specs.push(['Durezas disponíveis', f.durezas]);
    if (f.normas) specs.push(['Normas', f.normas]);
    specs.push(['Peso', (r.peso || '—') + ' kg']);
    $('#detSpecs').innerHTML = '<tbody>' + specs.map(function (s) { return '<tr><th>' + esc(s[0]) + '</th><td>' + esc(s[1]) + '</td></tr>'; }).join('') + '</tbody>';
    $('#detFeat').innerHTML = caracteristicas(f).filter(function (b, i) { return f.bullets || i !== 1; }).map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('');
    var notes = [];
    if (f.obs) notes.push('<p>' + esc(f.obs) + '</p>');
    if (r.conferir) notes.push('<p class="note-warn"><b>Referência a conferir:</b> ' + esc(r.conferir) + '</p>');
    $('#detNotes').innerHTML = notes.join('');
    $('#detIrmaos').innerHTML = f.rows.map(function (x) {
      return '<button type="button" class="chip" data-ir="' + esc(x.ref) + '"' + (x.ref === ref ? ' aria-current="true"' : '') + '>' + esc(medTxt(f, x) + (x.L != null ? ' · ' + Cad.br(x.L) : '')) + '</button>';
    }).join('');
    $('#detDraw').innerHTML = '<div class="hint" style="padding:16px">Carregando desenho…</div>';
    Cad.svg(f, r).then(function (s) { if (atualRef === ref) $('#detDraw').innerHTML = s.replace('width="297mm" height="210mm"', ''); },
      function () { $('#detDraw').innerHTML = '<div class="hint" style="padding:16px">Desenho indisponível offline.</div>'; });
    botaoDet();
    if (!det.open) det.showModal();
    $('.det-body', det).scrollTop = 0;
  }
  function botaoDet() {
    var on = sel.indexOf(atualRef) >= 0;
    $('#detAdd').textContent = on ? '✓ Na seleção (remover)' : 'Adicionar à seleção';
    $('#detAdd').classList.toggle('ghost', on);
  }
  $('#detIrmaos').addEventListener('click', function (e) { var b = e.target.closest('[data-ir]'); if (b) abrir(b.dataset.ir); });
  $('#detAdd').addEventListener('click', function () { alternar(atualRef); });
  $('#detPdf').addEventListener('click', async function () { var f = await fazerPdf([porRef[atualRef]], this); if (f) baixar(f); });
  $('#detShare').addEventListener('click', async function () { var f = await fazerPdf([porRef[atualRef]], this); if (f) compartilhar(f); });
  $('#detDxf').addEventListener('click', function () {
    var it = porRef[atualRef];
    Cad.dxf(it.fam, it.row).then(function (t) {
      baixar(new File([t], 'Desenho ' + it.row.ref.replace(/[^A-Za-z0-9 ._-]/g, '-') + '.dxf', { type: 'application/dxf' }));
    });
  });

  contar();
  // seleção recebida por link: abre na seção do primeiro item
  if (/[#&]s=/.test(location.hash) && sel.length) secSel = porRef[sel[0]].fam.secao;
  mudarSecao(secSel);
})();
