(function () {
  var ok = 0, falhas = 0, lista = document.getElementById("lista");
  function teste(nome, fn) {
    var li = document.createElement("li");
    try { fn(); ok++; li.className = "ok"; li.textContent = "PASS " + nome; }
    catch (e) { falhas++; li.className = "falha"; li.textContent = "FAIL " + nome + ": " + e.message; }
    lista.appendChild(li);
  }
  function igual(a, b) {
    var ja = JSON.stringify(a), jb = JSON.stringify(b);
    if (ja !== jb) throw new Error("esperado " + jb + ", veio " + ja);
  }
  var P = window.Portfolio || {};
  var itens = [
    { titulo: "R1", categoria: "revistas", imagem: "r1.jpg", mini: "r1m.jpg" },
    { titulo: "D1", categoria: "diversos", imagem: "d1.jpg", mini: "d1m.jpg" },
    { titulo: "R2", categoria: "revistas", imagem: "r2.jpg", mini: "r2m.jpg" }
  ];

  teste("categoriasComItens omite categoria vazia e segue a ordem", function () {
    igual(P.categoriasComItens(itens), [
      { chave: "revistas", rotulo: "Revistas", total: 2 },
      { chave: "diversos", rotulo: "Diversos", total: 1 }
    ]);
  });
  teste("categoria desconhecida aparece no fim com a própria chave", function () {
    var cats = P.categoriasComItens(itens.concat([{ titulo: "X", categoria: "sistemas", imagem: "x.jpg" }]));
    igual(cats[cats.length - 1], { chave: "sistemas", rotulo: "sistemas", total: 1 });
  });
  teste("vídeos aparecem por último, com o rótulo Vídeos", function () {
    var v = { titulo: "V1", categoria: "videos", imagem: "v1.jpg", video: "v1.mp4" };
    var cats = P.categoriasComItens([v].concat(itens));
    igual(cats[cats.length - 1], { chave: "videos", rotulo: "Vídeos", total: 1 });
    igual(P.validar([v]).length, 1);
  });
  teste("filtrar todos devolve tudo", function () { igual(P.filtrar(itens, "todos").length, 3); });
  teste("filtrar revistas devolve só revistas", function () {
    igual(P.filtrar(itens, "revistas").map(function (i) { return i.titulo; }), ["R1", "R2"]);
  });
  teste("validar descarta item sem imagem e mantém os outros", function () {
    var aviso = console.warn; console.warn = function () {};
    var v = P.validar(itens.concat([{ titulo: "Sem", categoria: "revistas" }, null]));
    console.warn = aviso;
    igual(v.length, 3);
  });
  teste("validar aceita lista ausente", function () { igual(P.validar(undefined), []); });
  teste("estanteVisivel esconde liberado:false", function () {
    igual(P.estanteVisivel([
      { titulo: "A", pdf: "a.pdf", capa: "a.jpg", liberado: true },
      { titulo: "B", pdf: "b.pdf", capa: "b.jpg", liberado: false },
      { titulo: "C", pdf: "c.pdf", capa: "c.jpg" }
    ]).map(function (i) { return i.titulo; }), ["A"]);
  });
  teste("estanteVisivel ignora item liberado sem pdf", function () {
    igual(P.estanteVisivel([{ titulo: "A", capa: "a.jpg", liberado: true }]), []);
  });

  teste("agruparEstante segue a ordem avaliações, LabS, planos, catálogos e põe desconhecido no fim", function () {
    var g = P.agruparEstante([
      { titulo: "P", grupo: "planos-de-aula" }, { titulo: "A1", grupo: "avaliacoes" },
      { titulo: "X", grupo: "revistas-x" }, { titulo: "C", grupo: "catalogos" }, { titulo: "L", grupo: "labs" },
      { titulo: "A2", grupo: "avaliacoes" }, { titulo: "S" }
    ]);
    igual(g.map(function (x) { return x.rotulo + ":" + x.itens.length; }),
      ["Avaliações:2", "LabS:1", "Planos de aula:1", "Catálogos:1", "revistas-x:1", "Outros:1"]);
  });

  teste("paginasPerto: começa pela atual e alterna para frente e para trás, dentro do livro", function () {
    igual(P.paginasPerto(0, 152), [0, 1, 2, 3, 4, 5, 6, 7]);
    igual(P.paginasPerto(50, 152), [50, 51, 49, 52, 48, 53, 47, 54, 46, 55, 56, 57]);
    igual(P.paginasPerto(150, 152), [150, 151, 149, 148, 147, 146]);
  });

  teste("tamanhoPagina: A4 em livro aberto numa tela 1280x800 cabe pela altura", function () {
    igual(P.tamanhoPagina(595, 842, 1280, 800, false), { largura: 452, altura: 640 });
  });
  teste("tamanhoPagina: A4 no celular (uma página) cabe pela largura", function () {
    igual(P.tamanhoPagina(595, 842, 375, 812, true), { largura: 345, altura: 488 });
  });
  teste("deveSerRetrato: telas estreitas mostram uma página por vez", function () {
    igual([P.deveSerRetrato(375), P.deveSerRetrato(860), P.deveSerRetrato(1280)], [true, true, false]);
  });

  document.getElementById("resumo").innerHTML =
    "<b class='" + (falhas ? "falha" : "ok") + "'>" + ok + " passaram, " + falhas + " falharam</b>";
  teste("formatarTempo mostra minutos e segundos", function () {
    igual([P.formatarTempo(0), P.formatarTempo(45.07), P.formatarTempo(66.5), P.formatarTempo(NaN)], ["0:00", "0:45", "1:06", "0:00"]);
  });
  window.RESULTADO_TESTES = { ok: ok, falhas: falhas };
})();
