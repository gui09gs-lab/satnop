/* Geração da ficha técnica em PDF (jsPDF + svg2pdf, tudo no navegador). */
(function (global) {
  'use strict';
  var AZUL = [0, 87, 255], INK = [20, 32, 43], MUTED = [90, 103, 116], LINE = [214, 221, 228], SUNK = [245, 247, 249];
  var imgCache = {};

  function dataURL(src) {
    if (!imgCache[src]) {
      imgCache[src] = fetch(src).then(function (r) { return r.blob(); }).then(function (b) {
        return new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res(fr.result); }; fr.readAsDataURL(b); });
      }).then(function (url) {
        return new Promise(function (res) { var im = new Image(); im.onload = function () { res({ url: url, w: im.naturalWidth, h: im.naturalHeight }); }; im.src = url; });
      });
    }
    return imgCache[src];
  }

  function hoje() {
    var d = new Date();
    return ('0' + d.getDate()).slice(-2) + '/' + ('0' + (d.getMonth() + 1)).slice(-2) + '/' + d.getFullYear();
  }

  function fit(img, maxW, maxH) {
    var r = Math.min(maxW / img.w, maxH / img.h);
    return { w: img.w * r, h: img.h * r };
  }

  function cabecalho(doc, logo, W, titulo, sub) {
    var s = fit(logo, 46, 9);
    doc.addImage(logo.url, 'PNG', 14, 12, s.w, s.h);
    doc.setFont('helvetica', 'bold'); doc.setFontSize(9); doc.setTextColor.apply(doc, AZUL);
    doc.text('FICHA TÉCNICA', W - 14, 15, { align: 'right' });
    doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor.apply(doc, MUTED);
    doc.text(sub || ('Emitida em ' + hoje()), W - 14, 20, { align: 'right' });
    doc.setDrawColor.apply(doc, AZUL); doc.setLineWidth(0.6); doc.line(14, 25, W - 14, 25);
    if (titulo) {
      doc.setFont('helvetica', 'bold'); doc.setFontSize(20); doc.setTextColor.apply(doc, INK);
      doc.text(titulo, 14, 36);
    }
  }

  function rodape(doc, W, H, vend, pag, total) {
    doc.setDrawColor.apply(doc, LINE); doc.setLineWidth(0.3); doc.line(14, H - 16, W - 14, H - 16);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(8); doc.setTextColor.apply(doc, MUTED);
    var partes = [vend.nome, vend.emp, vend.email, vend.zap ? 'WhatsApp ' + vend.zap : ''].filter(Boolean);
    doc.text(partes.join('  ·  '), 14, H - 10.5);
    doc.text('Página ' + pag + ' de ' + total, W - 14, H - 10.5, { align: 'right' });
  }

  function tabela(doc, x, y, w, linhas, opt) {
    opt = opt || {};
    var lh = opt.lh || 7.2, kw = opt.kw || w * 0.42;
    linhas.forEach(function (l, i) {
      if (i % 2 === 0) { doc.setFillColor.apply(doc, SUNK); doc.rect(x, y + i * lh, w, lh, 'F'); }
      doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.setTextColor.apply(doc, MUTED);
      doc.text(l[0], x + 3, y + i * lh + lh * 0.66);
      doc.setFont('helvetica', i === 0 && opt.boldFirst ? 'bold' : 'normal'); doc.setFontSize(i === 0 && opt.boldFirst ? 11 : 9.5); doc.setTextColor.apply(doc, INK);
      var v = doc.splitTextToSize(String(l[1]), w - kw - 4);
      doc.text(v[0], x + kw, y + i * lh + lh * 0.66);
    });
    doc.setDrawColor.apply(doc, LINE); doc.setLineWidth(0.3); doc.rect(x, y, w, linhas.length * lh);
    return y + linhas.length * lh;
  }

  function especificacoes(fam, r) {
    var v = Cad.valores(fam, r);
    if (fam.cols) {
      var n = [['Referência', r.ref], ['Produto', fam.nome], ['Medida', Cad.rotulo(fam, r)]];
      if (/(^| )L( |$)/.test(fam.cols)) n.push(['Comprimento total', v.L + ' mm']);
      n.push(['Encaixe', v.ENC]);
      n = n.concat(Cad.specs(fam, r));
      n.push(['Peso', (r.peso || '—') + ' kg']);
      return n;
    }
    var l = [['Referência', r.ref], ['Produto', fam.nome], ['Medida', Cad.rotulo(fam, r)], ['Comprimento total', v.L + ' mm'], ['Encaixe', v.ENC]];
    if (r.paraf) l.push(['Parafuso indicado', r.paraf]);
    if (r.dPonta) l.push(['ø da ponta', v.DP + ' mm']);
    if (r.dHaste) l.push(['ø da haste', v.DH + ' mm']);
    if (r.larg) l.push(['Lâmina (larg. x esp.)', v.LARG + ' x ' + v.ESP + ' mm']);
    if (r.mm != null) l.push(['Medida do sextavado', r.tam.indexOf('"') > 0 ? r.tam + ' (' + Cad.br(r.mm, 2) + ' mm)' : v.MM + ' mm']);
    if (r.rosca && fam.encaixe === 'rosca') l.push(['Rosca do encaixe', r.rosca]);
    if (r.ponta && fam.encaixe === 'hios') l.push(['Ponta (ø x comprimento)', r.ponta + ' mm']);
    if (r.dExt) l.push(['ø externo', v.DX + ' mm']);
    if (r.dGuia) l.push(['ø interno da guia (D2)', v.DG + ' mm']);
    if (fam.durezas) l.push(['Durezas disponíveis', fam.durezas]);
    if (fam.normas) l.push(['Normas', fam.normas]);
    l.push(['Peso', (r.peso || '—') + ' kg']);
    return l;
  }

  var DUREZA = {
    X: '"X" – dureza alta: a mais usada; ótima resistência ao desgaste com boa tenacidade.',
    I: '"I" – dureza intermediária: boa resistência ao desgaste com ótima tenacidade (torques mais altos, com impacto).',
    R: '"R" – dureza baixa: ótima tenacidade; manutenção e máquinas de impacto.'
  };

  async function svgNoPdf(doc, svgText, x, y, w, h) {
    var stage = document.getElementById('pdfStage');
    stage.innerHTML = svgText.replace(/\s*→\s*/g, ' &gt; ');
    var el = stage.querySelector('svg');
    el.setAttribute('width', '1123'); el.setAttribute('height', '794');
    await doc.svg(el, { x: x, y: y, width: w, height: h });
    stage.innerHTML = '';
  }

  async function gerar(itens, cli, vend) {
    var jsPDF = global.jspdf.jsPDF;
    var doc = new jsPDF({ unit: 'mm', format: 'a4', orientation: 'portrait', compress: true });
    // a fonte padrão do PDF não tem a seta: troca por ">"
    var textoOrig = doc.text.bind(doc);
    var limpa = function (t) { return typeof t === 'string' ? t.replace(/\s*→\s*/g, ' > ') : Array.isArray(t) ? t.map(limpa) : t; };
    doc.text = function (t) { var a = Array.prototype.slice.call(arguments); a[0] = limpa(t); return textoOrig.apply(null, a); };
    var logo = await dataURL('img/logo-feromax.png');
    var total = (itens.length > 1 ? 1 : 0) + itens.length * 2;
    var pag = 0;
    var W = 210, H = 297;
    var primeira = true;

    function novaPagina(orient) {
      if (!primeira) doc.addPage('a4', orient);
      primeira = false;
      pag++;
    }

    if (itens.length > 1) {
      novaPagina('portrait');
      cabecalho(doc, logo, W, 'Seleção de pontas e bits');
      var y = 44;
      doc.setFont('helvetica', 'normal'); doc.setFontSize(10); doc.setTextColor.apply(doc, INK);
      if (cli.empresa || cli.contato) {
        doc.text([cli.empresa ? 'Cliente: ' + cli.empresa : '', cli.contato ? 'A/C: ' + cli.contato : ''].filter(Boolean).join('   ·   '), 14, y); y += 7;
      }
      if (cli.obs) { var ob = doc.splitTextToSize('Observações: ' + cli.obs, W - 28); doc.text(ob, 14, y); y += ob.length * 5 + 3; }
      // tabela resumo
      var cols = [['Referência', 14, 30], ['Produto', 44, 70], ['Medida', 114, 34], ['L (mm)', 148, 16], ['Encaixe', 164, 32]];
      doc.setFillColor.apply(doc, AZUL); doc.rect(14, y, W - 28, 8, 'F');
      doc.setFont('helvetica', 'bold'); doc.setFontSize(8.5); doc.setTextColor(255, 255, 255);
      cols.forEach(function (c) { doc.text(c[0], c[1] + 2, y + 5.4); });
      y += 8;
      itens.forEach(function (it, i) {
        if (y > H - 30) { rodape(doc, W, H, vend, pag, total); novaPagina('portrait'); cabecalho(doc, logo, W, null); y = 32; }
        var fam = it.fam, r = it.row;
        var vals = [r.ref, fam.nome, Cad.rotulo(fam, r), Cad.br(r.L), Cad.encTxt(fam, r)];
        if (i % 2) { doc.setFillColor.apply(doc, SUNK); doc.rect(14, y, W - 28, 7.5, 'F'); }
        doc.setFontSize(8.5);
        vals.forEach(function (v, k) {
          doc.setFont('helvetica', k === 0 ? 'bold' : 'normal'); doc.setTextColor.apply(doc, k === 0 ? AZUL : INK);
          doc.text(doc.splitTextToSize(String(v), cols[k][2] - 3)[0], cols[k][1] + 2, y + 5);
        });
        y += 7.5;
      });
      doc.setDrawColor.apply(doc, LINE); doc.line(14, y, W - 14, y);
      doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor.apply(doc, MUTED);
      doc.text('A seguir: ficha e desenho técnico de cada item.', 14, y + 7);
      rodape(doc, W, H, vend, pag, total);
    }

    for (var i = 0; i < itens.length; i++) {
      var fam = itens[i].fam, r = itens[i].row;
      // página 1: ficha
      novaPagina('portrait');
      cabecalho(doc, logo, W, r.ref, (cli.empresa ? 'Para ' + cli.empresa + '  ·  ' : '') + 'Emitida em ' + hoje());
      doc.setFont('helvetica', 'normal'); doc.setFontSize(12); doc.setTextColor.apply(doc, MUTED);
      doc.text(doc.splitTextToSize(fam.nome + '  ·  ' + Cad.rotulo(fam, r) + (r.L != null ? '  ·  ' + Cad.br(r.L) + ' mm' : ''), W - 28)[0], 14, 43);
      // foto
      var foto = await dataURL(fam.foto);
      doc.setFillColor(232, 237, 241); doc.roundedRect(14, 50, 78, 70, 2, 2, 'F');
      var fs = fit(foto, 70, 62);
      doc.addImage(foto.url, 'JPEG', 14 + (78 - fs.w) / 2, 50 + (70 - fs.h) / 2, fs.w, fs.h);
      var yT = tabela(doc, 98, 50, W - 112, especificacoes(fam, r), { boldFirst: true, lh: 6.6, kw: 44 });
      var y2 = Math.max(yT, 120) + 9;
      doc.setFont('helvetica', 'bold'); doc.setFontSize(10.5); doc.setTextColor.apply(doc, INK);
      doc.text('Características', 14, y2); y2 += 6;
      doc.setFont('helvetica', 'normal'); doc.setFontSize(9.5);
      var bul = fam.bullets ? fam.bullets.slice() : ['Fabricado em aço especial para proporcionar maior resistência e durabilidade.'];
      if (!fam.bullets && (fam.tipoEncaixe === 'C' && !r.tipoEnc || r.tipoEnc === 'C')) bul.push('Encaixe tipo C: friso estreito para retenção no anel do adaptador (bits para uso no adaptador).');
      if (!fam.bullets && (fam.tipoEncaixe === 'E' && !r.tipoEnc || r.tipoEnc === 'E')) bul.push('Encaixe tipo E: friso largo para retenção na esfera da parafusadeira (uso direto na parafusadeira).');
      if (fam.durezas) fam.durezas.split(/,\s*/).forEach(function (d) { if (DUREZA[d]) bul.push('Dureza ' + DUREZA[d]); });
      if (fam.obs) bul.push(fam.obs);
      if (fam.perfil === 'phillips' || fam.perfil === 'pozidriv') bul.push('Não use ponta Phillips em parafuso Pozidriv nem o contrário: isso desgasta e quebra a ponta.');
      bul.forEach(function (b) {
        var t = doc.splitTextToSize(b, W - 34);
        doc.setFillColor.apply(doc, AZUL); doc.circle(16, y2 - 1.2, 0.8, 'F');
        doc.text(t, 20, y2); y2 += t.length * 4.8 + 1.6;
      });
      if (cli.obs && itens.length === 1) {
        y2 += 3; doc.setFont('helvetica', 'bold'); doc.text('Observações', 14, y2); y2 += 5.5;
        doc.setFont('helvetica', 'normal'); var o = doc.splitTextToSize(cli.obs, W - 28); doc.text(o, 14, y2); y2 += o.length * 4.8;
      }
      // miniatura do desenho
      var svgTxt = await Cad.svg(fam, r);
      var ty = Math.min(Math.max(y2 + 6, 190), H - 20 - 92);
      doc.setFont('helvetica', 'bold'); doc.setFontSize(10.5); doc.text('Desenho técnico', 14, ty - 2);
      await svgNoPdf(doc, svgTxt, 14, ty, 130, 91.9);
      doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor.apply(doc, MUTED);
      doc.text(doc.splitTextToSize('Desenho completo na próxima página. Arquivo DXF (CAD) disponível sob pedido.', 46), 150, ty + 6);
      rodape(doc, W, H, vend, pag, total);
      // página 2: desenho em folha A4 paisagem
      novaPagina('landscape');
      await svgNoPdf(doc, svgTxt, 0, 0, 297, 210);
      doc.setFont('helvetica', 'normal'); doc.setFontSize(7.5); doc.setTextColor.apply(doc, MUTED);
      doc.text('Página ' + pag + ' de ' + total, 287, 205.5, { align: 'right' });
    }
    return doc.output('blob');
  }

  global.Pdf = { gerar: gerar };
})(window);
