// rolagem.js: motor mínimo de site imersivo (sem dependência, não gera DOM).
// Uso: import { iniciarRolagem } from './rolagem.js'; const r = iniciarRolagem();  (r.destruir() no unmount)
// Marcação (detalhes em references/imersivo-construir.md):
//   <section data-ato="fixo|trilho|fluxo" data-vh="2.4">   altura em telas (fixo e trilho)
//     <div data-palco> ... </div>                           palco grudado (fixo e trilho)
//   data-deixa="de [ate [rampaEntra [rampaSai]]]"           opacidade pelo progresso do ato (0..1)
//   <img data-poster> + <video data-scrub data-src data-src-celular data-pausa="0.35" [data-mapa="chega"] muted playsinline>
//     mapa padrão "vida": o clipe anda da entrada à saída do palco; "chega": termina quando o palco solta
//   data-vh-reduzido: altura do ato com menos movimento (sem deslocamento, pin longo vira rolagem morta)
//   [data-trilho] dentro de ato trilho: anda na horizontal exatamente o que sobra da largura
//   [data-entra]: filhos entram uma vez ao aparecer (CSS faz a transição)
// Publica --p (progresso fixo) e --pv (vida visível) em cada ato; o CSS da página usa calc(var(--p)).
// Estado para a verificação: window.__rolagem; evento 'rolagem' a cada leitura.

const limita = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

function opacidadeDeixa(p, d) {
  const [de, ate, ri, rs] = d;
  if (ate === undefined) return ri === 0 ? (p >= de ? 1 : 0) : limita((p - de) / (ri ?? 0.12));
  const w = Math.max(ate - de, 0.001);
  const sobe = (ri ?? w * 0.3) <= 0 ? (p >= de ? 1 : 0) : limita((p - de) / (ri ?? w * 0.3));
  const desce = (rs ?? w * 0.3) <= 0 ? (p <= ate ? 1 : 0) : limita((ate - p) / (rs ?? w * 0.3));
  return Math.min(sobe, desce);
}

// pausa (0..0.6): rápido nas bordas, assenta no meio; monotônica para pausa < 1
const assenta = (t, pausa) => (pausa ? limita(t + (pausa * Math.sin(2 * Math.PI * t)) / (2 * Math.PI)) : t);

