// Folheador de PDFs: PDF.js (Apache-2.0) desenha as páginas, StPageFlip (MIT) faz o efeito de virar.
// As bibliotecas só são baixadas quando alguém abre um livro.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  // ---- Lógica pura (testada em tests/testes.js) ----
  // Só as páginas perto da aberta ficam desenhadas (livros grandes não estouram a memória do celular).
  // Ordem: a atual primeiro, depois alternando para frente e para trás.
  var ANTES = 4, DEPOIS = 7;
  P.paginasPerto = function (atual, total) {
    var lista = [atual];
    for (var d = 1; d <= DEPOIS; d++) {
      if (atual + d < total) lista.push(atual + d);
      if (d <= ANTES && atual - d >= 0) lista.push(atual - d);
    }
    return lista;
  };

  P.deveSerRetrato = function (larguraTela) { return larguraTela <= 860; };

  P.tamanhoPagina = function (larguraPdf, alturaPdf, larguraTela, alturaTela, retrato) {
    var livreL = (larguraTela * 0.92) / (retrato ? 1 : 2);
    var livreA = alturaTela * 0.8;
    var escala = Math.min(livreL / larguraPdf, livreA / alturaPdf);
    return { largura: Math.round(larguraPdf * escala), altura: Math.round(alturaPdf * escala) };
  };

  if (typeof document === "undefined" || !document.querySelector) return;

  // ---- Carregamento das bibliotecas ----
  var base = new URL("vendor/", document.baseURI);
  var pdfjsPromessa, pageFlipPromessa;
  function pdfjs() {
    if (!pdfjsPromessa) {
      pdfjsPromessa = import(new URL("pdfjs/pdf.min.js", base).href).then(function (lib) {
        lib.GlobalWorkerOptions.workerSrc = new URL("pdfjs/pdf.worker.min.js", base).href;
        return lib;
      });
    }
    return pdfjsPromessa;
  }
  function pageFlip() {
    if (!pageFlipPromessa) {
      pageFlipPromessa = new Promise(function (ok, erro) {
        var s = document.createElement("script");
        s.src = new URL("page-flip/page-flip.browser.js", base).href;
        s.onload = function () { ok(global.St); };
        s.onerror = function () { erro(new Error("Não foi possível carregar o folheador.")); };
        document.head.appendChild(s);
      });
    }
    return pageFlipPromessa;
  }

  // ---- Interface ----
  var tela, palco, contador, aviso, livroAtual = null;

  function montarTela() {
    tela = document.createElement("div");
    tela.className = "folheador";
    tela.hidden = true;
    tela.innerHTML =
      '<button class="fl-fechar" aria-label="Fechar">×</button>' +
      '<button class="fl-seta fl-ant" aria-label="Página anterior">‹</button>' +
      '<div class="fl-palco"></div>' +
      '<button class="fl-seta fl-prox" aria-label="Próxima página">›</button>' +
      '<p class="fl-aviso">Abrindo…</p>' +
      '<p class="fl-contador"></p>';
    document.body.appendChild(tela);
    palco = tela.querySelector(".fl-palco");
    contador = tela.querySelector(".fl-contador");
    aviso = tela.querySelector(".fl-aviso");
    tela.querySelector(".fl-fechar").addEventListener("click", fechar);
    tela.querySelector(".fl-ant").addEventListener("click", function () { if (livroAtual) livroAtual.flip.flipPrev(); });
    tela.querySelector(".fl-prox").addEventListener("click", function () { if (livroAtual) livroAtual.flip.flipNext(); });
    tela.addEventListener("click", function (e) { if (e.target === tela) fechar(); });
    document.addEventListener("keydown", function (e) {
      if (tela.hidden || !livroAtual) return;
      if (e.key === "Escape") fechar();
      if (e.key === "ArrowLeft") livroAtual.flip.flipPrev();
      if (e.key === "ArrowRight") livroAtual.flip.flipNext();
    });
  }

  // Destruir um PDF no meio de um desenho trava o PDF.js 6 na aba inteira.
  // Por isso os PDFs abertos ficam guardados (reabrir fica instantâneo) e só o desenho é interrompido.
  var documentos = {};
  var liberacao = Promise.resolve();

  function fechar() {
    if (livroAtual) {
      var e = livroAtual;
      e.cancelado = true;
      try { if (e.flip) e.flip.destroy(); } catch (err) { /* já destruído */ }
      var desenho = e.desenho;
      if (desenho) desenho.cancel();
      var parou = desenho ? desenho.promise.catch(function () {}) : Promise.resolve();
      liberacao = liberacao.then(function () { return parou; });
      livroAtual = null;
    }
    novoPalco();
    tela.hidden = true;
    document.body.style.overflow = "";
  }

  // O StPageFlip remove o próprio quadro da página ao ser destruído: cada livro ganha um quadro novo.
  function novoPalco() {
    var novo = document.createElement("div");
    novo.className = "fl-palco";
    if (palco && palco.parentNode) palco.parentNode.replaceChild(novo, palco);
    else tela.insertBefore(novo, tela.querySelector(".fl-prox"));
    palco = novo;
  }

  function atualizarContador(flip, total) {
    var i = flip.getCurrentPageIndex() + 1;
    var retrato = flip.getOrientation() === "portrait";
    var fim = retrato || i === 1 || i >= total ? i : Math.min(i + 1, total);
    contador.textContent = (fim > i ? i + "–" + fim : i) + " de " + total;
  }

  function desenhar(pagina, canvas, alturaAlvo, estado) {
    var v1 = pagina.getViewport({ scale: 1 });
    var dpr = Math.min(global.devicePixelRatio || 1, 2);
    var v = pagina.getViewport({ scale: (alturaAlvo / v1.height) * dpr });
    canvas.width = Math.floor(v.width);
    canvas.height = Math.floor(v.height);
    var tarefa = pagina.render({ canvasContext: canvas.getContext("2d"), viewport: v, canvas: canvas });
    estado.desenho = tarefa;
    return tarefa.promise.then(function () { if (estado.desenho === tarefa) estado.desenho = null; });
  }

  P.abrirFlipbook = function (livro) {
    if (!tela) montarTela();
    fechar();
    tela.hidden = false;
    document.body.style.overflow = "hidden";
    aviso.textContent = "Abrindo…";
    aviso.hidden = false;
    contador.textContent = "";
    var estado = { cancelado: false, flip: null, doc: null, desenho: null };
    livroAtual = estado;

    Promise.all([pdfjs(), pageFlip(), liberacao]).then(function (libs) {
      if (estado.cancelado) return;
      var lib = libs[0], St = libs[1];
      var url = new URL(livro.pdf, document.baseURI).href;
      if (!documentos[url]) {
        documentos[url] = lib.getDocument({ url: url }).promise;
        documentos[url].catch(function () { delete documentos[url]; });
      }
      return documentos[url].then(function (doc) {
        if (estado.cancelado) return;
        estado.doc = doc;
        return doc.getPage(1).then(function (primeira) {
          var v = primeira.getViewport({ scale: 1 });
          var retrato = P.deveSerRetrato(global.innerWidth);
          var t = P.tamanhoPagina(v.width, v.height, global.innerWidth, global.innerHeight, retrato);
          var paginas = [];
          for (var n = 1; n <= doc.numPages; n++) {
            var div = document.createElement("div");
            div.className = "fl-pagina";
            div.appendChild(document.createElement("canvas"));
            palco.appendChild(div);
            paginas.push(div);
          }
          return desenhar(primeira, paginas[0].firstChild, t.altura, estado).then(function () {
            if (estado.cancelado) return;
            var flip = new St.PageFlip(palco, {
              width: t.largura, height: t.altura, size: "fixed",
              showCover: true, usePortrait: retrato, mobileScrollSupport: false,
              maxShadowOpacity: 0.4, flippingTime: 700
            });
            flip.loadFromHTML(paginas);
            estado.flip = flip;
            aviso.hidden = true;
            atualizarContador(flip, doc.numPages);
            flip.on("flip", function () { atualizarContador(flip, doc.numPages); });
            // desenha as páginas perto da aberta, uma de cada vez, e apaga as distantes
            var desenhadas = { 0: true }, ocupado = false;
            function atualizarPaginas() {
              if (estado.cancelado || ocupado) return;
              var perto = P.paginasPerto(flip.getCurrentPageIndex(), doc.numPages);
              Object.keys(desenhadas).forEach(function (k) {
                if (perto.indexOf(+k) < 0) {
                  var c = paginas[k].firstChild;
                  c.width = c.height = 0;
                  delete desenhadas[k];
                }
              });
              var falta = perto.filter(function (k) { return !desenhadas[k]; })[0];
              if (falta === undefined) return;
              ocupado = true;
              doc.getPage(falta + 1).then(function (pg) {
                if (estado.cancelado) return;
                return desenhar(pg, paginas[falta].firstChild, t.altura, estado);
              }).then(function () {
                desenhadas[falta] = true;
              }, function () { /* cancelado */ }).then(function () {
                ocupado = false;
                atualizarPaginas();
              });
            }
            flip.on("flip", atualizarPaginas);
            atualizarPaginas();
          });
        });
      });
    }).catch(function (erro) {
      if (estado.cancelado) return;
      console.error(erro);
      aviso.innerHTML = 'Não foi possível abrir o livro aqui. <a href="' + livro.pdf + '" target="_blank" rel="noopener">Abrir o PDF</a>';
      aviso.hidden = false;
    });
  };
})(window);
