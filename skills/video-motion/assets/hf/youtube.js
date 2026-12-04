// youtube.js — peças de edição de vídeo longo (gameplay, notícia, desafio) para o mapa: Contador, Capitulo, Conceito,
// Flash, Encolhe, Tensao, Tarjas, Comentario, Destaque. Medidas: video-gameplay/references/youtube-longo.md.
// Usam os blocos do mapa.js (HFMapaUtil). Tempo absoluto do vídeo em segundos; nada de relógio nem acaso.
(function () {
  const { el, camada, vida, F, k } = window.HFMapaUtil;
  const fim = (item) => item.fim;

  // CONTADOR / PLACAR sob a câmera do rosto: pílula "RÓTULO [ícone] N"; cada gatilho soma 1 (ou dados.valores[i]),
  // com piscada clara e pulo de escala 1 → 1,3 → 1 em ~1,2 s. dados: {rotulo, inicio, icone, cor, x, y, w, curto}
  function Contador(tl, item) {
    const d = item.dados || {}, c = camada(item, 34); vida(tl, c, item);
    const w = W * (d.w ?? 0.23), h = w * 0.21;
    const pil = el("div", `position:absolute;left:${W * (d.x ?? 0.015)}px;top:${H * (d.y ?? 0.66)}px;width:${w}px;height:${h}px;border-radius:${h * 0.28}px;` +
      `background:${d.cor || "var(--marca)"};border:${Math.max(2, h * 0.06)}px solid color-mix(in srgb, var(--texto) 55%, transparent);` +
      `display:flex;align-items:center;justify-content:center;gap:${h * 0.18}px;font-weight:900;color:var(--texto);font-size:${h * 0.5}px;` +
      `text-transform:uppercase;transform-origin:0% 0%;-webkit-text-stroke:${h * 0.03}px var(--contorno);paint-order:stroke;`, c);
    el("span", "", pil, d.rotulo || "");
    if (d.icone) el("span", `font-size:${h * 0.55}px;`, pil, d.icone);
    const num = el("span", "font-variant-numeric:tabular-nums;", pil);
    const fmt = (n) => (d.curto && n >= 1000 ? (n / 1000).toFixed(n % 1000 ? 1 : 0).replace(".", ",") + "K" : String(n));
    const brilho = el("div", `position:absolute;inset:0;border-radius:inherit;background:var(--texto);opacity:0;`, pil);
    const ini0 = d.inicio || 0, ts = item.gatilhos.map((g) => g.t);
    const vals = ts.map((_, i) => (d.valores && d.valores[i] != null ? d.valores[i] : ini0 + i + 1));
    const ultimo = (t) => { let n = 0; while (n < ts.length && ts[n] <= t + 1e-6) n++; return n; };
    const sobe = F(5), desce = F(30);  // pulo 1 → 1,3 (expo.out) → 1 (power2.inOut); piscada de 6 quadros
    const p = { u: 0 }, dur = item.fim - item.ini;  // tudo sai do tempo do quadro: o render busca quadros em qualquer ordem
    const poe = (t) => {
      const n = ultimo(t), dt = n ? t - ts[n - 1] : 1e9;
      num.textContent = fmt(n ? vals[n - 1] : ini0);
      const esc = dt < sobe ? 1 + 0.3 * gsap.parseEase("expo.out")(dt / sobe) : dt < sobe + desce ? 1.3 - 0.3 * gsap.parseEase("power2.inOut")((dt - sobe) / desce) : 1;
      pil.style.transform = `scale(${esc})`;
      brilho.style.opacity = dt < F(6) ? 0.7 * (1 - dt / F(6)) : 0;
    };
    num.textContent = fmt(ini0);
    tl.to(p, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => poe(item.ini + p.u * dur) }, item.ini);
  }

  // CAPÍTULO: "PARTE N" pequeno + título grande em fundo escuro com grão; o texto acende do cinza ao branco em ~1 s.
  // dados: {parte, titulo}. Ocupa a tela toda (formato tela-cheia); ~4 s.
  function Capitulo(tl, item) {
    const d = item.dados || {}, c = camada(item, 45); vida(tl, c, item);
    const grao = "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.13'/></svg>\")";
    const fundo = el("div", `position:absolute;inset:0;background:${grao}, radial-gradient(60% 50% at 30% 40%, color-mix(in srgb, var(--texto) 9%, transparent), transparent), var(--contorno);`, c);
    tl.fromTo(fundo, { backgroundPosition: "0px 0px, 0% 0%, 0 0" }, { backgroundPosition: `${W * 0.04}px ${H * 0.03}px, 20% 10%, 0 0`, duration: fim(item) - item.ini, ease: "none", immediateRender: false }, item.ini);
    const caixa = el("div", "position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;", c);
    const px = Math.min(W, H) * 0.11;
    const a = el("div", `font-weight:700;font-size:${px * 0.32}px;letter-spacing:.3em;text-transform:uppercase;`, caixa, d.parte || "");
    const b = el("div", `font-weight:900;font-size:${px}px;line-height:1;text-transform:uppercase;letter-spacing:-0.01em;max-width:${W * 0.86}px;`, caixa, d.titulo || "");
    a.style.color = b.style.color = "var(--texto)";  // acende do cinza ao branco: opacidade sobre o fundo escuro
    [a, b].forEach((x, i) => tl.fromTo(x, { opacity: 0.22, filter: "blur(6px)" },
      { opacity: 1, filter: "blur(0px)", duration: 1, ease: "power2.out", immediateRender: false }, item.ini + i * F(4)));
    tl.set([a, b], { opacity: 0.22 }, 0);
  }

  // PALAVRA-CONCEITO: uma palavra em serifa itálica com ponto final, no centro, sobre preto (ou o vídeo escurecido).
  // Entra com desfoque → nítido em ~0,8 s. dados: {texto, fundo: "preto" | "escurecer"}.
  function Conceito(tl, item) {
    const d = item.dados || {}, c = camada(item, 44); vida(tl, c, item);
    el("div", `position:absolute;inset:0;background:${d.fundo === "escurecer" ? "color-mix(in srgb, var(--contorno) 65%, transparent)" : "var(--contorno)"};`, c);
    const t = el("div", `position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center;font-family:var(--fonte-acento, Georgia, serif);` +
      `font-style:italic;font-size:${Math.min(W, H) * 0.12}px;color:var(--texto);`, c, d.texto || "");
    tl.fromTo(t, { opacity: 0, filter: "blur(14px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.8, ease: "power2.out", immediateRender: false }, item.ini);
    tl.set(t, { opacity: 0 }, 0);
  }

  // FLASH branco de virada (2–4 quadros, pico ~75%): marque o som com storyboard.batidas forte (impacto no mesmo quadro).
  function Flash(tl, item) {
    const d = item.dados || {}, c = camada(item, 48); vida(tl, c, item);
    const b = el("div", "position:absolute;inset:0;background:var(--texto);opacity:0;", c);
    tl.to(b, { keyframes: [{ opacity: d.pico ?? 0.75, duration: F(1) }, { opacity: 0, duration: F(d.quadros ?? 3) }], ease: "none" }, item.ini);
  }

  // ENCOLHE (piada, morte, "silêncio"): o vídeo encolhe, inclina e (opcional) fica em P&B sobre preto, e volta no fim.
  // dados: {escala: 0.8, giro: 4, pb: true}. Mexe no plano do material inteiro.
  function Encolhe(tl, item) {
    const d = item.dados || {}, c = camada(item, 0); vida(tl, c, item);
    const cena = document.getElementById("cena"), pl = cena && cena.closest(".plano");
    if (!pl) return;
    const preto = el("div", "position:absolute;inset:0;background:var(--contorno);z-index:0;visibility:hidden;", document.getElementById("root"));
    tl.set(preto, { visibility: "visible" }, item.ini); tl.set(preto, { visibility: "hidden" }, item.fim);
    const esc = d.escala ?? 0.8, giro = d.giro ?? 4, pb = d.pb === false ? 0 : 1, dur = item.fim - item.ini;
    const entra = Math.min(F(8), dur / 3), sai = Math.min(F(6), dur / 3), p = { u: 0 };
    const poe = (t) => {  // função do tempo do quadro: entra, deriva devagar, volta; fora do item, identidade
      const k_ = t <= 0 || t >= dur ? 0 : t < entra ? gsap.parseEase("power3.out")(t / entra) : t > dur - sai ? 1 - gsap.parseEase("power3.in")((t - (dur - sai)) / sai) : 1;
      const deriva = t > entra && t < dur - sai ? 0.3 * Math.sin(Math.PI * (t - entra) / Math.max(1e-3, dur - entra - sai)) : 0;
      gsap.set(pl, { scale: 1 + (esc - 1) * k_, rotation: giro * k_ * (1 + deriva), filter: `grayscale(${pb * k_})` });
    };
    tl.to(p, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => poe(p.u * dur) }, item.ini);
  }

  // TENSÃO: brilho colorido por dentro das bordas, pulsando ~2 vezes por segundo e trocando de cor (luta, quase encontro).
  // dados: {cores: [css...]} (padrão: perigo → destaque).
  function Tensao(tl, item) {
    const d = item.dados || {}, c = camada(item, 30); vida(tl, c, item);
    const cores = d.cores || ["var(--video-perigo, #ff2d2d)", "var(--destaque)"];
    const dur = item.fim - item.ini, n = Math.max(1, Math.round(dur * 2)), fatia = dur / cores.length;
    const pulsa = el("div", "position:absolute;inset:0;opacity:0;", c);  // pulso ~2 por segundo na camada de fora
    tl.fromTo(pulsa, { opacity: 0.65 }, { opacity: 1, duration: dur / n / 2, ease: "sine.inOut", yoyo: true, repeat: n * 2 - 1, immediateRender: false }, item.ini);
    cores.forEach((cor, i) => {  // uma camada por cor (sombra com var() não interpola): a cor troca por troca de opacidade
      const b = el("div", `position:absolute;inset:0;box-shadow:inset 0 0 ${W * 0.07}px ${W * 0.02}px ${cor};opacity:${i ? 0 : 1};`, pulsa);
      if (i) tl.to(b, { opacity: 1, duration: fatia * 0.5, ease: "sine.inOut" }, item.ini + fatia * (i - 0.25));
    });
  }

  // TARJAS de narração/montagem: barras escuras em cima e embaixo (~6% cada) que entram em 6 f.
  function Tarjas(tl, item) {
    const d = item.dados || {}, c = camada(item, 31); vida(tl, c, item);
    const h = H * (d.altura ?? 0.06);
    const cima = el("div", `position:absolute;left:0;right:0;top:0;height:${h}px;background:var(--contorno);`, c);
    const baixo = el("div", `position:absolute;left:0;right:0;bottom:0;height:${h}px;background:var(--contorno);`, c);
    tl.fromTo(cima, { yPercent: -100 }, { yPercent: 0, duration: F(6), ease: "power3.out", immediateRender: false }, item.ini);
    tl.fromTo(baixo, { yPercent: 100 }, { yPercent: 0, duration: F(6), ease: "power3.out", immediateRender: false }, item.ini);
  }

  // COMENTÁRIO do editor: frase curta em minúsculas com ponto final, tom de chat, no canto de cima (4–6 s).
  function Comentario(tl, item) {
    const d = item.dados || {}, c = camada(item, 36); vida(tl, c, item);
    const t = el("div", `position:absolute;left:${W * 0.04}px;top:${H * 0.06}px;max-width:${W * 0.6}px;font-weight:800;font-size:${Math.min(W, H) * 0.05}px;` +
      `color:var(--texto);-webkit-text-stroke:${Math.min(W, H) * 0.006}px var(--contorno);paint-order:stroke;`, c, (d.texto || "").toLowerCase());
    const fd = Math.min(F(6), (item.fim - item.ini) / 3);
    tl.fromTo(t, { opacity: 0 }, { opacity: 1, duration: fd, ease: "none", immediateRender: false }, item.ini);
    tl.set(t, { opacity: 0 }, 0);
    tl.to(t, { opacity: 0, duration: fd, ease: "none" }, item.fim - fd);
  }

  // DESTAQUE: 1–4 palavras em caixa-alta branca com contorno (data, horário, chamada) na linha da legenda; pop 1,1 → 1
  // em 3 quadros; atravessa cortes. Use com formato "enfase" (a legenda some enquanto ele está na tela).
  function Destaque(tl, item) {
    const d = item.dados || {}, c = camada(item, 46); vida(tl, c, item);
    const t = el("div", `position:absolute;left:0;right:0;top:${H * (d.y ?? 0.8)}px;text-align:center;font-weight:900;font-size:${Math.min(W, H) * 0.085}px;` +
      `text-transform:uppercase;color:var(--texto);-webkit-text-stroke:${Math.min(W, H) * 0.01}px var(--contorno);paint-order:stroke;`, c, d.texto || "");
    tl.fromTo(t, { scale: 1.1 }, { scale: 1, duration: F(3), ease: "power2.out", immediateRender: false }, item.ini);
  }

  Object.assign(window, { Contador, Capitulo, Conceito, Flash, Encolhe, Tensao, Tarjas, Comentario, Destaque });
})();
