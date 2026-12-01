// plano/mapa.json (contratos.md) na tela: a `Video` desenha cada item por cima dos planos, no tempo dele, pelo `componente` registrado em MAPA.
// Item sem `componente` usa o genérico do formato (PADRAO): ponto de partida, não o fim. Conceito próprio = componente novo AQUI (ex.: Mo03),
// montado com os blocos exportados (CameraVirtual, grupoCentrado, chegada, saidaEstilo, Faltando) e registrado em MAPA.
// Som (a video-audio lê do mapa.json): o item CHEGA em inicio_ms, cada gatilho BATE (chega um elemento) e ele SAI em fim_ms na direção
// `saida`; batidas a mais vão em storyboard.batidas. Movimento forte fora desses tempos fica sem som: não faça.
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Easing, Sequence, continueRender, delayRender, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, DUR, EASE} from './motion';
import {useZona} from './graficos';
import {measureText} from '@remotion/layout-utils';
import type {PalavrasJson} from './legenda';
import {TEMA, g} from '../tema';

export type Saida = 'corte' | 'cima' | 'baixo' | 'esq' | 'dir';
export type Formato = 'tela-cheia' | 'sobreposicao' | 'lateral-esq' | 'lateral-dir' | 'enfase';
export type ItemMapa = {
  id: string; inicio_ms: number; fim_ms: number; formato: Formato; conceito: string; componente?: string | null;
  gatilhos: {palavra: string; ms: number}[]; saida: Saida; camera?: string; status: string;
};
export type Mapa = {versao: number; gancho_fim_ms: number; fechamento_ms: number; itens: ItemMapa[]};
/** Props de todo componente do mapa, em frames LOCAIS (0 = inicio_ms). `palavras`: a fala dentro do item, com os gatilhos marcados. */
export type PropsItem = {item: ItemMapa; dur: number; gatilhos: {palavra: string; f: number}[]; palavras: {texto: string; f: number; gatilho: boolean}[]};

const P3OUT = Easing.bezier(0.25, 1, 0.5, 1); // power3.out: palavras se reorganizando (15 f)
const P2OUT = EASE.outCubic; // power2.out: cards se reorganizando (21 f), aproximação de câmera
const P4IN = Easing.bezier(0.5, 0, 0.75, 0); // power4.in: cena saindo em speed ramp
const SOBE = Easing.inOut(Easing.sin); // power1.inOut: escurecer o fundo

/** Espera as fontes antes de medir (a 1ª medida sairia na fonte reserva e o texto ficaria fora do centro): sem elas, não desenhe. */
const useFontes = () => {
  const [pronto, setPronto] = useState(false);
  const [h] = useState(() => delayRender('fontes do mapa'));
  useEffect(() => {
    // `ready` sozinho pode resolver antes do peso 800 entrar: carregue o peso que vai ser medido
    Promise.all([document.fonts.load(`800 64px "${TEMA.fontes.titulo}"`), document.fonts.ready]).then(() => {
      setPronto(true);
      continueRender(h);
    });
  }, [h]);
  return pronto;
};
/** Largura do texto em px, medida no DOM (mesmo motor do desenho). Só depois de `useFontes()`: o cache guardaria a fonte reserva. */
export const largura = (texto: string, px: number, peso = 800, familia: string = TEMA.fontes.titulo) =>
  measureText({text: texto, fontFamily: familia, fontSize: px, fontWeight: peso}).width;

/** Grupo que chega em sequência e fica centrado como UM só: o 1º nasce no centro; cada chegada desliza o grupo inteiro até recentrar
 * (as curvas se somam: o movimento nunca para e recomeça). `inicio[k]`: posição do membro k em relação ao centro; `total`: tamanho visível. */
export const grupoCentrado = (frame: number, chegadas: number[], tamanhos: number[], folga: number, dur = 15, ease = P3OUT) => {
  const pos: number[] = [];
  let acc = 0;
  for (const t of tamanhos) {
    pos.push(acc);
    acc += t + folga;
  }
  const fim = (k: number) => (k < 0 ? 0 : pos[k] + tamanhos[k]);
  let total = 0;
  chegadas.forEach((f, k) => {
    if (frame < f) return;
    total += (fim(k) - fim(k - 1)) * (k === 0 ? 1 : interpolate(frame, [f, f + dur], [0, 1], {...CLAMP, easing: ease}));
  });
  return {inicio: pos.map((p) => p - total / 2), total};
};

