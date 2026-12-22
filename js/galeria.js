// Lógica pura da galeria: validar, agrupar por categoria e filtrar.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  P.CATEGORIAS = [
    { chave: "revistas", rotulo: "Revistas" },
    { chave: "livros-didaticos", rotulo: "Livros didáticos" },
    { chave: "avaliacoes", rotulo: "Avaliações" },
    { chave: "materiais", rotulo: "Materiais educacionais" },
    { chave: "diversos", rotulo: "Diversos" },
    { chave: "videos", rotulo: "Vídeos" }
  ];

  P.rotuloDe = function (chave) {
    for (var i = 0; i < P.CATEGORIAS.length; i++) {
      if (P.CATEGORIAS[i].chave === chave) return P.CATEGORIAS[i].rotulo;
    }
    return chave;
  };

  P.validar = function (itens) {
    if (!Array.isArray(itens)) return [];
    return itens.filter(function (item) {
      var ok = item && item.titulo && item.categoria && item.imagem;
      if (!ok) console.warn("Portfólio: item ignorado (falta titulo, categoria ou imagem)", item);
      return !!ok;
    });
  };

  P.categoriasComItens = function (itens) {
    var totais = {}, ordem = [];
    itens.forEach(function (item) {
      if (!(item.categoria in totais)) { totais[item.categoria] = 0; ordem.push(item.categoria); }
      totais[item.categoria]++;
    });
    var conhecidas = P.CATEGORIAS.map(function (c) { return c.chave; });
    var extras = ordem.filter(function (c) { return conhecidas.indexOf(c) === -1; });
    return conhecidas.concat(extras)
      .filter(function (c) { return totais[c] > 0; })
      .map(function (c) { return { chave: c, rotulo: P.rotuloDe(c), total: totais[c] }; });
  };

  P.filtrar = function (itens, chave) {
    if (!chave || chave === "todos") return itens.slice();
    return itens.filter(function (item) { return item.categoria === chave; });
  };
})(window);
