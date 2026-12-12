// Lógica pura da estante de PDFs: só mostra o que foi liberado.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  P.estanteVisivel = function (estante) {
    if (!Array.isArray(estante)) return [];
    return estante.filter(function (item) {
      return item && item.liberado === true && item.pdf && item.titulo;
    });
  };
})(window);
