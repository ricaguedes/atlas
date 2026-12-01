// hf-mapa.js — itens do mapa.json em GSAP (equivalente a Enfase / Card / TelaCheia do mapa.tsx).
// Recentrar = cada palavra/linha nova cresce de 0 até o tamanho natural (15 f, power3.out) dentro de um flex centrado:
// o navegador recentra o grupo sozinho, como o grupoCentrado do Remotion. Tudo em tempo absoluto do vídeo (s).
(function () {
  const F = (f) => f / FPS; // frames → s
  const g = (n) => n * 8 * (W / 1080);
  const k = W / 1080;
  const EIN = { opacity: 0, y: 0, scale: 0.7, filter: "blur(12px)" };
  const el = (tag, css, pai, txt) => { const e = document.createElement(tag); e.style.cssText = css; if (txt != null) e.textContent = txt; if (pai) pai.appendChild(e); return e; };
  const camada = (item, z) => el("div", `position:absolute;inset:0;visibility:hidden;z-index:${z};`, document.getElementById("mapa"));
  const vida = (tl, c, item) => { tl.set(c, { visibility: "visible" }, item.ini); tl.set(c, { visibility: "hidden" }, item.fim); };
  // chegada(): opacidade/foco em 8 f, posição e escala em 16 f (expo.out)
  const chegada = (tl, alvo, t, desloc, escalaDe) => {
    tl.fromTo(alvo, { opacity: 0, filter: "blur(12px)" }, { opacity: 1, filter: "blur(0px)", duration: F(8), ease: "expo.out", immediateRender: false }, t);
    tl.fromTo(alvo, { y: desloc, scale: escalaDe }, { y: 0, scale: 1, duration: F(16), ease: "expo.out", immediateRender: false }, t);
  };
  // cresce de 0 ao tamanho natural (o 1º chega inteiro, como no grupoCentrado)
  const cresce = (tl, alvo, prop, t, primeiro, dur = 15, ease = "power3.out") => {
    const v = prop === "width" ? alvo.scrollWidth : alvo.scrollHeight;
    tl.set(alvo, { [prop]: 0 }, 0);
    if (primeiro) tl.set(alvo, { [prop]: v }, t);
    else tl.fromTo(alvo, { [prop]: 0 }, { [prop]: v, duration: F(dur), ease, immediateRender: false }, t);
  };
  const saida = (tl, alvo, item, dist, f = 11, ease = "expo.in") => {
    if (item.saida === "corte") return;
    const [x, y] = { cima: [0, -1], baixo: [0, 1], esq: [-1, 0], dir: [1, 0] }[item.saida] || [0, 0];
    tl.to(alvo, { x: x * dist, y: y * dist, opacity: 0, filter: "blur(10px)", duration: F(f), ease }, item.fim - F(f));
  };
  const texto = (px, cor) => `font-weight:800;font-size:${px}px;color:${cor};white-space:pre;-webkit-text-stroke:${10 * k}px var(--contorno);paint-order:stroke;text-transform:uppercase;`;

  function Enfase(tl, item) {
    const c = camada(item, 20); vida(tl, c, item);
    const escuro = el("div", "position:absolute;inset:0;opacity:0;background:linear-gradient(to top, color-mix(in srgb, var(--contorno) 70%, transparent) 0%, transparent 60%);", c);
    tl.to(escuro, { opacity: 1, duration: F(14), ease: "sine.inOut" }, item.ini);
    if (item.saida !== "corte") tl.to(escuro, { opacity: 0, duration: F(11), ease: "sine.inOut" }, item.fim - F(11));
    const ws = item.palavras;
    const px = (ws.map((w) => w.texto).join(" ").length > 28 ? 72 : 104) * k;
    const cy = Math.round((1400 / 1920) * H) - g(30);
    const bloco = el("div", `position:absolute;left:0;right:0;top:${cy}px;display:flex;flex-direction:column;align-items:center;transform:translateY(-50%);`, c);
    // quebra em linhas pela largura da zona segura (880 px em 1080)
    const linhas = [[]]; const med = el("span", texto(px, "#fff") + "position:absolute;visibility:hidden;", c);
    ws.forEach((w) => { const l = linhas[linhas.length - 1]; med.textContent = [...l, w].map((x) => x.texto).join(" ");
      if (l.length && med.offsetWidth > 880 * k) linhas.push([w]); else l.push(w); });
    med.remove();
    linhas.forEach((l, li) => {
      const lin = el("div", `display:flex;justify-content:center;overflow:visible;height:${px * 1.12}px;line-height:${px * 1.12}px;`, bloco);
      l.forEach((w, j) => {
        const cx = el("span", "display:inline-block;overflow:visible;white-space:pre;", lin);
        const s = el("span", texto(px, w.gatilho ? "var(--destaque)" : "var(--texto)") + "display:inline-block;", cx, (j ? " " : "") + w.texto);
        cresce(tl, cx, "width", w.t, j === 0);
        tl.set(s, { visibility: "hidden" }, 0); tl.set(s, { visibility: "visible" }, w.t);
        chegada(tl, s, w.t, g(3), 0.7);
        if (w.gatilho) tl.fromTo(s, { scale: 0.6 }, { keyframes: [{ scale: 1.12, duration: F(5) }, { scale: 1, duration: F(7) }], ease: "cubic.out", immediateRender: false }, w.t);
      });
      cresce(tl, lin, "height", l[0].t, li === 0);
    });
    saida(tl, bloco, item, g(20));
  }

  function Card(tl, item) {
    const c = camada(item, 20); vida(tl, c, item);
    const lado = item.formato === "lateral-esq" ? -1 : item.formato === "lateral-dir" ? 1 : 0;
    const w = Math.round((lado ? 0.56 : 0.84) * 880 * k), pad = g(5);
    const x0 = lado < 0 ? 60 * k : lado > 0 ? 940 * k - w : (W - w) / 2;
    const cy = lado ? H * 0.45 : (220 + 1280 * 0.3) * k;
    const card = el("div", `position:absolute;left:${x0}px;top:${cy}px;width:${w}px;transform:translateY(-50%);padding:${pad}px;border-radius:${g(3)}px;
      background:var(--fundo);border:${g(0.5)}px solid var(--marca);overflow:hidden;display:flex;flex-direction:column;justify-content:center;min-height:${g(6) + 2 * pad}px;`, c);
    const flash = el("div", "position:absolute;inset:0;background:var(--texto);opacity:0;", card);
    const t0 = item.gatilhos[0].t;
    tl.fromTo(card, { x: lado * -g(16), opacity: 0 }, { x: 0, opacity: 1, duration: F(16), ease: "expo.out", immediateRender: false }, t0);
    tl.set(card, { opacity: 0 }, 0);
    // um tamanho só para a lista: o maior que cabe em todas as linhas (como o Card do Remotion)
    const interno = w - pad * 2 - g(3), med = el("span", "position:absolute;visibility:hidden;font-weight:800;white-space:pre;text-transform:uppercase;font-size:" + 72 * k + "px", c);
    const base = Math.min(72 * k, ...item.gatilhos.map((x) => { med.textContent = x.palavra; return (72 * k * interno) / Math.max(1, med.offsetWidth); }));
    med.remove();
    item.gatilhos.forEach((x, i) => {
      const row = el("div", `display:flex;align-items:center;gap:${g(2)}px;overflow:visible;margin-top:${i ? g(2) : 0}px;`, card);
      el("div", `width:${g(1)}px;height:${base * 0.72}px;border-radius:${g(0.5)}px;background:var(--marca);flex:none;`, row);
      el("div", `font-weight:800;font-size:${base}px;line-height:${base * 1.2}px;color:var(--texto);white-space:pre;text-transform:uppercase;`, row, x.palavra);
      tl.set(row, { visibility: "hidden" }, 0); tl.set(row, { visibility: "visible" }, x.t);
      cresce(tl, row, "height", x.t, i === 0, 21, "power2.out");
      chegada(tl, row, x.t, g(3), 0.85);
      tl.fromTo(flash, { opacity: 0 }, { keyframes: [{ opacity: 0.35, duration: F(2) }, { opacity: 0, duration: F(6) }], ease: "none", immediateRender: false }, x.t);
    });
    saida(tl, card, item, g(24));
  }

  function TelaCheia(tl, item) {
    const c = camada(item, 25); vida(tl, c, item); c.style.background = "var(--fundo)";
    const dur = item.fim - item.ini;
    const fora = el("div", "position:absolute;inset:0;", c), dentro = el("div", "position:absolute;inset:0;", fora);
    tl.fromTo(fora, { scale: 1.18 }, { scale: 1, duration: F(75), ease: "power2.out", immediateRender: false }, item.ini);
    tl.fromTo(dentro, { scale: 1 }, { scale: 0.95, duration: dur, ease: "none", immediateRender: false }, item.ini);
    const mancha = (x, y, r) => el("div", `position:absolute;left:${x - r}px;top:${y - r}px;width:${2 * r}px;height:${2 * r}px;border-radius:50%;
      background:radial-gradient(circle, color-mix(in srgb, var(--marca) 22%, transparent) 0%, transparent 70%);`, dentro);
    const m1 = mancha(W * 0.05, H * 0.12, W * 0.5), m2 = mancha(W * 0.95, H * 0.9, W * 0.55);
    tl.fromTo(m1, { x: 0 }, { x: W * 0.04, duration: dur, ease: "none", immediateRender: false }, item.ini);
    tl.fromTo(m2, { x: 0, y: 0 }, { x: -W * 0.04, y: -H * 0.03, duration: dur, ease: "none", immediateRender: false }, item.ini);
    const grupo = el("div", `position:absolute;left:${60 * k}px;width:${880 * k}px;top:50%;transform:translateY(-50%);display:flex;flex-direction:column;align-items:center;gap:${g(3)}px;`, dentro);
    item.gatilhos.forEach((x, i) => {
      const ultimo = i === item.gatilhos.length - 1;
      const px = 120 * k;
      const lin = el("div", `overflow:visible;font-weight:800;font-size:${px}px;line-height:${px * 1.1}px;white-space:pre;text-transform:uppercase;color:${ultimo ? "var(--destaque)" : "var(--texto)"};`, grupo, x.palavra);
      cresce(tl, lin, "height", x.t, i === 0);
      tl.set(lin, { visibility: "hidden" }, 0); tl.set(lin, { visibility: "visible" }, x.t);
      chegada(tl, lin, x.t, g(6), 0.6);
    });
    if (item.saida !== "corte") saida(tl, c, item, g(88), 15, "power4.in");
  }

  window.HFMapa = { Enfase, Card, TelaCheia, PADRAO: { enfase: Enfase, sobreposicao: Card, "lateral-esq": Card, "lateral-dir": Card, "tela-cheia": TelaCheia } };
})();
