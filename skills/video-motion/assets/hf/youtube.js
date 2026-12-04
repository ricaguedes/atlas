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

  // COMPOSITOR das camadas de efeito do plano gravado: um só tween do vídeo inteiro calcula, para o tempo do quadro, a
  // soma de todos os Encolhe e Efeito ativos (um dono por propriedade: #fx-enc = encolher/girar/P&B, #fx-ef = cor/tremida;
  // a transição continua dona do .plano). Assim o quadro sai igual em qualquer ordem de busca.
  const FX = { enc: [], ef: [], pronto: false };
  const compositor = (tl) => {
    if (FX.pronto) return;
    FX.pronto = true;
    const enc = document.getElementById("fx-enc"), ef = document.getElementById("fx-ef"), pl = enc && enc.closest(".plano");
    if (!enc) return;
    const total = parseFloat(document.getElementById("root").dataset.duration) || 1, p = { u: 0 };
    const poe = (t) => {
      const e = FX.enc.find((x) => x.ini <= t && t < x.fim);
      const v = e ? e.estado(t - e.ini) : { scale: 1, rotation: 0, pb: 0 };
      gsap.set(enc, { scale: v.scale, rotation: v.rotation, filter: v.pb ? `grayscale(${v.pb})` : "none" });
      pl.style.background = e ? "var(--contorno)" : "";
      const ativos = FX.ef.filter((x) => x.ini <= t && t < x.fim).map((x) => x.estado(t - x.ini));
      const filtro = ativos.map((x) => x.filtro).filter(Boolean).join(" ") || "none", mexe = ativos.find((x) => x.mexe);
      gsap.set(ef, { filter: filtro, x: mexe ? mexe.x : 0, y: mexe ? mexe.y : 0, scale: mexe ? mexe.scale : 1 });
    };
    poe(0);
    tl.to(p, { u: 1, duration: total, ease: "none", immediateRender: false, onUpdate: () => poe(p.u * total) }, 0);
  };

  // ENCOLHE (piada, morte, "silêncio"): o vídeo encolhe, inclina e (opcional) fica em P&B sobre preto, e volta no fim.
  // dados: {escala: 0.8, giro: 4, pb: true, seco, ate}. seco: corte direto na escala e queda linear até `ate` (morte).
  function Encolhe(tl, item) {
    const d = item.dados || {}, c = camada(item, 0); vida(tl, c, item);
    const esc = d.escala ?? 0.8, giro = d.giro ?? 4, pb = d.pb === false ? 0 : 1, dur = item.fim - item.ini;
    const seco = !!d.seco, entra = seco ? 0 : Math.min(F(8), dur / 3), sai = seco ? 0 : Math.min(F(6), dur / 3);
    FX.enc.push({ ini: item.ini, fim: item.fim, estado: (t) => {
      if (seco) { const u = t / dur; return { scale: esc + ((d.ate ?? esc) - esc) * u, rotation: giro * u, pb }; }
      const k_ = t < entra ? gsap.parseEase("power3.out")(t / entra) : t > dur - sai ? 1 - gsap.parseEase("power3.in")((t - (dur - sai)) / sai) : 1;
      const deriva = t > entra && t < dur - sai ? 0.3 * Math.sin(Math.PI * (t - entra) / Math.max(1e-3, dur - entra - sai)) : 0;
      return { scale: 1 + (esc - 1) * k_, rotation: giro * k_ * (1 + deriva), pb: pb * k_ };
    } });
    compositor(tl);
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

  // PRINT (notícia, site, post) estilo documentário. modo "tela": a página inteira entra e a câmera mergulha no trecho
  // (2,5–3× em ~0,6 s, com borrão), o marca-texto varre cada linha (esq → dir, ~1 s por linha, na palavra dita), um
  // círculo à mão fecha no ponto-chave e a câmera segue derivando e girando devagar até o corte. modo "cartao": o print
  // vira recorte com sombra e giro (use na_cena / ancora rosto para morar ao lado de quem fala).
  // dados: {imagem, modo, destaques: [{x,y,w,h}] (frações da imagem; achar_trecho.py), circulo: {x,y,w,h}, cor, cor_circulo,
  //         zoom: 2.6, giro: -3, fundo: "branco"|"preto"|"nenhum", x, y, w (cartão, frações do quadro)}. Gatilhos: um por
  //         destaque (o da vez começa a varrer) e, se sobrar, o do círculo.
  function Print(tl, item) {
    const d = item.dados || {}, c = camada(item, 42); vida(tl, c, item);
    const iw = d._w || 1600, ih = d._h || 1000, tela = d.modo !== "cartao", dur = item.fim - item.ini;
    if (tela && d.fundo !== "nenhum") el("div", `position:absolute;inset:0;background:${d.fundo === "preto" ? "var(--contorno)" : "var(--video-papel, #ffffff)"};`, c);
    const s0 = tela ? Math.min(W * 0.94 / iw, H * 0.94 / ih) : W * (d.w ?? 0.34) / iw, dw = iw * s0, dh = ih * s0;
    const x0 = tela ? (W - dw) / 2 : W * (d.x ?? 0.6), y0 = tela ? (H - dh) / 2 : H * (d.y ?? 0.12);
    const caixa = el("div", `position:absolute;left:${x0}px;top:${y0}px;width:${dw}px;height:${dh}px;` +
      (tela ? "" : `border-radius:${dw * 0.025}px;overflow:hidden;box-shadow:0 ${dw * 0.03}px ${dw * 0.08}px color-mix(in srgb, var(--contorno) 45%, transparent);outline:${dw * 0.012}px solid var(--video-papel, #ffffff);`), c);
    const img = el("img", `position:absolute;inset:0;width:100%;height:100%;`, caixa); img.src = d.imagem || "";
    const des = d.destaques || [], gs = item.gatilhos.map((g) => g.t);
    let zoomPrint = 1;
    const t1 = tela ? Math.min(0.6, dur * 0.3) : F(10);  // fim do mergulho (ou da entrada do cartão)
    let t = item.ini + t1 + F(3);
    des.forEach((r, i) => {
      const pad = r.h * dh * 0.12;
      const m = el("div", `position:absolute;left:${r.x * dw - pad}px;top:${r.y * dh - pad * 0.5}px;width:${r.w * dw + 2 * pad}px;height:${r.h * dh + pad}px;` +
        `background:${d.cor || "var(--destaque)"};mix-blend-mode:multiply;opacity:.6;transform-origin:0 50%;border-radius:${pad}px;`, caixa);
      const ini = gs[i] != null ? gs[i] : t, len = Math.max(F(8), Math.min(1.2, 1.1 * r.w / 0.5));  // ~1 s para meia largura
      tl.set(m, { scaleX: 0 }, 0);
      tl.to(m, { scaleX: 1, duration: len, ease: "power1.inOut" }, ini);
      t = ini + len;
    });
    if (tela) {  // câmera: mergulho no foco (a caixa que une destaques e círculo, cabendo na tela), depois deriva + giro
      const caixas = d.foco ? [d.foco] : [...des, ...(d.circulo ? [d.circulo] : [])], giro = d.giro ?? -3;
      const ux0 = caixas.length ? Math.min(...caixas.map((q) => q.x)) : 0.5, uy0 = caixas.length ? Math.min(...caixas.map((q) => q.y)) : 0.5;
      const ux1 = caixas.length ? Math.max(...caixas.map((q) => q.x + (q.w || 0))) : 0.5, uy1 = caixas.length ? Math.max(...caixas.map((q) => q.y + (q.h || 0))) : 0.5;
      const fx = (ux0 + ux1) / 2 * dw, fy = (uy0 + uy1) / 2 * dh;
      const z = Math.max(1.05, Math.min(d.zoom ?? 2.6, (W * 0.84) / Math.max(1, (ux1 - ux0) * dw), (H * 0.8) / Math.max(1, (uy1 - uy0) * dh)));
      caixa.style.transformOrigin = `${fx}px ${fy}px`;
      zoomPrint = z;
      const p = { u: 0 }, io = gsap.parseEase("power3.inOut");
      const poe = (tt) => {
        const a = Math.min(1, Math.max(0, tt / t1)), k_ = io(a), resto = Math.max(0, (tt - t1) / Math.max(1e-3, dur - t1));
        const zz = 1 + (z - 1) * k_ + z * 0.05 * resto;
        gsap.set(caixa, { x: (W / 2 - (x0 + fx)) * k_, y: (H / 2 - (y0 + fy)) * k_, scale: zz, rotation: giro * (0.35 * k_ + 0.65 * resto),
          filter: `blur(${(4 * Math.sin(Math.PI * a)).toFixed(2)}px)` });
      };
      poe(0);
      tl.to(p, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => poe(p.u * dur) }, item.ini);
    } else {
      tl.set(caixa, { rotation: d.giro ?? -3 }, 0);
      tl.fromTo(caixa, { scale: 0.6, opacity: 0 }, { scale: 1, opacity: 1, duration: F(10), ease: "back.out(1.6)", immediateRender: false }, item.ini);
      tl.set(caixa, { opacity: 0 }, 0);
    }
    if (d.circulo) {
      const r = d.circulo, ini = gs[des.length] != null ? gs[des.length] : t + F(2);
      const svg = Receitas.contorno(tl, caixa, ini, r.x * dw, r.y * dh, r.w * dw, r.h * dh, d.cor_circulo || "var(--video-perigo, #a3122a)", 5, zoomPrint);
      svg.setAttribute("width", dw); svg.setAttribute("height", dh);
    }
  }

  // EFEITO de cor/câmera no plano gravado, com significado fixo (medido): pb = deu errado/morte; alarme = flash vermelho que
  // apaga em ~0,6 s (notícia alarmante); lavada = branco leitoso com desfoque (transição suave); negativo = inverte (estrobo:
  // ~0,55 s invertido / ~0,7 s normal, piada "calculando", 1 vez por vídeo); frito = saturação e contraste estourados (piada
  // absurda, 0,5–1 s, 1 vez por vídeo); tremida = chacoalhão de ~2 s no grito; bordas = moldura branca desfocada do lance.
  // Um efeito forte por momento. dados: {tipo, forca}. Tudo função do tempo do quadro.
  function Efeito(tl, item) {
    const d = item.dados || {}, tipo = d.tipo || "pb", c = camada(item, 47); vida(tl, c, item);
    const dur = item.fim - item.ini, f = d.forca ?? 1;
    const r = Receitas.sorteio(7), saltos = Array.from({ length: Math.ceil(dur * 15) + 1 }, () => [r() * 2 - 1, r() * 2 - 1, r() * 2 - 1]);
    const camadaCor = (css) => el("div", `position:absolute;inset:0;${css}`, c);
    if (tipo === "bordas") camadaCor(`backdrop-filter:blur(${W * 0.008}px) brightness(1.3);-webkit-mask:radial-gradient(ellipse 72% 68% at 50% 50%, transparent 58%, #000 100%);` +
      `box-shadow:inset 0 0 ${W * 0.11}px ${W * 0.04}px color-mix(in srgb, var(--texto) 85%, transparent);`);
    const sobre = tipo === "alarme" ? camadaCor("background:var(--video-perigo, #e3342f);mix-blend-mode:screen;opacity:0;")
      : tipo === "lavada" ? camadaCor("background:var(--texto);opacity:0;") : null;
    if (sobre) {  // camada própria do item: opacidade em função do tempo (alarme apaga em ~0,6 s; lavada sobe e desce)
      const p = { u: 0 }, a0 = Math.min(0.6, dur);
      const op = (t) => (tipo === "alarme" ? 0.6 * Math.max(0, 1 - t / a0) : 0.7 * Math.sin(Math.PI * Math.min(1, t / dur)));
      tl.set(sobre, { opacity: op(0) }, item.ini);
      tl.to(p, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => { sobre.style.opacity = op(p.u * dur).toFixed(3); } }, item.ini);
    }
    FX.ef.push({ ini: item.ini, fim: item.fim, estado: (t) => {
      if (tipo === "pb") return { filtro: "grayscale(1) contrast(1.1)" };
      if (tipo === "negativo") return { filtro: d.estrobo === false || (t % 1.25) < 0.55 ? "invert(1)" : `brightness(${Math.max(0.4, 1 - 0.12 * Math.floor(t / 1.25))})` };
      if (tipo === "frito") return { filtro: "contrast(2.2) saturate(4) sepia(.6) hue-rotate(-25deg) brightness(1.1)" };
      if (tipo === "lavada") return { filtro: `blur(${(6 * Math.sin(Math.PI * Math.min(1, t / dur))).toFixed(2)}px)` };
      if (tipo === "tremida") {
        const [a, b, e] = saltos[Math.min(saltos.length - 1, Math.floor(t * 15))];
        return { filtro: "blur(1.5px)", mexe: true, x: a * W * 0.02 * f, y: b * H * 0.02 * f, scale: 1 + 0.06 * f + e * 0.02 * f };  // escala > 1: a borda nunca aparece
      }
      return {};
    } });
    compositor(tl);
  }

  Object.assign(window, { Contador, Capitulo, Conceito, Flash, Encolhe, Tensao, Tarjas, Comentario, Destaque, Print, Efeito });
})();
