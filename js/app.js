// Monta a página a partir de window.PORTFOLIO (dados/portfolio.js).
(function () {
  var P = window.Portfolio;
  var dados = window.PORTFOLIO || {};
  var itens = P.validar(dados.galeria);
  var visiveis = itens;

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
      fig.className = "peca";
      fig.tabIndex = 0;
      var img = document.createElement("img");
      img.loading = "lazy";
      img.decoding = "async";
      img.src = item.mini || item.imagem;
      img.alt = item.titulo;
      // reserva o espaço antes de carregar, para a rolagem não "pular"
      if (item.largura && item.altura) { img.width = item.largura; img.height = item.altura; }
      var cap = document.createElement("figcaption");
      cap.textContent = item.titulo + (item.ano ? " · " + item.ano : "");
      fig.appendChild(img);
      fig.appendChild(cap);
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
  var lbCap = lb.querySelector("figcaption");
  var atual = 0;
  function mostrar(i) {
    atual = (i + visiveis.length) % visiveis.length;
    var item = visiveis[atual];
    lbImg.src = item.imagem;
    lbImg.alt = item.titulo;
    lbCap.textContent = item.titulo + (item.ano ? " · " + item.ano : "");
  }
  function abrir(i) { mostrar(i); lb.hidden = false; document.body.style.overflow = "hidden"; }
  function fechar() { lb.hidden = true; lbImg.src = ""; document.body.style.overflow = ""; }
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

  // ---- Estante ----
  var livros = P.estanteVisivel(dados.estante);
  var secaoEstante = document.getElementById("publicacoes");
  var linkEstante = document.querySelector("[data-secao-estante]");
  if (!livros.length) {
    linkEstante.remove();
    return;
  }
  secaoEstante.hidden = false;
  var estante = document.getElementById("estante");
  livros.forEach(function (livro) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "livro";
    b.innerHTML = '<img loading="lazy" alt=""><span></span>';
    b.querySelector("img").src = livro.capa;
    b.querySelector("span").textContent = livro.titulo;
    b.addEventListener("click", function () { abrirLivro(livro); });
    estante.appendChild(b);
  });

  function abrirLivro(livro) {
    // Com o dFlip instalado (vendor/dflip), abre como livro folheável; sem ele, abre o PDF numa aba.
    if (window.Portfolio.abrirFlipbook) return window.Portfolio.abrirFlipbook(livro);
    window.open(livro.pdf, "_blank", "noopener");
  }
})();