/** Entrada de elemento em `f0`: posição e escala em DUR.entrada com expo.out; opacidade e foco antes (8 f). */
export const chegada = (frame: number, f0: number, desloc: number = g(4), escalaDe = 0.6): React.CSSProperties => {
  const p = interpolate(frame, [f0, f0 + DUR.entrada], [0, 1], {...CLAMP, easing: EASE.outExpo});
  const o = interpolate(frame, [f0, f0 + 8], [0, 1], {...CLAMP, easing: EASE.outExpo});
  return {opacity: o, translate: `0px ${(1 - p) * desloc}px`, scale: String(escalaDe + (1 - escalaDe) * p), filter: o < 1 ? `blur(${(1 - o) * 12}px)` : undefined};
};

/** Saída num movimento só (≈ 70% da entrada) terminando em `dur`, na direção do item; `corte` = sem saída (o corte leva). Use num invólucro. */
export const saidaEstilo = (frame: number, dur: number, saida: Saida, dist: number, f: number = DUR.saida, ease = EASE.inExpo): React.CSSProperties => {
  if (saida === 'corte') return {};
  const p = interpolate(frame, [dur - f, dur], [0, 1], {...CLAMP, easing: ease});
  const [x, y] = {cima: [0, -1], baixo: [0, 1], esq: [-1, 0], dir: [1, 0]}[saida];
  return {translate: `${x * p * dist}px ${y * p * dist}px`, opacity: 1 - p * p, filter: p > 0 ? `blur(${p * 10}px)` : undefined};
};

/** Câmera virtual em 2 camadas que correm JUNTAS: fora, a aproximação (de > 1 recua revelando; de < 1 avança) em `aprox` f, power2.out;
 * dentro, a deriva linear no mesmo sentido até o fim. Numa camada só, ease-out + linear em sequência zera a velocidade e o zoom engasga. */
