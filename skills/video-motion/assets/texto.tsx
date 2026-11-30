// Texto animado: StaggerText, MaskLine, Counter, Marker, Scramble, TextoTela. Cores/fontes vêm de tema.ts; personalidade vem de `perfil`.
import React from 'react';
import {interpolate, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {Box, Circle, Highlight, Underline} from '@remotion/rough-notation';
import {CLAMP, DUR, EASE, PERFIL, entrada, escala, ramp, type PerfilNome} from './motion';
import {TEMA, g} from '../tema';
import {Scrim, SafeArea, useZona} from './graficos';

const graphemes = (t: string) => Array.from(new Intl.Segmenter('pt-BR', {granularity: 'grapheme'}).segment(t), (s) => s.segment);

/** Texto entrando por palavra ou letra com stagger + blur-in (hook, título). `destaque`: palavras (índice) na cor de destaque. */
export const StaggerText: React.FC<{
  text: string;
  start?: number;
  by?: 'word' | 'char';
  perfil?: PerfilNome;
  size?: number;
  color?: string;
  destaque?: number[];
  destaqueColor?: string;
  align?: 'center' | 'left';
}> = ({text, start = 0, by = 'word', perfil = 'impacto', size = TEMA.tipo.titulo, color = TEMA.cores.texto, destaque = [], destaqueColor = TEMA.cores.destaque, align = 'center'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = PERFIL[perfil];
  const units = by === 'word' ? text.split(' ') : graphemes(text);
  return (
    <div style={{fontFamily: TEMA.fontes.titulo, fontSize: size, fontWeight: 800, textAlign: align, whiteSpace: 'pre-wrap', lineHeight: 1.08, letterSpacing: '-0.02em', textWrap: 'balance', color}}>
      {units.map((u, i) => {
        const s = entrada(frame, fps, p, start + i * p.stagger);
        return (
          <span
            key={i}
            style={{
              display: 'inline-block',
              whiteSpace: 'pre',
              opacity: Math.min(1, s * 1.6),
              translate: `0px ${(1 - s) * p.desloc}px`,
              filter: p.blur ? `blur(${Math.max(0, 1 - s) * p.blur}px)` : undefined,
              color: destaque.includes(i) ? destaqueColor : undefined,
            }}
          >
            {u}
            {by === 'word' && i < units.length - 1 ? ' ' : ''}
          </span>
        );
      })}
    </div>
  );
};

/** Linha que sobe de dentro de uma máscara (overflow) com tracking fechando. Título limpo, elegante. */
export const MaskLine: React.FC<{text: string; start?: number; size?: number; color?: string; weight?: number; dur?: number}> = ({
  text,
  start = 0,
  size = TEMA.tipo.display - g(1),
  color = TEMA.cores.texto,
  weight = 800,
  dur = 20,
}) => {
  const frame = useCurrentFrame();
  const p = ramp(frame, start, dur, EASE.outExpo);
  return (
    <div style={{overflow: 'hidden', paddingBottom: '0.14em'}}>
      <div
        style={{
          fontFamily: TEMA.fontes.titulo,
          fontSize: size,
          fontWeight: weight,
          color,
          lineHeight: 1.05,
          whiteSpace: 'pre',
          textAlign: 'center',
          translate: `0px ${(1 - p) * 110}%`,
          letterSpacing: `${interpolate(p, [0, 1], [0.22, -0.01])}em`,
          opacity: interpolate(p, [0, 0.25], [0, 1], CLAMP),
        }}
      >
        {text}
      </div>
    </div>
  );
};

/** Número que sobe até `to` (pt-BR; `prefix`/`suffix` ou moeda) e dá um tick de escala ao pousar. Encolhe sozinho para caber na safe zone. */
export const Counter: React.FC<{
  to: number;
  start?: number;
  dur?: number;
  currency?: boolean;
  prefix?: string;
  suffix?: string;
  size?: number;
  color?: string;
}> = ({to, start = 0, dur = 36, currency, prefix = '', suffix = '', size = 200, color = TEMA.cores.texto}) => {
  const frame = useCurrentFrame();
  const zona = useZona();
  const fmt = new Intl.NumberFormat('pt-BR', currency ? {style: 'currency', currency: 'BRL', maximumFractionDigits: 0} : {maximumFractionDigits: 0});
  const fit = Math.floor((zona.largura * 0.94) / (`${prefix}${fmt.format(to)}${suffix}`.length * 0.64)); // ~0,64 em por dígito tabular (peso 800)
  const v = interpolate(frame, [start, start + dur], [0, to], {...CLAMP, easing: EASE.outExpo});
  const tick = escala(frame, [start + dur - 2, start + dur + 3, start + dur + 12], [1, 1.07, 1], EASE.outCubic);
  return (
    <div style={{fontFamily: TEMA.fontes.titulo, fontSize: Math.min(size, fit), fontWeight: 800, fontVariantNumeric: 'tabular-nums', color, scale: tick, whiteSpace: 'pre'}}>
      {prefix}
      {fmt.format(Math.round(v))}
      {suffix}
    </div>
  );
};

/** Anotação desenhada à mão sobre o texto filho (rough-notation): sublinhado (padrão, serve em fundo escuro/claro), marca-texto, círculo, caixa. Só 1 por cena. */
export const Marker: React.FC<{children: string; tipo?: 'underline' | 'highlight' | 'circle' | 'box'; start?: number; dur?: number; color?: string}> = ({
  children,
  tipo = 'underline',
  start = 12,
  dur = 22,
  color = TEMA.cores.destaque,
}) => {
  const frame = useCurrentFrame();
  const progress = ramp(frame, start, dur, EASE.inOutCubic);
  const C = {underline: Underline, highlight: Highlight, circle: Circle, box: Box}[tipo];
  return <C color={tipo === 'highlight' ? `color-mix(in srgb, ${color} 45%, transparent)` : color} progress={progress}>{children}</C>;
};

const CHARSET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&@';
/** Texto "decodificando": letras aleatórias (seed fixa) que travam uma a uma. Tech/revelação. */
export const Scramble: React.FC<{text: string; start?: number; perLetter?: number; size?: number; color?: string}> = ({text, start = 0, perLetter = 2, size = TEMA.tipo.titulo - g(1), color = TEMA.cores.texto}) => {
  const frame = useCurrentFrame();
  const chars = graphemes(text);
  const out = chars.map((c, i) => {
    const lockAt = start + 6 + i * perLetter;
    if (c === ' ' || frame >= lockAt) return c;
    if (frame < start) return ' ';
    return CHARSET[Math.floor(random(`scr-${i}-${frame}`) * CHARSET.length)];
  });
  return <div style={{fontFamily: TEMA.fontes.titulo, fontSize: size, fontWeight: 800, color, whiteSpace: 'pre', fontVariantNumeric: 'tabular-nums'}}>{out.join('')}</div>;
};

/** `*palavra*` e `*várias palavras*` marcam destaque: devolve o texto limpo e o índice (por palavra) do que ficou em destaque. */
export const lerDestaques = (texto: string) => {
  let aberto = false;
  const destaque: number[] = [];
  const palavras = texto.split(/\s+/).filter(Boolean).map((w, i) => {
    if (w.startsWith('*')) aberto = true;
    if (aberto) destaque.push(i);
    if (w.endsWith('*') && w.length > 1) aberto = false;
    return w.replace(/\*/g, '');
  });
  return {texto: palavras.join(' '), destaque};
};

/** `texto_tela` do shotlist. Entrada pelo perfil da marca (`atraso` f: use o T da transição que traz o plano, para não mexer texto sobre cena em movimento),
 * saída (≈ 70% da entrada) terminando em `duracao` quando `saida` (plano que acaba em corte). `sobreMidia`: sobre vídeo/foto, no alto da zona segura com scrim. */
export const TextoTela: React.FC<{texto: string; duracao: number; atraso?: number; saida?: boolean; sobreMidia?: boolean; perfil?: PerfilNome}> = ({
  texto,
  duracao,
  atraso = 0,
  saida = false,
  sobreMidia = false,
  perfil = TEMA.perfil,
}) => {
  const frame = useCurrentFrame();
  const {width} = useVideoConfig();
  const p = PERFIL[perfil];
  const {texto: limpo, destaque} = lerDestaques(texto);
  const base = sobreMidia ? TEMA.tipo.subtitulo : limpo.length > 36 ? g(11) : TEMA.tipo.titulo;
  const sai = saida ? ramp(frame, duracao - DUR.saida, DUR.saida, EASE.inExpo) : 0;
  return (
    <>
      {sobreMidia ? <Scrim from="top" strength={0.55} /> : null}
      <SafeArea justify={sobreMidia ? 'flex-start' : 'center'}>
        <div style={{opacity: 1 - sai, translate: `0px ${-sai * p.desloc * 0.4}px`, filter: sai > 0 && p.blur ? `blur(${sai * p.blur * 0.6}px)` : undefined}}>
          <StaggerText text={limpo} start={atraso + 2} perfil={perfil} size={Math.round(base * (width / 1080))} destaque={destaque} />
        </div>
      </SafeArea>
    </>
  );
};
