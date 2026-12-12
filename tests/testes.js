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

  document.getElementById("resumo").innerHTML =
    "<b class='" + (falhas ? "falha" : "ok") + "'>" + ok + " passaram, " + falhas + " falharam</b>";
  window.RESULTADO_TESTES = { ok: ok, falhas: falhas };
})();
