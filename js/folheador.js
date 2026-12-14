// Folheador de PDFs: PDF.js (Apache-2.0) desenha as páginas, StPageFlip (MIT) faz o efeito de virar.
// As bibliotecas só são baixadas quando alguém abre um livro.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  // ---- Lógica pura (testada em tests/testes.js) ----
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

  function fechar() {
    if (livroAtual) {
      livroAtual.cancelado = true;
      try { livroAtual.flip.destroy(); } catch (e) { /* já destruído */ }
      if (livroAtual.tarefa) livroAtual.tarefa.destroy();
      livroAtual = null;
    }
    palco.innerHTML = "";
    tela.hidden = true;
    document.body.style.overflow = "";
  }

  function atualizarContador(flip, total) {
    var i = flip.getCurrentPageIndex() + 1;
    var retrato = flip.getOrientation() === "portrait";
    var fim = retrato || i === 1 || i >= total ? i : Math.min(i + 1, total);
    contador.textContent = (fim > i ? i + "–" + fim : i) + " de " + total;
  }

  function desenhar(pagina, canvas, alturaAlvo) {
    var v1 = pagina.getViewport({ scale: 1 });
    var dpr = Math.min(global.devicePixelRatio || 1, 2);
    var v = pagina.getViewport({ scale: (alturaAlvo / v1.height) * dpr });
    canvas.width = Math.floor(v.width);
    canvas.height = Math.floor(v.height);
    return pagina.render({ canvasContext: canvas.getContext("2d"), viewport: v, canvas: canvas }).promise;
  }

  P.abrirFlipbook = function (livro) {
    if (!tela) montarTela();
    fechar();
    tela.hidden = false;
    document.body.style.overflow = "hidden";
    aviso.textContent = "Abrindo…";
    aviso.hidden = false;
    contador.textContent = "";
    var estado = { cancelado: false, flip: null, doc: null, tarefa: null };
    livroAtual = estado;

    Promise.all([pdfjs(), pageFlip()]).then(function (libs) {
      var lib = libs[0], St = libs[1];
      estado.tarefa = lib.getDocument({ url: new URL(livro.pdf, document.baseURI).href });
      return estado.tarefa.promise.then(function (doc) {
        if (estado.cancelado) return estado.tarefa.destroy();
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
          return desenhar(primeira, paginas[0].firstChild, t.altura).then(function () {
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
            // desenha as demais páginas em sequência
            var fila = Promise.resolve();
            paginas.slice(1).forEach(function (div, i) {
              fila = fila.then(function () {
                if (estado.cancelado) return;
                return doc.getPage(i + 2).then(function (pg) { return desenhar(pg, div.firstChild, t.altura); });
              });
            });
            return fila;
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