export function iniciarRolagem(opcoes = {}) {
  const doc = document.documentElement;
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const celular = matchMedia(opcoes.celular || '(max-width: 760px)').matches;
  const LERP = opcoes.lerp || (celular ? 0.25 : 0.18);
  const ZONA = celular ? 0.02 : 0.008; // s: seek menor que isso custa e não aparece
  doc.classList.add('rolagem');
  if (reduz) doc.classList.add('rolagem-reduzida');

  const atos = [...document.querySelectorAll('[data-ato]')].map((el) => ({
    el, tipo: el.dataset.ato, palco: el.querySelector('[data-palco]'), trilho: el.querySelector('[data-trilho]'),
    deixas: [...el.querySelectorAll('[data-deixa]')].map((e) => ({ el: e, d: e.dataset.deixa.trim().split(/\s+/).map(Number) })),
    topo: 0, altura: 0, p: 0, pv: 0, pc: 0, sobra: 0,
  }));
  const clipes = [...document.querySelectorAll('video[data-scrub]')].map((el) => ({
    el, ato: atos.find((a) => a.el.contains(el)), pausa: Number(el.dataset.pausa || 0), chega: el.dataset.mapa === 'chega',
    alvo: 0, atual: 0, pronto: false, pintado: false, carregando: false, primado: false, primando: false, presoDesde: 0,
  }));
  let vh = innerHeight, maxY = 1, pedido = 0, quadro = 0, morto = false;
  const tiras = [];
  const ouvir = (alvo, ev, fn, o) => { alvo.addEventListener(ev, fn, o); tiras.push(() => alvo.removeEventListener(ev, fn, o)); };

  function medir() {
    vh = innerHeight;
    for (const a of atos) {
      const v = (reduz && a.el.dataset.vhReduzido) || a.el.dataset.vh;
      if (v) a.el.style.setProperty('--vh-ato', v);
      const r = a.el.getBoundingClientRect();
      a.topo = r.top + scrollY; a.altura = r.height;
      if (a.trilho) a.sobra = Math.max(0, a.trilho.scrollWidth - (a.palco || a.el).clientWidth);
      if (a.trilho && a.sobra < vh * 0.25 && !reduz) console.warn('[rolagem] trilho com pouca sobra (' + a.sobra + 'px): anda quase nada', a.el);
    }
    maxY = Math.max(1, doc.scrollHeight - vh);
    ler();
  }

  function ler() {
    pedido = 0;
    const y = scrollY;
    for (const a of atos) {
      const fixo = a.tipo !== 'fluxo';
      a.p = fixo ? limita((y - a.topo) / Math.max(a.altura - vh, 1)) : limita((y + vh - a.topo) / (a.altura + vh));
      const ini = Math.max(0, a.topo - vh), fim = Math.min(maxY, a.topo + a.altura);
      a.pv = limita((y - ini) / Math.max(fim - ini, 1));
      a.pc = limita((y - ini) / Math.max(Math.min(fim, a.topo + a.altura - vh) - ini, 1)); // até o palco soltar
      a.el.style.setProperty('--p', a.p.toFixed(4));
      a.el.style.setProperty('--pv', a.pv.toFixed(4));
      if (a.trilho && !reduz) a.trilho.style.transform = `translate3d(${(-a.p * a.sobra).toFixed(1)}px,0,0)`;
      for (const c of a.deixas) {
        const o = opacidadeDeixa(a.p, c.d);
        c.el.style.opacity = o.toFixed(3);
        if (!reduz && c.el.dataset.sobe !== '0') c.el.style.transform = `translate3d(0,${((1 - o) * 14).toFixed(1)}px,0)`;
        c.el.style.pointerEvents = o < 0.5 ? 'none' : '';
      }
    }
    for (const c of clipes) if (c.ato) c.alvo = assenta(c.chega ? c.ato.pc : c.ato.pv, c.pausa);
    dispatchEvent(new CustomEvent('rolagem', { detail: { atos, y } }));
  }
  const pedir = () => { if (!pedido) pedido = requestAnimationFrame(ler); };

  // ---- vídeo de scrub: Blob (busca sem precisar de range), lerp, zona morta, um seek por vez ----
  function carregar(c) {
    if (reduz || c.carregando) return; // sem movimento: o pôster segura o quadro e o vídeo nem baixa
    const src = (celular && c.el.dataset.srcCelular) || c.el.dataset.src;
    if (!src) return;
    c.carregando = true;
    fetch(src).then((r) => { if (!r.ok) throw new Error(r.status); return r.blob(); }).then((blob) => {
      if (morto) return;
      const pinta = () => { if (c.pintado) return; c.pintado = true; c.el.parentElement.setAttribute('data-pintado', ''); };
      c.el.addEventListener('loadedmetadata', () => {
        c.pronto = true;
        try { c.el.currentTime = Math.max(c.alvo * (c.el.duration || 1), 0.001); } catch { /* ainda sem duração */ }
        primar(c);
      });
      c.el.addEventListener('seeked', pinta, { once: true });
      setTimeout(pinta, 2500); // iOS pode nunca disparar 'seeked' num vídeo que não tocou
      c.el.muted = true; c.el.playsInline = true; c.el.preload = 'auto';
      c.url = URL.createObjectURL(blob);
      c.el.src = c.url;
    }).catch(() => { c.carregando = false; });
  }
  // iOS só pinta vídeo mudo depois de um play(); tenta ao carregar e em todo gesto até conseguir
  function primar(c) {
    if (c.primado || c.primando || !c.el.src) return;
    c.primando = true;
    const ok = () => { c.primando = false; c.primado = true; try { c.el.pause(); c.el.currentTime = limita(c.atual + 0.002) * (c.el.duration || 1); } catch { /* ok */ } };
    setTimeout(() => { c.primando = false; }, 2000); // promessa que nunca resolve não pode travar a próxima tentativa
    try { const pr = c.el.play(); if (pr && pr.then) pr.then(ok, () => { c.primando = false; }); else ok(); } catch { c.primando = false; }
  }
  const primarTodos = () => clipes.forEach(primar);
  function girar() {
    if (morto) return;
    for (const c of clipes) {
      if (!c.pronto) continue;
      if (c.el.seeking) {
        const agora = performance.now();
        if (!c.presoDesde) c.presoDesde = agora;
        else if (agora - c.presoDesde > 700) { c.presoDesde = agora; try { c.el.currentTime += 0.001; } catch { /* ok */ } }
        continue;
      }
      c.presoDesde = 0;
      if (Math.abs(c.alvo - c.atual) < 0.0005) continue;
      c.atual += (c.alvo - c.atual) * LERP;
      const t = limita(c.atual, 0, 0.999) * (c.el.duration || 1);
      if (Math.abs(c.el.currentTime - t) > ZONA) { try { c.el.currentTime = t; } catch { /* ok */ } }
    }
    quadro = requestAnimationFrame(girar);
  }

  // ---- entradas únicas e foco ----
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    if (e.target.matches('[data-entra]')) { e.target.setAttribute('data-visto', ''); io.unobserve(e.target); }
    else { const c = clipes.find((k) => k.ato && k.ato.el === e.target); if (c) carregar(c); }
  }), { rootMargin: '0px 0px -12% 0px', threshold: 0.12 });
  const ioPerto = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) clipes.filter((k) => k.ato && k.ato.el === e.target).forEach(carregar);
  }), { rootMargin: '150% 0px 150% 0px' });
  document.querySelectorAll('[data-entra]').forEach((el) => { [...el.children].forEach((f, i) => f.style.setProperty('--i', i)); io.observe(el); });
  new Set(clipes.map((c) => c.ato && c.ato.el).filter(Boolean)).forEach((el) => ioPerto.observe(el));
  // foco do teclado num controle apagado: leva a rolagem até onde a deixa dele está acesa
  ouvir(document, 'focusin', (ev) => {
    const a = atos.find((k) => k.el.contains(ev.target));
    const d = ev.target.closest('[data-deixa]');
    if (!a || !d || Number(d.style.opacity) >= 0.85) return;
    const [de, ate] = d.dataset.deixa.split(/\s+/).map(Number);
    const p = ate === undefined ? Math.min(1, de + 0.15) : (de + ate) / 2;
    const y = a.tipo === 'fluxo' ? a.topo - vh + p * (a.altura + vh) : a.topo + p * Math.max(a.altura - vh, 1);
    scrollTo({ top: y, behavior: 'instant' });
  });

  ouvir(window, 'scroll', pedir, { passive: true });
  ouvir(window, 'resize', medir);
  for (const ev of ['touchstart', 'touchend', 'pointerdown', 'click', 'scroll']) ouvir(window, ev, primarTodos, { passive: true });
  const ro = new ResizeObserver(() => medir());
  ro.observe(document.body);
  if (document.fonts) document.fonts.ready.then(() => !morto && medir());
  medir();
  quadro = requestAnimationFrame(girar);

  const api = {
    atos, clipes, reduz, celular,
    ler: medir,
    destruir() {
      morto = true; cancelAnimationFrame(quadro); cancelAnimationFrame(pedido);
      tiras.forEach((f) => f()); io.disconnect(); ioPerto.disconnect(); ro.disconnect();
      clipes.forEach((c) => c.url && URL.revokeObjectURL(c.url));
      doc.classList.remove('rolagem', 'rolagem-reduzida');
    },
  };
  window.__rolagem = api;
  return api;
}
