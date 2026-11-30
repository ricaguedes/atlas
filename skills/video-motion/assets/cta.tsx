// Cartela final: marca (logo ou nome em texto) + CTA pelo perfil. Empurra devagar para dentro (sem parar no quadro, nada de "respirar")
// e dissolve no 1º quadro do vídeo (últimos 12 f) para o loop. A `Video` suprime a legenda enquanto ela está no ar.
import React from 'react';
import {AbsoluteFill, CanvasImage, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, DUR, PERFIL, entrada, useDuracaoPlano, type PerfilNome} from './motion';
import {MaskLine} from './texto';
import {PopSticker, SafeArea, useZona} from './graficos';
import {TEMA, g} from '../tema';

/** Logo em arquivo, senão o nome da marca em texto; sem nenhum dos dois, nada (nunca um ícone genérico). */
const Marca: React.FC<{perfil: PerfilNome; escala: number}> = ({perfil, escala}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = entrada(frame, fps, PERFIL[perfil]);
  const pop = {opacity: Math.min(1, s * 1.6), scale: 0.85 + 0.15 * s};
  if (TEMA.logo) return <CanvasImage src={staticFile(TEMA.logo)} fit="contain" width={g(55) * escala} height={g(55) * escala} style={pop} />;
  if (!TEMA.nome) return null;
  if (perfil === 'luxo') return <MaskLine text={TEMA.nome} size={TEMA.tipo.titulo * escala} weight={700} dur={DUR.hero} />;
  return <div style={{...pop, fontFamily: TEMA.fontes.titulo, fontSize: TEMA.tipo.titulo * escala, fontWeight: 800, lineHeight: 1.05, textAlign: 'center', color: TEMA.cores.texto}}>{TEMA.nome}</div>;
};

/** `loop`: o 1º quadro do vídeo (ex.: <Freeze frame={0}>{plano 1}</Freeze>). Sem ele a cartela termina limpa no fundo da marca,
 * que é o 1º quadro quando o vídeo abre em texto sobre fundo. Dura o que o plano dura (use dentro do plano final). Base do conteúdo: `yTexto`. */
export const CtaFinal: React.FC<{texto: string; loop?: React.ReactNode; perfil?: PerfilNome}> = ({texto, loop, perfil = TEMA.perfil}) => {
  const frame = useCurrentFrame();
  const durationInFrames = useDuracaoPlano();
  const {width} = useVideoConfig();
  const z = useZona();
  const escala = width / 1080;
  const fim = durationInFrames - 1;
  const p = interpolate(frame, [fim - DUR.transicao, fim], [0, 1], CLAMP); // dissolve no 1º quadro
  const push = interpolate(frame, [0, fim], [1, 1.05], CLAMP); // Ken Burns: uma direção só, linear
  const cta = texto.replace(/\*/g, '');
  const cor = (n: number) => Math.round(n * escala);
  return (
    <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo}}>
      <AbsoluteFill style={{opacity: 1 - p, scale: push}}>
        <SafeArea base={z.yTexto}>
          <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: cor(g(8)), maxWidth: z.largura}}>
            <Marca perfil={perfil} escala={escala} />
            {perfil === 'luxo' ? (
              <MaskLine text={cta} start={DUR.entrada} size={cor(TEMA.tipo.subtitulo)} weight={500} />
            ) : (
              <PopSticker text={cta} start={DUR.entrada} size={cor(TEMA.tipo.subtitulo - g(1))} rotate={perfil === 'divertido' ? -4 : 0} />
            )}
          </div>
        </SafeArea>
      </AbsoluteFill>
      {loop ? <AbsoluteFill style={{opacity: p}}>{loop}</AbsoluteFill> : null}
    </AbsoluteFill>
  );
};
