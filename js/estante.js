// Lógica pura da estante de PDFs: só mostra o que foi liberado.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  P.GRUPOS_ESTANTE = [
    { chave: "avaliacoes", rotulo: "Avaliações" },
    { chave: "labs", rotulo: "LabS" },
    { chave: "planos-de-aula", rotulo: "Planos de aula" },
    { chave: "catalogos", rotulo: "Catálogos" }
  ];

  // Agrupa na ordem de GRUPOS_ESTANTE; grupos desconhecidos vêm depois, "Outros" por último.
  P.agruparEstante = function (itens) {
    var mapa = {}, ordem = [];
    itens.forEach(function (item) {
      var g = item.grupo || "outros";
      if (!mapa[g]) { mapa[g] = []; ordem.push(g); }
      mapa[g].push(item);
    });
    var conhecidos = P.GRUPOS_ESTANTE.map(function (g) { return g.chave; });
    var extras = ordem.filter(function (g) { return conhecidos.indexOf(g) === -1 && g !== "outros"; });
    return conhecidos.concat(extras, ["outros"])
      .filter(function (g) { return mapa[g]; })
      .map(function (g) {
        var def = P.GRUPOS_ESTANTE.filter(function (d) { return d.chave === g; })[0];
        return { chave: g, rotulo: def ? def.rotulo : (g === "outros" ? "Outros" : g), itens: mapa[g] };
      });
  };

  P.estanteVisivel = function (estante) {
    if (!Array.isArray(estante)) return [];
    return estante.filter(function (item) {
      return item && item.liberado === true && item.pdf && item.titulo;
    });
  };
})(window);
