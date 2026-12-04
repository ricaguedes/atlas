// receitas.js — técnicas de motion com nome, em GSAP, para o HyperFrames (glossário: references/curvas-e-tempo.md).
// Tudo no timeline `tl` (pausado, por seek): nada de relógio nem Math.random (sorteio com semente). Tempos em segundos.
(function () {
  const F = (f) => f / FPS;
  const k = () => W / 1080;
  // sorteio com semente (mulberry32): o mesmo vídeo sai igual em todo render
  const sorteio = (semente) => { let a = semente >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

  // FUNDO — padrão infinito sem emenda (scrolling checkerboard / infinite pattern). Desloca um múltiplo exato do ladrilho
  // durante o plano todo (loop perfeito); "respirar" pulsa de leve (subtle background motion); "girar" inclina devagar.
  const PADROES = {
    xadrez: (a, b, t) => `repeating-conic-gradient(${a} 0% 25%, ${b} 0% 50%) 0 0 / ${t * 2}px ${t * 2}px`,
    grade: (a, b, t) => `linear-gradient(${b} 2px, transparent 2px) 0 0 / ${t}px ${t}px, linear-gradient(90deg, ${b} 2px, ${a} 2px) 0 0 / ${t}px ${t}px`,
    pontos: (a, b, t) => `radial-gradient(${b} ${t * 0.12}px, ${a} ${t * 0.14}px) 0 0 / ${t}px ${t}px`,
    listras: (a, b, t) => `repeating-linear-gradient(45deg, ${a} 0 ${t / 2}px, ${b} ${t / 2}px ${t}px)`,
  };
  function fundo(tl, el, o) {
    const t = Math.round((o.tam || 120) * k()), tipo = o.tipo || "xadrez";
    const a = o.cor1 || "var(--fundo)", b = o.cor2 || "color-mix(in srgb, var(--marca) 35%, var(--fundo))";
    const camada = document.createElement("div");
    const sobra = t * 4;  // a camada é maior que a tela: o deslocamento e o giro nunca mostram borda
    camada.style.cssText = `position:absolute;left:${-sobra}px;top:${-sobra}px;width:${W + 2 * sobra}px;height:${H + 2 * sobra}px;`;
    if (tipo === "gradiente") camada.style.background = `radial-gradient(60% 50% at 30% 30%, color-mix(in srgb, var(--marca) 45%, transparent), transparent), radial-gradient(50% 50% at 75% 70%, color-mix(in srgb, var(--destaque) 35%, transparent), transparent), ${a}`;
    else camada.style.background = PADROES[tipo === "chao" ? "grade" : tipo](a, b, t);
    el.prepend(camada);
    if (tipo === "chao") {  // CHÃO 3D: a grade deitada em perspectiva, some no horizonte e corre na direção da câmera (palco de cartões)
      el.style.background = a;
      Object.assign(camada.style, { left: `${-W}px`, width: `${3 * W}px`, top: `${-4 * H}px`, height: `${5 * H + sobra}px` });  // fundo longo: chega ao horizonte
      camada.style.maskImage = camada.style.webkitMaskImage = "linear-gradient(to top, #000 25%, transparent 70%)";
      gsap.set(camada, { rotationX: 64, transformOrigin: `50% ${5 * H}px`, transformPerspective: 900 * k() });  // dobra na base da tela
    }
    const ini = o.ini || 0, dur = o.dur, periodo = tipo === "xadrez" ? t * 2 : t;
    const passos = Math.max(1, Math.round((o.velocidade || 1) * dur / 2));  // ~1 ladrilho a cada 2 s, sempre um número inteiro: loop sem emenda
    const dir = tipo === "chao" ? "vertical" : o.direcao || "diagonal", dx = dir === "vertical" ? 0 : periodo * passos, dy = dir === "horizontal" ? 0 : periodo * passos;
    const camadas = (camada.style.background.match(/gradient\(/g) || [1]).length;
    if (tipo !== "gradiente") {
      const p = { u: 0 };  // o padrão desliza dentro da camada (background-position): a camada não sai do lugar, nunca mostra borda
      const pos = () => Array(camadas).fill(`${-dx * p.u}px ${-dy * p.u}px`).join(", ");
      tl.to(p, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => { camada.style.backgroundPosition = pos(); } }, ini);
    }
    if (o.respirar) tl.fromTo(camada, { scale: 1 }, { scale: 1.04, duration: dur / 2, ease: "sine.inOut", yoyo: true, repeat: 1, immediateRender: false }, ini);
    if (o.girar) tl.fromTo(camada, { rotation: 0 }, { rotation: o.girar, duration: dur, ease: "none", immediateRender: false }, ini);
    return camada;
  }

  // POP-IN com OVERSHOOT (bounce): cresce rápido, passa 6–13% do tamanho e volta. `forca` 1 = vida (4%), 2 = pop (9%), 3 = sticker (13%).
  function popIn(tl, el, t, forca = 2) {
    const ease = ["back.out(1.2)", "back.out(1.7)", "back.out(2.6)"][Math.min(2, Math.max(0, forca - 1))];
    tl.set(el, { opacity: 0, scale: 0 }, 0);
    tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: F(4), ease: "none", immediateRender: false }, t);
    tl.fromTo(el, { scale: 0 }, { scale: 1, duration: F(10 + 3 * forca), ease, immediateRender: false }, t);
  }

  // SQUASH & STRETCH: achata ao pousar e estica ao subir, volume constante (scaleX·scaleY ≈ 1). Só em elemento lúdico.
  function squash(tl, el, t, kf = 0.16) {
    tl.to(el, { keyframes: [{ scaleX: 1 - kf * 0.6, scaleY: 1 + kf, duration: F(4) }, { scaleX: 1 + kf, scaleY: 1 - kf, duration: F(4) },
      { scaleX: 1, scaleY: 1, duration: F(8), ease: "back.out(2)" }], immediateRender: false }, t);
  }

  // STICKER / COLAGEM: contorno branco grosso, sombra curta, leve rotação sorteada (com semente); entra com pop forte.
  function sticker(tl, el, t, semente = 1) {
    const r = sorteio(semente), rot = (r() * 2 - 1) * 8;
    el.style.filter = `drop-shadow(0 0 0 #fff) drop-shadow(${6 * k()}px 0 0 #fff) drop-shadow(-${6 * k()}px 0 0 #fff) drop-shadow(0 ${6 * k()}px 0 #fff)
      drop-shadow(0 -${6 * k()}px 0 #fff) drop-shadow(${8 * k()}px ${10 * k()}px 0 rgba(0,0,0,.25))`;
    tl.set(el, { rotation: rot - 12 }, 0);
    popIn(tl, el, t, 3);
    tl.fromTo(el, { rotation: rot - 12 }, { rotation: rot, duration: F(16), ease: "back.out(2.2)", immediateRender: false }, t);
  }

  // CURSOR: anda em ARCO (como mão), clique afunda e volta com mola + onda no ponto. pontos = [{x, y, t, clique}] em px.
  function cursor(tl, pai, pontos, cor = "#fff") {
    const c = document.createElement("div"), s = 72 * k();
    c.style.cssText = `position:absolute;left:0;top:0;width:${s}px;height:${s}px;z-index:60;transform-origin:8% 6%;`;
    c.innerHTML = `<svg viewBox="0 0 24 24" width="${s}" height="${s}"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="${cor}" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>`;
    pai.appendChild(c);
    tl.set(c, { x: pontos[0].x, y: pontos[0].y }, 0);
    for (let i = 1; i < pontos.length; i++) {
      const a = pontos[i - 1], b = pontos[i], dur = Math.max(F(12), b.t - a.t - F(2)), meio = { v: 0 };
      const cx = (a.x + b.x) / 2, cy = Math.min(a.y, b.y) - Math.abs(b.x - a.x) * 0.25;  // ponto de controle acima: arco
      tl.to(meio, { v: 1, duration: dur, ease: "power2.inOut", immediateRender: false,
        onUpdate: () => { const u = meio.v, m = 1 - u; gsap.set(c, { x: m * m * a.x + 2 * m * u * cx + u * u * b.x, y: m * m * a.y + 2 * m * u * cy + u * u * b.y }); } }, b.t - dur);  // o GSAP é dono do transform (o clique mexe na escala)
      if (b.clique) {
        tl.to(c, { keyframes: [{ scale: 0.82, duration: F(3) }, { scale: 1, duration: F(8), ease: "back.out(3)" }], immediateRender: false }, b.t);
        const o = document.createElement("div"), d = 90 * k();
        o.style.cssText = `position:absolute;left:${b.x - d / 2}px;top:${b.y - d / 2}px;width:${d}px;height:${d}px;border-radius:50%;border:${4 * k()}px solid var(--destaque);opacity:0;z-index:59;`;
        pai.appendChild(o);
        tl.fromTo(o, { scale: 0.2, opacity: 0.9 }, { scale: 1.4, opacity: 0, duration: F(14), ease: "expo.out", immediateRender: false }, b.t);
      }
    }
    return c;
  }

  // PARALLAX: camadas na mesma direção em velocidades diferentes (fundo devagar, frente rápido) = profundidade.
  function parallax(tl, camadas, dist, ini, dur) {
    camadas.forEach((el, i) => tl.fromTo(el, { x: 0 }, { x: -dist * (0.3 + 0.7 * i / Math.max(1, camadas.length - 1)), duration: dur, ease: "none", immediateRender: false }, ini));
  }

  // MÁQUINA DE ESCREVER: ~23 caracteres/s, cada letra com borda suave.
  function maquina(tl, el, t, cps = 23) {
    const txt = el.textContent; el.textContent = "";
    [...txt].forEach((ch, i) => { const s = document.createElement("span"); s.textContent = ch; s.style.opacity = 0; el.appendChild(s);
      tl.to(s, { opacity: 1, duration: F(3), ease: "none" }, t + i / cps); });
  }

  // MARCA-TEXTO: faixa da cor de destaque passa por trás da palavra da esquerda para a direita.
  function marcador(tl, el, t) {
    el.style.backgroundImage = "linear-gradient(transparent 55%, color-mix(in srgb, var(--destaque) 70%, transparent) 55%)";
    el.style.backgroundRepeat = "no-repeat";
    tl.fromTo(el, { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", duration: F(12), ease: "power2.out", immediateRender: false }, t);
  }

  // CONTADOR: número sobe com ease-out e trava no valor (só número real; formato pt-BR).
  function contador(tl, el, t, de, ate, dur = 1.2, casas = 0) {
    const v = { n: de }, fmt = (n) => n.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
    el.textContent = fmt(de);
    tl.to(v, { n: ate, duration: dur, ease: "power3.out", immediateRender: false, onUpdate: () => { el.textContent = fmt(v.n); } }, t);
  }

  // TREMIDO DE DESENHO (boil / "on twos"): pequena variação sorteada que troca a cada 2 quadros (12 fps), cara de animação à mão.
  function tremido(tl, el, ini, dur, amp = 1.5, semente = 7) {
    const r = sorteio(semente), passo = F(2);
    for (let t = ini; t < ini + dur; t += passo) tl.set(el, { x: (r() * 2 - 1) * amp * k(), y: (r() * 2 - 1) * amp * k(), rotation: (r() * 2 - 1) * amp * 0.4 }, t);
  }

  // DEGRAUS (12 fps sobre curva suave): o elemento anda em micro-paradas, cara de colagem; a câmera continua lisa.
  // Use como ease: tl.to(el, {..., ease: Receitas.degraus("back.out(1.6)", 0.3)}).
  function degraus(base, dur, fps = 12) {
    const e = gsap.parseEase(base), n = Math.max(1, Math.round(dur * fps));
    return (p) => e(Math.floor(p * n) / n);
  }

  // CÍRCULO DE DESTAQUE: abre por trás do assunto em degraus (0,30 → 0,72 → 0,94 → 1 em ~0,45 s); é o fio do explicador.
  function circulo(tl, pai, t, cx, cy, raio) {
    const c = document.createElement("div");
    c.style.cssText = `position:absolute;left:${cx - raio}px;top:${cy - raio}px;width:${2 * raio}px;height:${2 * raio}px;border-radius:50%;background:var(--destaque);z-index:0;`;
    pai.prepend(c);
    tl.set(c, { scale: 0 }, 0);
    tl.to(c, { keyframes: [{ scale: 0.30, duration: F(4) }, { scale: 0.72, duration: F(4) }, { scale: 0.943, duration: F(3) }, { scale: 1, duration: F(3) }], ease: "none" }, t);
    return c;
  }

  // SETA DESENHADA com rótulo (≤ 3 palavras): o traço se desenha e a ponta toca o assunto (x2, y2). Cor padrão: contorno
  // (escura, para papel claro); em fundo escuro passe "var(--texto)".
  function seta(tl, pai, t, x1, y1, x2, y2, rotulo = "", cor = "var(--contorno)") {
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), w = 6 * k();
    svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;z-index:55;";
    const mx = (x1 + x2) / 2 + (y2 - y1) * 0.25, my = (y1 + y2) / 2 - (x2 - x1) * 0.25;  // curva: arco suave
    const ang = Math.atan2(y2 - my, x2 - mx), pa = 26 * k();
    const d = `M${x1},${y1} Q${mx},${my} ${x2},${y2} M${x2 - pa * Math.cos(ang - 0.5)},${y2 - pa * Math.sin(ang - 0.5)} L${x2},${y2} L${x2 - pa * Math.cos(ang + 0.5)},${y2 - pa * Math.sin(ang + 0.5)}`;
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", d); path.setAttribute("fill", "none"); path.setAttribute("stroke", cor);
    path.setAttribute("stroke-width", w); path.setAttribute("stroke-linecap", "round"); path.setAttribute("stroke-linejoin", "round");
    svg.appendChild(path); pai.appendChild(svg);
    const L = 4000;
    path.style.strokeDasharray = L; path.style.strokeDashoffset = L;
    tl.to(path, { strokeDashoffset: 0, duration: F(12), ease: degraus("power2.out", F(12)) }, t);
    if (rotulo) {
      const r = document.createElement("div");
      r.textContent = rotulo;
      r.style.cssText = `position:absolute;left:${x1}px;top:${y1}px;transform:translate(-50%,-120%);font-weight:800;font-size:${40 * k()}px;text-transform:uppercase;color:${cor};z-index:56;white-space:nowrap;`;
      pai.appendChild(r);
      popIn(tl, r, t - 0.05, 2);
    }
    return svg;
  }

  // VIRA (plano contínuo): o elemento `de` voa até o lugar e o tamanho de `para` e troca por ele no meio do caminho.
  // Medido no DOM (FLIP): funciona com qualquer par de elementos já posicionados.
  function vira(tl, de, para, t, dur = 0.7) {
    const a = de.getBoundingClientRect(), b = para.getBoundingClientRect();
    const dx = b.left + b.width / 2 - (a.left + a.width / 2), dy = b.top + b.height / 2 - (a.top + a.height / 2);
    tl.set(para, { opacity: 0 }, 0);
    tl.to(de, { x: dx, y: dy, scaleX: b.width / a.width, scaleY: b.height / a.height, duration: dur, ease: "power3.inOut" }, t);
    tl.fromTo(para, { opacity: 0 }, { opacity: 1, duration: dur * 0.35, ease: "none", immediateRender: false }, t + dur * 0.5);
    tl.to(de, { opacity: 0, duration: dur * 0.35, ease: "none" }, t + dur * 0.5);
  }

  // CONTORNO À MÃO: elipse de caneta que se desenha em volta do assunto (retângulo x, y, w, h em px), passa ~15% do ponto
  // de partida e não fecha certinho (traço de mão, com semente). Para o número ou a frase da prova num print.
  function contorno(tl, pai, t, x, y, w, h, cor = "var(--destaque)", semente = 3, esc = 1) {  // esc: zoom de quem contém (folga e traço não engordam)
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), r = sorteio(semente);
    svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;z-index:55;";
    const cx = x + w / 2, cy = y + h / 2, rx = w / 2 + 18 * k() / esc, ry = h / 2 + 14 * k() / esc, a0 = -2.4, voltas = 1.15, n = 48, pts = [];
    for (let i = 0; i <= n; i++) {
      const u = i / n, a = a0 + u * voltas * 2 * Math.PI, e = 1 + (r() - 0.5) * 0.05 + u * 0.06;  // raio cresce: a ponta passa por fora
      pts.push(`${(cx + rx * e * Math.cos(a)).toFixed(1)},${(cy + ry * e * Math.sin(a)).toFixed(1)}`);
    }
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", "M" + pts.join(" L")); path.setAttribute("fill", "none"); path.setAttribute("stroke", cor);
    path.setAttribute("stroke-width", 6 * k() / esc); path.setAttribute("stroke-linecap", "round"); path.setAttribute("stroke-linejoin", "round");
    svg.appendChild(path); pai.appendChild(svg);
    const L = 2 * Math.PI * Math.max(rx, ry) * voltas * 1.2;
    path.style.strokeDasharray = L; path.style.strokeDashoffset = L;
    tl.to(path, { strokeDashoffset: 0, duration: F(15), ease: "power2.inOut" }, t);
    return svg;
  }

  // RISCAR (checklist): traço passa da esquerda para a direita sobre o item e o texto apaga para 55%. Item feito da pauta.
  function riscar(tl, el, t, cor = "currentColor") {
    el.style.backgroundImage = `linear-gradient(${cor}, ${cor})`;
    el.style.backgroundRepeat = "no-repeat"; el.style.backgroundPosition = "0 55%";
    tl.fromTo(el, { backgroundSize: `0% ${4 * k()}px` }, { backgroundSize: `100% ${4 * k()}px`, duration: F(8), ease: "power2.out", immediateRender: false }, t);
    tl.to(el, { opacity: 0.55, duration: F(6), ease: "none" }, t + F(6));
  }

  // RÓTULO APONTADO: fio fino sai do ponto (x, y) da pessoa ou coisa e termina na etiqueta curta ("EU", nome).
  // O fio se desenha em 8 f; a etiqueta entra com pop no fim dele. lado: 1 = direita, -1 = esquerda.
  function rotulo(tl, pai, t, x, y, texto, lado = 1, cor = "var(--destaque)") {
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), L = 160 * k();
    svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;z-index:55;";
    const ln = document.createElementNS(ns, "line");
    ln.setAttribute("x1", x); ln.setAttribute("y1", y); ln.setAttribute("x2", x + lado * L); ln.setAttribute("y2", y - L * 0.35);
    ln.setAttribute("stroke", cor); ln.setAttribute("stroke-width", 3 * k()); ln.setAttribute("stroke-linecap", "round");
    ln.style.strokeDasharray = L * 1.2; ln.style.strokeDashoffset = L * 1.2;
    svg.appendChild(ln); pai.appendChild(svg);
    tl.to(ln, { strokeDashoffset: 0, duration: F(8), ease: "power2.out" }, t);
    const e = document.createElement("div");
    e.textContent = texto;
    e.style.cssText = `position:absolute;left:${x + lado * L}px;top:${y - L * 0.35}px;transform:translate(${lado > 0 ? "8%" : "-108%"},-50%);font-weight:800;font-size:${34 * k()}px;text-transform:uppercase;color:${cor};z-index:56;white-space:nowrap;`;
    pai.appendChild(e);
    popIn(tl, e, t + F(6), 1);
    return svg;
  }

  // NOME (crédito de quem fala): nome em caixa-alta sobe por máscara; cargo embaixo, menor, na fonte de acento (serifa itálica)
  // e na cor de destaque, 4 f depois. Perto da pessoa, nunca sobre o rosto. Sai em ~70% do tempo de entrada.
  function nome(tl, pai, t, x, y, quem, cargo = "", fim = null) {
    const caixa = document.createElement("div");
    caixa.style.cssText = `position:absolute;left:${x}px;top:${y}px;z-index:56;line-height:1.05;`;
    caixa.innerHTML = `<div style="overflow:hidden"><div class="n1" style="font-weight:800;font-size:${44 * k()}px;text-transform:uppercase;color:var(--texto);white-space:nowrap"></div></div>` +
      (cargo ? `<div class="n2" style="font-family:var(--fonte-acento, Georgia, serif);font-style:italic;font-size:${30 * k()}px;color:var(--destaque);white-space:nowrap"></div>` : "");
    caixa.querySelector(".n1").textContent = quem;
    if (cargo) caixa.querySelector(".n2").textContent = cargo;
    pai.appendChild(caixa);
    const n1 = caixa.querySelector(".n1"), n2 = caixa.querySelector(".n2");
    tl.set(n1, { yPercent: 110 }, 0);
    tl.to(n1, { yPercent: 0, duration: F(12), ease: "expo.out" }, t);
    if (n2) { tl.set(n2, { opacity: 0, y: 10 * k() }, 0); tl.to(n2, { opacity: 1, y: 0, duration: F(10), ease: "power3.out" }, t + F(4)); }
    if (fim) tl.to(caixa, { opacity: 0, y: -12 * k(), duration: F(8), ease: "power3.in" }, fim - F(8));
    return caixa;
  }

  window.Receitas = { fundo, popIn, squash, sticker, cursor, parallax, maquina, marcador, contador, tremido, sorteio, degraus, circulo, seta, vira,
    contorno, riscar, rotulo, nome };
})();
