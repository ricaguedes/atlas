// Legenda única do projeto (estilo redes): páginas curtas, palavra falada em destaque. Cores, fonte, tamanho e zona segura vêm de tema.ts.
import React, {useMemo} from 'react';
import {AbsoluteFill, Easing, Internals, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {createTikTokStyleCaptions, type Caption} from '@remotion/captions';
import {TEMA} from '../tema';
import {useZona} from './graficos';

/** Formato de audio/palavras.json (contrato). Tempos em ms relativos à `fonte`. */
export type PalavrasJson = {
  fonte?: string;
  fps?: number;
  falas: {id: string; inicio_ms: number; fim_ms: number; palavras: {texto: string; inicio_ms: number; fim_ms: number}[]}[];
};

/** palavras.json → Caption[]: achata as falas, põe o espaço antes de cada palavra (padrão do @remotion/captions), `confidence` 1. */
export const captionsDePalavras = (p: PalavrasJson): Caption[] =>
  p.falas
    .flatMap((f) => f.palavras.map((w) => ({text: ` ${w.texto}`, startMs: w.inicio_ms, endMs: w.fim_ms, timestampMs: (w.inicio_ms + w.fim_ms) / 2, confidence: 1})))
    .sort((a, b) => a.startMs - b.startMs);

type Props = {
  captions: Caption[];
  /** `composicao` (padrão): tempos na linha do tempo do vídeo, vale em qualquer ponto da árvore. `fonte`: tempos da fonte, dentro de <Sequence trimBefore> (o frame local já é o da fonte). */
  origem?: 'fonte' | 'composicao';
  paginaMs?: number;
  silencioQuebraMs?: number;
  /** y da base do texto (padrão: `zona.yTexto`, 1400 em 9:16). */
  baseline?: number;
};

export const Legenda: React.FC<Props> = ({captions, origem = 'composicao', paginaMs = 450, silencioQuebraMs = 350, baseline}) => {
  const local = useCurrentFrame();
  const absoluto = Internals.useAbsoluteTimelinePosition();
  const {fps, width, height} = useVideoConfig();
  const zona = useZona();
  const {pages} = useMemo(
    () => createTikTokStyleCaptions({captions, combineTokensWithinMilliseconds: paginaMs, breakOnSilenceAfterMilliseconds: silencioQuebraMs}),
    [captions, paginaMs, silencioQuebraMs],
  );
  const agoraMs = ((origem === 'composicao' ? absoluto : local) / fps) * 1000;
  // a página some 150 ms depois da última palavra (nunca fica pendurada no silêncio) e cede lugar à seguinte
  const i = pages.findIndex((p, k) => {
    const fim = Math.max(p.tokens[p.tokens.length - 1].toMs + 150, p.startMs + 200);
    return agoraMs >= p.startMs && agoraMs < (pages[k + 1] ? Math.min(fim, pages[k + 1].startMs) : fim);
  });
  if (i < 0) return null;
  const escala = width / 1080;
  const tamanho = TEMA.tipo.legenda * escala;
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: height - (baseline ?? zona.yTexto)}}>
      <div
        style={{
          fontFamily: TEMA.fontes.titulo,
          fontWeight: TEMA.legenda.peso,
          fontSize: tamanho,
          lineHeight: 1.15,
          textAlign: 'center',
          textTransform: TEMA.legenda.maiusculas ? 'uppercase' : 'none',
          maxWidth: zona.largura,
          whiteSpace: 'pre-wrap',
          WebkitTextStroke: `${TEMA.legenda.contornoPx * escala}px ${TEMA.cores.contorno}`,
          paintOrder: 'stroke',
          color: TEMA.cores.texto,
        }}
      >
        {pages[i].tokens.map((t, k) => {
          const ativa = agoraMs >= t.fromMs && agoraMs < t.toMs;
          const pop = interpolate(agoraMs - t.fromMs, [0, 140], [0.88, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
          // inline-block engole o espaço: ele vira margem
          return (
            <span key={t.fromMs} style={{display: 'inline-block', marginLeft: k > 0 && t.text.startsWith(' ') ? '0.28em' : 0, color: ativa ? TEMA.cores.destaque : TEMA.cores.texto, scale: ativa ? pop * 1.06 : 1}}>
              {t.text.trim()}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
