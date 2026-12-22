// Monta a página a partir de window.PORTFOLIO (dados/portfolio.js).
(function () {
  var P = window.Portfolio;
  var dados = window.PORTFOLIO || {};

  // ---- Menu ----
  var menu = document.getElementById("menu");
  var botaoMenu = menu.querySelector(".menu-botao");
  botaoMenu.addEventListener("click", function () {
    var aberto = menu.classList.toggle("aberto");
    botaoMenu.setAttribute("aria-expanded", aberto);
  });
  menu.querySelectorAll(".menu-links a").forEach(function (a) {
    a.addEventListener("click", function () { menu.classList.remove("aberto"); });
  });
  window.addEventListener("scroll", function () {
    menu.classList.toggle("rolou", window.scrollY > 10);
  }, { passive: true });

  if (document.getElementById("grade")) montarGaleria();

  // ---- Estante ----
  // Sem PDFs liberados, o link "Publicações" some do menu.
  var livros = P.estanteVisivel(dados.estante);
  var linkEstante = document.querySelector("[data-secao-estante]");
  if (!livros.length && linkEstante) linkEstante.remove();
  var estante = document.getElementById("estante");
  if (!estante) return;
  P.agruparEstante(livros).forEach(function (grupo) {
    var bloco = document.createElement("div");
    bloco.className = "grupo-estante";
    var h = document.createElement("h3");
    h.textContent = grupo.rotulo;
    var prateleira = document.createElement("div");
    prateleira.className = "prateleira";
    grupo.itens.forEach(function (livro) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "livro";
      b.setAttribute("aria-label", "Folhear: " + livro.titulo);
      b.innerHTML = '<img loading="lazy" alt="">';
      b.querySelector("img").src = livro.capa;
      b.addEventListener("click", function () { abrirLivro(livro); });
      prateleira.appendChild(b);
    });
    bloco.appendChild(h);
    bloco.appendChild(prateleira);
    estante.appendChild(bloco);
  });

  function abrirLivro(livro) {
    // Com o folheador carregado (js/folheador.js), abre como livro; sem ele, abre o PDF numa aba.
    if (window.Portfolio.abrirFlipbook) return window.Portfolio.abrirFlipbook(livro);
    window.open(livro.pdf, "_blank", "noopener");
  }

  // ---- Galeria do portfólio (filtros, grade e lightbox) ----
  function montarGaleria() {
    var itens = P.validar(dados.galeria);
    var visiveis = itens;

    // ---- Filtros ----
    var filtros = document.querySelector(".filtros");
    function botaoFiltro(chave, rotulo, total) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.dataset.chave = chave;
      b.innerHTML = rotulo + " <small>" + total + "</small>";
      b.addEventListener("click", function () { selecionar(chave); });
      filtros.appendChild(b);
    }
    botaoFiltro("todos", "Todos", itens.length);
    P.categoriasComItens(itens).forEach(function (c) { botaoFiltro(c.chave, c.rotulo, c.total); });

    // ---- Grade ----
    var grade = document.getElementById("grade");
    function desenhar() {
      grade.innerHTML = "";
      visiveis.forEach(function (item, i) {
        var fig = document.createElement("figure");
        fig.className = item.video ? "peca peca-video" : "peca";
        fig.tabIndex = 0;
        var img = document.createElement("img");
        img.loading = "lazy";
        img.decoding = "async";
        img.src = item.mini || item.imagem;
        img.alt = item.titulo;
        // reserva o espaço antes de carregar, para a rolagem não "pular"
        if (item.largura && item.altura) { img.width = item.largura; img.height = item.altura; }
        fig.appendChild(img);
        if (item.video) {
          fig.setAttribute("aria-label", "Assistir: " + item.titulo);
          var play = document.createElement("span");
          play.className = "play";
          play.setAttribute("aria-hidden", "true");
          fig.appendChild(play);
          if (item.comparar && item.comparar.length > 1) {
            var selo = document.createElement("span");
            selo.className = "selo";
            selo.textContent = "Comparativo";
            fig.appendChild(selo);
          }
        }
        fig.addEventListener("click", function () { abrir(i); });
        fig.addEventListener("keydown", function (e) { if (e.key === "Enter") abrir(i); });
        grade.appendChild(fig);
      });
    }
    function selecionar(chave) {
      visiveis = P.filtrar(itens, chave);
      filtros.querySelectorAll("button").forEach(function (b) {
        b.setAttribute("aria-selected", b.dataset.chave === chave);
      });
      desenhar();
    }
    selecionar("todos");

    // ---- Lightbox ----
    var lb = document.getElementById("lightbox");
    var lbImg = lb.querySelector("img");
    var lbVideo = lb.querySelector("video");
    var lbComparar = lb.querySelector(".lb-comparar");
    var atual = 0;
    var comparativo = null;
    function pararVideo() {
      lbVideo.pause();
      lbVideo.removeAttribute("src");
      lbVideo.load();
      lbVideo.hidden = true;
      if (comparativo) { comparativo.parar(); comparativo = null; }
      lbComparar.innerHTML = "";
      lbComparar.hidden = true;
    }
    function mostrar(i) {
      atual = (i + visiveis.length) % visiveis.length;
      var item = visiveis[atual];
      pararVideo();
      if (item.comparar && item.comparar.length > 1) {
        lbImg.hidden = true;
        lbImg.removeAttribute("src");
        lbComparar.hidden = false;
        comparativo = P.montarComparativo(lbComparar, item);
      } else if (item.video) {
        lbImg.hidden = true;
        lbImg.removeAttribute("src");
        lbVideo.poster = item.imagem;
        lbVideo.src = item.video;
        lbVideo.setAttribute("aria-label", item.titulo);
        lbVideo.hidden = false;
        var tocando = lbVideo.play();
        if (tocando && tocando.catch) tocando.catch(function () {});  // sem autoplay: fica o botão de play
      } else {
        lbImg.hidden = false;
        lbImg.src = item.imagem;
        lbImg.alt = item.titulo;
      }
    }
    function abrir(i) { mostrar(i); lb.hidden = false; document.body.style.overflow = "hidden"; }
    function fechar() { lb.hidden = true; lbImg.src = ""; pararVideo(); document.body.style.overflow = ""; }
    lb.querySelector(".lb-fechar").addEventListener("click", fechar);
    lb.querySelector(".lb-ant").addEventListener("click", function () { mostrar(atual - 1); });
    lb.querySelector(".lb-prox").addEventListener("click", function () { mostrar(atual + 1); });
    lb.addEventListener("click", function (e) { if (e.target === lb) fechar(); });
    document.addEventListener("keydown", function (e) {
      if (lb.hidden) return;
      if (e.key === "Escape") fechar();
      if (e.key === "ArrowLeft") mostrar(atual - 1);
      if (e.key === "ArrowRight") mostrar(atual + 1);
    });
  }
})();