export const CameraVirtual: React.FC<{dur: number; de?: number; aprox?: number; deriva?: number; children: React.ReactNode}> = ({dur, de = 1.18, aprox = 75, deriva = 0.05, children}) => {
  const frame = useCurrentFrame();
  const fora = interpolate(frame, [0, aprox], [de, 1], {...CLAMP, easing: P2OUT});
  const dentro = interpolate(frame, [0, Math.max(1, dur)], [1, 1 + (de >= 1 ? -deriva : deriva)], CLAMP);
  return (
    <AbsoluteFill style={{scale: String(fora)}}>
      <AbsoluteFill style={{scale: String(dentro)}}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Asset que ainda não chegou: marcador visível no tamanho e no tempo dele. Chegou o arquivo: troque e renderize só este item. */
export const Faltando: React.FC<{o: string; w: number; h: number}> = ({o, w, h}) => (
  <div style={{width: w, height: h, boxSizing: 'border-box', border: `${g(1)}px dashed ${TEMA.cores.destaque}`, borderRadius: g(2), display: 'flex', alignItems: 'center', justifyContent: 'center', padding: g(2), color: TEMA.cores.destaque, fontFamily: TEMA.fontes.corpo, fontWeight: 700, fontSize: TEMA.tipo.rotulo, textAlign: 'center', backgroundColor: TEMA.cores.fundo}}>
    ASSET FALTANDO: {o}
  </div>
);

const caixa = (t: string) => (TEMA.legenda.maiusculas ? t.toUpperCase() : t);

/** enfase: a frase falada, palavra a palavra NA HORA em que é dita, cada linha recentrando a cada palavra e o bloco recentrando a cada
 * linha. Vai do início do item até o último gatilho (gatilho = destaque com punch). Degradê embaixo; a legenda some enquanto ele está na tela. */
export const Enfase: React.FC<PropsItem> = ({item, dur, palavras}) => {
  const frame = useCurrentFrame();
  const z = useZona();
  if (!useFontes()) return null;
  const ult = palavras.map((p) => p.gatilho).lastIndexOf(true);
  const ws = ult >= 0 ? palavras.slice(0, ult + 1) : palavras;
  const k = z.width / 1080;
  const px = (ws.map((w) => w.texto).join(' ').length > 28 ? TEMA.tipo.subtitulo : TEMA.tipo.titulo) * k;
  const ext = TEMA.legenda.contornoPx * k; // o contorno come metade do espaço de cada lado: devolva no espaçamento
  const med = (t: string) => measureText({text: t, fontFamily: TEMA.fontes.titulo, fontSize: px, fontWeight: 800, additionalStyles: {wordSpacing: `${ext}px`}}).width;
  const linhas: number[][] = [[]];
  ws.forEach((w, i) => {
    const l = linhas[linhas.length - 1];
    if (l.length && med([...l, i].map((j) => caixa(ws[j].texto)).join(' ')) > z.largura) linhas.push([i]);
    else l.push(i);
  });
  const alt = px * 1.12;
  const bloco = grupoCentrado(frame, linhas.map((l) => ws[l[0]]?.f ?? 0), linhas.map(() => alt), 0);
  const cy = z.yTexto - g(30);
  const escuro = interpolate(frame, [0, 14, dur - DUR.saida, dur], [0, 1, 1, item.saida === 'corte' ? 1 : 0], {...CLAMP, easing: SOBE});
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: escuro, background: `linear-gradient(to top, color-mix(in srgb, ${TEMA.cores.contorno} 70%, transparent) 0%, transparent 60%)`}} />
      <AbsoluteFill style={saidaEstilo(frame, dur, item.saida, g(20))}>
        {linhas.map((l, li) => {
          // larguras pelo prefixo da linha (o navegador põe espaço e kerning; nada de somar palavras soltas)
          const pre = l.map((_, j) => med(l.slice(0, j + 1).map((i) => caixa(ws[i].texto)).join(' ')));
          const x = grupoCentrado(frame, l.map((i) => ws[i].f), pre.map((v, j) => v - (j ? pre[j - 1] : 0)), 0);
          if (frame < ws[l[0]].f) return null;
          return (
            <div key={li} style={{position: 'absolute', left: z.width / 2 + x.inicio[0], top: cy + bloco.inicio[li], height: alt, lineHeight: `${alt}px`, whiteSpace: 'pre', wordSpacing: `${ext}px`, fontFamily: TEMA.fontes.titulo, fontWeight: 800, fontSize: px, WebkitTextStroke: `${ext}px ${TEMA.cores.contorno}`, paintOrder: 'stroke'}}>
              {l.map((i, j) => {
                const w = ws[i];
                const punch = w.gatilho ? interpolate(frame, [w.f, w.f + 5, w.f + 12], [0.6, 1.12, 1], {...CLAMP, easing: EASE.outCubic}) : null;
                const st = chegada(frame, w.f, g(3), 0.7);
                return (
                  <React.Fragment key={i}>
                    {j ? ' ' : ''}
                    <span style={{...st, scale: punch === null ? st.scale : String(punch), display: 'inline-block', visibility: frame < w.f ? 'hidden' : 'visible', color: w.gatilho ? TEMA.cores.destaque : TEMA.cores.texto}}>{caixa(w.texto)}</span>
                  </React.Fragment>
                );
              })}
            </div>
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** sobreposicao / lateral-esq / lateral-dir: card sólido (sem backdrop-filter) que chega no 1º gatilho e cresce com a lista; cada gatilho entra na palavra e o
 * grupo recentra como um só. Flash só no card (nunca no quadro todo, sobre o apresentador). Lateral: lado do formato; rosto no terço oposto. */
export const Card: React.FC<PropsItem> = ({item, dur, gatilhos}) => {
  const frame = useCurrentFrame();
  const z = useZona();
  if (!useFontes()) return null;
  const k = z.width / 1080;
  const lado = item.formato === 'lateral-esq' ? -1 : item.formato === 'lateral-dir' ? 1 : 0;
  const w = lado ? Math.round(z.largura * 0.56) : Math.round(z.largura * 0.84);
  const pad = g(5) * k;
  const interno = w - pad * 2 - g(3) * k;
  const base = TEMA.tipo.subtitulo * k; // um tamanho só para a lista (o maior que cabe em todas as linhas): linhas de tamanhos diferentes parecem erro
  const t1 = Math.min(base, ...gatilhos.map((x) => (base * interno) / Math.max(1, largura(caixa(x.palavra), base))));
  const tam = gatilhos.map(() => t1);
  const alt = tam.map((t) => t * 1.2);
  const grupo = grupoCentrado(frame, gatilhos.map((x) => x.f), alt, g(2) * k, 21, P2OUT);
  const h = pad * 2 + Math.max(grupo.total, g(6) * k);
  const x0 = lado < 0 ? z.x0 : lado > 0 ? z.x1 - w : (z.width - w) / 2;
  const cy = lado ? z.height * 0.45 : z.y0 + z.altura * 0.3;
  const f0 = Math.max(0, gatilhos[0]?.f ?? 0); // o card chega com o 1º gatilho: card vazio esperando a fala parece erro
  const entra = interpolate(frame, [f0, f0 + DUR.entrada], [0, 1], {...CLAMP, easing: EASE.outExpo});
  const flash = Math.max(0, ...gatilhos.map((x) => interpolate(frame, [x.f, x.f + 2, x.f + 8], [0, 0.35, 0], CLAMP)));
  const vem = lado ? `${(1 - entra) * lado * -g(16) * k}px 0px` : `0px ${(1 - entra) * g(6) * k}px`;
  return (
    <AbsoluteFill style={saidaEstilo(frame, dur, item.saida, g(24) * k)}>
      <div style={{position: 'absolute', left: x0, top: cy - h / 2, width: w, height: h, translate: vem, opacity: Math.min(1, entra * 3), borderRadius: g(3) * k, backgroundColor: TEMA.cores.fundo, border: `${g(0.5) * k}px solid ${TEMA.cores.marca}`, overflow: 'hidden'}}>
        <AbsoluteFill style={{backgroundColor: TEMA.cores.texto, opacity: flash}} />
        {gatilhos.length === 0 ? <Faltando o={`conteúdo de ${item.id}`} w={w} h={h} /> : null}
        {gatilhos.map((x, i) =>
          frame < x.f ? null : (
            <div key={i} style={{...chegada(frame, x.f, g(3) * k, 0.85), position: 'absolute', left: pad, top: h / 2 + grupo.inicio[i], height: alt[i], display: 'flex', alignItems: 'center', gap: g(2) * k, whiteSpace: 'pre', fontFamily: TEMA.fontes.titulo, fontWeight: 800, fontSize: tam[i], color: TEMA.cores.texto}}>
              <div style={{width: g(1) * k, height: tam[i] * 0.72, borderRadius: g(0.5) * k, backgroundColor: TEMA.cores.marca}} />
              {caixa(x.palavra)}
            </div>
          ),
        )}
      </div>
    </AbsoluteFill>
  );
};

/** tela-cheia: cena própria (esconde a câmera). Câmera virtual em 2 camadas; fundo vivo só na periferia; cada gatilho chega na palavra e o
 * grupo recentra; o último é o herói (destaque). Sai em speed ramp (power4.in) na direção do item, para a câmera chegar na mesma direção. */
export const TelaCheia: React.FC<PropsItem> = ({item, dur, gatilhos}) => {
  const frame = useCurrentFrame();
  const z = useZona();
  if (!useFontes()) return null;
  const k = z.width / 1080;
  const tam = gatilhos.map((x) => Math.min(TEMA.tipo.display * k, (TEMA.tipo.display * k * z.largura) / Math.max(1, largura(caixa(x.palavra), TEMA.tipo.display * k))));
  const alt = tam.map((t) => t * 1.1);
  const grupo = grupoCentrado(frame, gatilhos.map((x) => x.f), alt, g(3) * k);
  const deriva = interpolate(frame, [0, dur], [0, 1], CLAMP);
  const mancha = (x: number, y: number, r: number) => (
    <div style={{position: 'absolute', left: x - r, top: y - r, width: r * 2, height: r * 2, borderRadius: r, background: `radial-gradient(circle, color-mix(in srgb, ${TEMA.cores.marca} 22%, transparent) 0%, transparent 70%)`}} />
  );
  return (
    <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo, ...saidaEstilo(frame, dur, item.saida, g(88) * k, DUR.saida + 4, P4IN)}}>
      <CameraVirtual dur={dur}>
        {mancha(z.width * (0.05 + 0.04 * deriva), z.height * 0.12, z.width * 0.5)}
        {mancha(z.width * (0.95 - 0.04 * deriva), z.height * (0.9 - 0.03 * deriva), z.width * 0.55)}
        {gatilhos.length === 0 ? (
          <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
            <Faltando o={`conteúdo de ${item.id}`} w={z.largura} h={z.altura * 0.3} />
          </AbsoluteFill>
        ) : null}
        {gatilhos.map((x, i) =>
          frame < x.f ? null : (
            <div key={i} style={{...chegada(frame, x.f, g(6) * k, 0.6), position: 'absolute', left: z.x0, width: z.largura, top: z.height / 2 + grupo.inicio[i], height: alt[i], lineHeight: `${alt[i]}px`, textAlign: 'center', whiteSpace: 'pre', fontFamily: TEMA.fontes.titulo, fontWeight: 800, fontSize: tam[i], color: i === gatilhos.length - 1 ? TEMA.cores.destaque : TEMA.cores.texto}}>
              {caixa(x.palavra)}
            </div>
          ),
        )}
      </CameraVirtual>
    </AbsoluteFill>
  );
};

/** Registro: nome do `componente` no mapa.json → componente. Registre aqui cada componente próprio (Mo01, Mo02…). */
export const MAPA: Record<string, React.FC<PropsItem>> = {Enfase, Card, TelaCheia};
/** Genérico de cada formato, para item sem `componente`. */
export const PADRAO: Record<Formato, string> = {enfase: 'Enfase', sobreposicao: 'Card', 'lateral-esq': 'Card', 'lateral-dir': 'Card', 'tela-cheia': 'TelaCheia'};

const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g, '').trim();

/** Faixas (ms) em que a legenda some: a ênfase já mostra a fala. */
export const semLegenda = (mapa: Mapa | null) => (mapa?.itens ?? []).filter((i) => i.formato === 'enfase').map((i) => [i.inicio_ms, i.fim_ms] as const);

/** Todos os itens do mapa, cada um numa Sequence no seu tempo; tela-cheia por baixo das sobreposições. Componente ausente = erro, nunca vídeo sem o item. */
export const ItensMapa: React.FC<{mapa: Mapa; palavras: PalavrasJson | null}> = ({mapa, palavras}) => {
  const {fps} = useVideoConfig();
  const fala = useMemo(() => (palavras?.falas ?? []).flatMap((f) => f.palavras).sort((a, b) => a.inicio_ms - b.inicio_ms), [palavras]);
  const itens = [...mapa.itens].sort((a, b) => Number(b.formato === 'tela-cheia') - Number(a.formato === 'tela-cheia'));
  return (
    <>
      {itens.map((it) => {
        const nome = it.componente || PADRAO[it.formato];
        const C = MAPA[nome];
        if (!C) throw new Error(`Video: ${it.id} do mapa.json pede o componente "${nome}", que não está em MAPA (src/motion/mapa.tsx). Registrados: ${Object.keys(MAPA).join(', ')}`);
        const de = Math.round((it.inicio_ms / 1000) * fps);
        const dur = Math.max(1, Math.round((it.fim_ms / 1000) * fps) - de);
        const f = (ms: number) => Math.round((ms / 1000) * fps) - de;
        const ehGatilho = (w: {texto: string; inicio_ms: number}) => it.gatilhos.some((x) => Math.abs(x.ms - w.inicio_ms) < 120 || (norm(x.palavra).split(' ')[0] === norm(w.texto) && Math.abs(x.ms - w.inicio_ms) < 400));
        const pal = fala.filter((w) => w.inicio_ms >= it.inicio_ms && w.inicio_ms < it.fim_ms).map((w) => ({texto: w.texto, f: f(w.inicio_ms), gatilho: ehGatilho(w)}));
        return (
          <Sequence key={it.id} name={`${it.id} ${nome}`} from={de} durationInFrames={dur}>
            <C item={it} dur={dur} gatilhos={it.gatilhos.map((x) => ({palavra: x.palavra, f: f(x.ms)}))} palavras={pal} />
          </Sequence>
        );
      })}
    </>
  );
};
