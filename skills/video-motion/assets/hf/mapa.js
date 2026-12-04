// hf-mapa.js — itens do mapa.json em GSAP (equivalente a Enfase / Card / TelaCheia do mapa.tsx).
// Recentrar = cada palavra/linha nova cresce de 0 até o tamanho natural (15 f, power3.out) dentro de um flex centrado:
// o navegador recentra o grupo sozinho, como o grupoCentrado do Remotion. Tudo em tempo absoluto do vídeo (s).
(function () {
  const F = (f) => f / FPS; // frames → s
  const g = (n) => n * 8 * (W / 1080);
  const k = W / 1080;
  const EIN = { opacity: 0, y: 0, scale: 0.7, filter: "blur(12px)" };
  const el = (tag, css, pai, txt) => { const e = document.createElement(tag); e.style.cssText = css; if (txt != null) e.textContent = txt; if (pai) pai.appendChild(e); return e; };
  // item com na_cena: a camada mora dentro da câmera do material (anda com punch e zoom, como um objeto do lugar)
  const camada = (item, z) => el("div", `position:absolute;inset:0;visibility:hidden;z-index:${z};`, (item.na_cena && document.getElementById("cena")) || document.getElementById("mapa"));
  // rosto no quadro f do vídeo, em px do material: [x, y, altura] (window.ROSTO vem do camera.json pelo montar_hf.py)
  const rostoEm = (f) => window.ROSTO && window.ROSTO[Math.min(Math.max(f - (window.ROSTO0 || 0), 0), window.ROSTO.length - 1)];
  // ancora "rosto": a camada anda o quanto o rosto andou desde a entrada do item (desenhe o item no lugar certo para o 1º quadro)
  const segue = (tl, c, item) => {
    const f0 = Math.round(item.ini * FPS), r0 = rostoEm(f0);
    if (!r0) return;
    const p = { f: f0 };
    const poe = (f) => { const r = rostoEm(f); c.style.transform = `translate(${r[0] - r0[0]}px, ${r[1] - r0[1]}px)`; };
    tl.to(p, { f: Math.round(item.fim * FPS), duration: item.fim - item.ini, ease: "none", immediateRender: false, onUpdate: () => poe(Math.round(p.f)) }, item.ini);
    poe(f0);
  };
  const vida = (tl, c, item) => { tl.set(c, { visibility: "visible" }, item.ini); tl.set(c, { visibility: "hidden" }, item.fim); if (item.ancora === "rosto") segue(tl, c, item); };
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

  // PAUTA (checklist do dia): cartão em perspectiva no canto, como um objeto da cena (na_cena: true). Item atual nítido,
  // os próximos desfocados (sem spoiler), os feitos com check e riscados. Cada gatilho conclui o próximo item.
  // dados: {titulo, itens: [texto], feitos: n já concluídos na entrada, lado: "dir"|"esq", angulo: 16, topo: 0.12, largura: 0.3}
  function Pauta(tl, item) {
    const d = item.dados || {}, lado = d.lado === "esq" ? -1 : 1, rot = -lado * (d.angulo ?? 16);
    const c = camada(item, 30); vida(tl, c, item);
    const L = Math.round(Math.min(W, H) * (d.largura || 0.3)), fs = L * 0.085, feitos = d.feitos || 0;
    const card = el("div", `position:absolute;top:${H * (d.topo ?? 0.12)}px;${lado > 0 ? "right" : "left"}:${W * 0.05}px;width:${L}px;` +
      `padding:${L * 0.08}px ${L * 0.09}px;border-radius:${L * 0.07}px;background:var(--video-cartao, #ffffff);color:var(--video-cartao-texto, #111111);` +
      `box-shadow:0 ${L * 0.06}px ${L * 0.16}px color-mix(in srgb, var(--contorno) 40%, transparent);font-weight:600;`, c);
    el("div", `font-weight:800;font-size:${L * 0.13}px;text-align:center;margin-bottom:${L * 0.05}px;letter-spacing:-0.01em;`, card, d.titulo || "");
    const linhas = (d.itens || []).map((txt, i) => {
      const row = el("div", `display:flex;align-items:center;gap:${fs * 0.5}px;font-size:${fs}px;margin:${fs * 0.45}px 0;`, card);
      const bola = el("div", `position:relative;flex:none;width:${fs}px;height:${fs}px;border-radius:50%;border:${Math.max(2, fs * 0.08)}px solid currentColor;`, row);
      const ok = el("div", `position:absolute;inset:-${fs * 0.1}px;border-radius:50%;background:var(--video-ok, #22c55e);display:flex;align-items:center;justify-content:center;`, bola);
      ok.innerHTML = `<svg viewBox="0 0 24 24" width="${fs * 0.75}" height="${fs * 0.75}"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
      const rot_ = el("div", "position:relative;white-space:nowrap;", row, txt);
      const risco = el("div", `position:absolute;left:0;top:52%;height:${Math.max(2, fs * 0.09)}px;width:0;background:currentColor;`, rot_);
      tl.set(ok, { scale: i < feitos ? 1 : 0 }, 0);
      tl.set(risco, { width: i < feitos ? "100%" : "0%" }, 0);
      tl.set(rot_, { filter: i > feitos ? `blur(${fs * 0.22}px)` : "blur(0px)" }, 0);
      return { ok, risco, rot_ };
    });
    tl.fromTo(card, { rotationY: rot * 4, opacity: 0, transformPerspective: 1400 * k, transformOrigin: lado > 0 ? "100% 50%" : "0% 50%" },
      { rotationY: rot, opacity: 1, duration: F(18), ease: "expo.out", immediateRender: false }, item.ini);
    tl.set(card, { rotationY: rot * 4, opacity: 0, transformPerspective: 1400 * k, transformOrigin: lado > 0 ? "100% 50%" : "0% 50%" }, 0);
    item.gatilhos.forEach((g, j) => {
      const a = linhas[feitos + j], b = linhas[feitos + j + 1];
      if (!a) return;
      tl.to(a.ok, { keyframes: [{ scale: 1.25, duration: F(5) }, { scale: 1, duration: F(5) }], ease: "power2.out" }, g.t);
      tl.to(a.risco, { width: "100%", duration: F(8), ease: "power2.out" }, g.t + F(3));
      if (b) tl.to(b.rot_, { filter: "blur(0px)", duration: F(10), ease: "power2.out" }, g.t + F(6));
    });
    if (item.saida !== "corte") tl.to(card, { rotationY: rot * 4, opacity: 0, duration: F(11), ease: "expo.in" }, item.fim - F(11));
  }

  // ONDA: linha do som correndo na base do quadro (o nível de cada quadro anda da direita para a esquerda).
  // Precisa de NIVEIS (o montar_hf.py mede o áudio quando o mapa usa Onda). dados: {altura: 0.09, base: 0.97, pontos: 96}
  function Onda(tl, item) {
    const d = item.dados || {}, c = camada(item, 25); vida(tl, c, item);
    const N = d.pontos || 96, alt = H * (d.altura || 0.09), base = H * (d.base || 0.97), passo = W / (N - 1);
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
    svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;";
    svg.innerHTML = `<defs><linearGradient id="onda-${item.id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--texto)" stop-opacity=".45"/><stop offset="1" stop-color="var(--texto)" stop-opacity="0"/></linearGradient></defs>`;
    const area = document.createElementNS(ns, "path"), linha = document.createElementNS(ns, "path");
    area.setAttribute("fill", `url(#onda-${item.id})`);
    linha.setAttribute("fill", "none"); linha.setAttribute("stroke", "var(--texto)"); linha.setAttribute("stroke-width", 3 * k);
    svg.append(area, linha); c.appendChild(svg);
    const niv = (f) => (window.NIVEIS && window.NIVEIS[f]) || 0;  // o montar_hf.py põe window.NIVEIS
    const desenha = (f) => {
      const ys = Array.from({ length: N }, (_, i) => base - Math.pow(niv(f - (N - 1 - i)), 2.6) * alt * Math.pow(Math.sin(Math.PI * i / (N - 1)), 0.35));
      let dd = `M0,${ys[0]}`;
      for (let i = 1; i < N; i++) dd += ` Q${(i - 1) * passo},${ys[i - 1]} ${(i - 0.5) * passo},${(ys[i - 1] + ys[i]) / 2}`;
      dd += ` L${W},${ys[N - 1]}`;
      linha.setAttribute("d", dd); area.setAttribute("d", dd + ` L${W},${H} L0,${H} Z`);
    };
    const f0 = Math.round(item.ini * FPS), p = { f: f0 };
    tl.to(p, { f: Math.round(item.fim * FPS), duration: item.fim - item.ini, ease: "none", immediateRender: false, onUpdate: () => desenha(Math.round(p.f)) }, item.ini);
    desenha(f0);
  }

  // CRÉDITO PRESO AO ROSTO: nome (caixa-alta, grosso) e cargo (serifa itálica na cor de destaque) ao lado da cabeça,
  // na altura dos olhos, do lado livre, com um fio curvo que desce até o ombro; anda com o rosto (ancora automática).
  // dados: {nome, cargo, lado: "auto"|"esq"|"dir", fio: true}. Medido: ~1,9 largura de rosto do centro, 0,2 altura de rosto acima.
  function Credito(tl, item) {
    const d = item.dados || {}, c = camada(item, 32); vida(tl, c, item);
    const r = rostoEm(Math.round(item.ini * FPS)) || [W * 0.5, H * 0.4, H * 0.25];
    const [fx, fy, fh] = r, lado = d.lado === "dir" ? 1 : d.lado === "esq" ? -1 : (fx > W / 2 ? -1 : 1);
    const px = Math.min(90 * k, Math.max(30 * k, fh * 0.24)), borda = fx + lado * fh * 0.75;
    const bloco = el("div", `position:absolute;top:${fy - fh * 0.18}px;${lado < 0 ? `right:${W - borda}px` : `left:${borda}px`};` +
      `transform:translateY(-50%);text-align:${lado < 0 ? "right" : "left"};line-height:1.02;white-space:nowrap;`, c);  // bloco centrado na altura dos olhos
    const m1 = el("div", "overflow:hidden;", bloco), n1 = el("div", `font-weight:800;font-size:${px}px;text-transform:uppercase;color:var(--texto);letter-spacing:-0.01em;`, m1, d.nome || "");
    const n2 = d.cargo ? el("div", `font-family:var(--fonte-acento, Georgia, serif);font-style:italic;font-weight:800;font-size:${px * 0.72}px;text-transform:uppercase;color:var(--destaque);`, bloco, d.cargo) : null;
    const cabe = (lado < 0 ? borda - W * 0.03 : W * 0.97 - borda) / 1.2;  // margem da tela, com folga para o zoom da câmera
    if (bloco.offsetWidth > cabe) { const f = cabe / bloco.offsetWidth; n1.style.fontSize = px * f + "px"; if (n2) n2.style.fontSize = px * 0.72 * f + "px"; }
    tl.set(n1, { yPercent: 110 }, 0); tl.to(n1, { yPercent: 0, duration: F(10), ease: "expo.out" }, item.ini);
    if (n2) { tl.set(n2, { opacity: 0, y: px * 0.2 }, 0); tl.to(n2, { opacity: 1, y: 0, duration: F(9), ease: "power3.out" }, item.ini + F(3)); }
    if (d.fio !== false) {
      const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
      svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;";
      const x0 = borda + lado * fh * 0.25, y0 = fy - fh * 0.05, x1 = fx + lado * fh * 0.45, y1 = fy + fh * 1.0;  // sob o texto → ombro
      path.setAttribute("d", `M${x0},${y0} C${x0 + lado * fh * 0.35},${y0 + fh * 0.3} ${x0 - lado * fh * 0.3},${y1 - fh * 0.35} ${x1},${y1}`);
      path.setAttribute("fill", "none"); path.setAttribute("stroke", "var(--destaque)"); path.setAttribute("stroke-width", Math.max(2, px * 0.06)); path.setAttribute("stroke-linecap", "round");
      svg.appendChild(path); c.appendChild(svg);
      const L = fh * 3; path.style.strokeDasharray = L; tl.set(path, { strokeDashoffset: L }, 0);
      tl.to(path, { strokeDashoffset: 0, duration: F(10), ease: "power2.out" }, item.ini + F(2));
    }
    if (item.saida !== "corte") tl.to(bloco, { opacity: 0, duration: F(8), ease: "power3.in" }, item.fim - F(8));
  }

  window.Pauta = Pauta; window.Onda = Onda; window.Credito = Credito;
  window.HFMapaUtil = { el, camada, vida, F, k, rostoEm };  // peças de outros arquivos (youtube.js) usam os mesmos blocos
  window.HFMapa = { Enfase, Card, TelaCheia, Pauta, Onda, Credito, PADRAO: { enfase: Enfase, sobreposicao: Card, "lateral-esq": Card, "lateral-dir": Card, "tela-cheia": TelaCheia } };
})();
