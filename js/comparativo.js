// Comparativo de edições: duas (ou mais) versões do mesmo vídeo tocando juntas, lado a lado.
// Um play e uma barra de tempo para todas; o som sai de uma versão por vez.
(function (global) {
  var P = global.Portfolio = global.Portfolio || {};

  P.formatarTempo = function (s) {
    s = Math.max(0, Math.floor(s || 0));
    return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
  };

  P.montarComparativo = function (caixa, item) {
    var videos = [];
    var lado = document.createElement("div");
    lado.className = "cmp-videos";
    item.comparar.forEach(function (v, i) {
      var col = document.createElement("div");
      col.className = "cmp-coluna";
      var rotulo = document.createElement("p");
      rotulo.className = "cmp-rotulo";
      rotulo.textContent = v.rotulo;
      var el = document.createElement("video");
      el.playsInline = true;
      el.preload = "auto";
      el.muted = i > 0;
      el.src = v.video;
      el.setAttribute("aria-label", item.titulo + " · " + v.rotulo);
      el.addEventListener("click", alternar);
      col.appendChild(rotulo);
      col.appendChild(el);
      lado.appendChild(col);
      videos.push(el);
    });
    var mestre = videos[0];

    var barra = document.createElement("div");
    barra.className = "cmp-barra";
    var play = document.createElement("button");
    play.type = "button";
    play.className = "cmp-play";
    var tempo = document.createElement("input");
    tempo.type = "range";
    tempo.min = 0; tempo.max = 1000; tempo.value = 0;
    tempo.setAttribute("aria-label", "Posição do vídeo");
    var relogio = document.createElement("span");
    relogio.className = "cmp-relogio";
    var som = document.createElement("div");
    som.className = "cmp-som";
    som.innerHTML = "<span>Som:</span>";
    var botoesSom = item.comparar.map(function (v, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = v.rotulo;
      b.addEventListener("click", function () { ouvir(i); });
      som.appendChild(b);
      return b;
    });
    barra.appendChild(play);
    barra.appendChild(tempo);
    barra.appendChild(relogio);
    barra.appendChild(som);

    caixa.appendChild(lado);
    caixa.appendChild(barra);

    function tocando() { return !mestre.paused && !mestre.ended; }
    function atualizarPlay() {
      play.textContent = tocando() ? "❚❚" : "▶";
      play.setAttribute("aria-label", tocando() ? "Pausar" : "Tocar");
    }
    function tocar() {
      videos.forEach(function (v) {
        v.currentTime = mestre.currentTime;
        var p = v.play();
        if (p && p.catch) p.catch(function () { atualizarPlay(); });
      });
    }
    function pausar() { videos.forEach(function (v) { v.pause(); }); }
    function alternar() { if (tocando()) pausar(); else tocar(); }
    function ouvir(i) {
      videos.forEach(function (v, j) { v.muted = j !== i; });
      botoesSom.forEach(function (b, j) { b.setAttribute("aria-pressed", j === i); });
    }
    function sincronizar() {
      var t = mestre.currentTime;
      for (var i = 1; i < videos.length; i++) {
        if (Math.abs(videos[i].currentTime - t) > 0.12) videos[i].currentTime = t;
      }
      if (mestre.duration) tempo.value = Math.round(t / mestre.duration * 1000);
      relogio.textContent = P.formatarTempo(t) + " / " + P.formatarTempo(mestre.duration);
    }

    play.addEventListener("click", alternar);
    tempo.addEventListener("input", function () {
      if (!mestre.duration) return;
      var t = tempo.value / 1000 * mestre.duration;
      videos.forEach(function (v) { v.currentTime = t; });
    });
    mestre.addEventListener("timeupdate", sincronizar);
    mestre.addEventListener("loadedmetadata", sincronizar);
    mestre.addEventListener("play", atualizarPlay);
    mestre.addEventListener("pause", atualizarPlay);
    mestre.addEventListener("ended", function () { pausar(); atualizarPlay(); });

    ouvir(0);
    atualizarPlay();
    tocar();

    return {
      parar: function () {
        videos.forEach(function (v) { v.pause(); v.removeAttribute("src"); v.load(); });
      },
      videos: videos
    };
  };
})(window);
