// Gráficos de tela: SafeArea, Scrim, LowerThird, PopSticker (CTA/preço com squash&stretch), KenBurns.
import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, EASE, SPRING, escala, useDuracaoPlano} from './motion';
import {TEMA, g, zonaSegura} from '../tema';

/** Zona segura do contrato para o tamanho da composição (1080×1920: x 60–940, y 220–1500) e `yTexto`: base da legenda e do CTA
 * (y 1400 em 9:16, decisão de marca; a caixa vai até 1500). */
export const useZona = () => {
  const {width, height} = useVideoConfig();
  return {...zonaSegura(width, height), yTexto: Math.round((1400 / 1920) * height), width, height};
};

/** Moldura com as margens da zona segura. Todo texto/CTA/logo vai dentro dela. `base`: y do limite inferior (padrão da caixa: `y1`; CTA e legenda: `yTexto`). */
export const SafeArea: React.FC<{children: React.ReactNode; align?: 'center' | 'start' | 'end'; justify?: 'center' | 'flex-start' | 'flex-end'; base?: number}> = ({
  children,
  align = 'center',
  justify = 'center',
  base,
}) => {
  const z = useZona();
  return (
    <AbsoluteFill style={{paddingTop: z.y0, paddingBottom: z.height - (base ?? z.y1), paddingLeft: z.x0, paddingRight: z.width - z.x1, alignItems: align === 'start' ? 'flex-start' : align === 'end' ? 'flex-end' : 'center', justifyContent: justify}}>
      {children}
    </AbsoluteFill>
  );
};

/** Degradê escuro (0→60%) atrás do texto sobre vídeo/foto, para garantir contraste. */
export const Scrim: React.FC<{from?: 'bottom' | 'top'; strength?: number}> = ({from = 'bottom', strength = 0.6}) => (
  <AbsoluteFill style={{background: `linear-gradient(to ${from === 'bottom' ? 'top' : 'bottom'}, color-mix(in srgb, ${TEMA.cores.contorno} ${strength * 100}%, transparent) 0%, transparent 55%)`}} />
);

/** Lower third: barra cresce, nome e cargo sobem de máscara com follow-through (+4 f). Entrada 16 f, saída 11 f. */
export const LowerThird: React.FC<{name: string; role: string; color?: string; textColor?: string; bottom?: number}> = ({
  name,
  role,
  color = TEMA.cores.marca,
  textColor = TEMA.cores.textoSobreMarca,
  bottom,
}) => {
  const z = useZona();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const durationInFrames = useDuracaoPlano();
  const sp = (delay: number, dur = 16) => spring({frame, fps, delay, durationInFrames: dur, config: SPRING.liso});
  const bar = sp(0);
  const nameP = sp(4);
  const roleP = sp(8);
  const out = sp(durationInFrames - 11, 11);
  return (
    <div style={{position: 'absolute', left: z.x0 + g(3.5), bottom: bottom ?? z.height - z.y1 + g(5), opacity: 1 - out, translate: `${-out * 40}px 0px`, fontFamily: TEMA.fontes.titulo}}>
      <div style={{position: 'absolute', inset: '-16px -28px', background: color, borderRadius: 12, scale: `${bar} 1`, transformOrigin: 'left center'}} />
      <div style={{position: 'relative', overflow: 'hidden', color: textColor}}>
        <div style={{fontSize: TEMA.tipo.apoio + g(1), fontWeight: 800, translate: `0px ${(1 - nameP) * 100}%`}}>{name}</div>
      </div>
      <div style={{position: 'relative', overflow: 'hidden', color: textColor}}>
        <div style={{fontSize: TEMA.tipo.rotulo, fontWeight: 500, translate: `0px ${(1 - roleP) * 100}%`}}>{role}</div>
      </div>
    </div>
  );
};

/** Selo/botão que "pula" (spring com overshoot + squash&stretch no pouso). CTA, preço, oferta. */
export const PopSticker: React.FC<{text: string; start?: number; color?: string; textColor?: string; size?: number; rotate?: number}> = ({
  text,
  start = 0,
  color = TEMA.cores.destaque,
  textColor = TEMA.cores.textoSobreMarca,
  size = TEMA.tipo.subtitulo - g(1),
  rotate = -4,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, delay: start, config: SPRING.sticker});
  const sq = interpolate(s, [0, 0.6, 1, 1.12], [0, 0.12, 0, -0.08], CLAMP); // estica na subida, achata no overshoot
  const sc = interpolate(s, [0, 1], [0.4, 1]);
  return (
    <div
      style={{
        display: 'inline-block',
        padding: `${g(3)}px ${g(6)}px`,
        borderRadius: 999,
        background: color,
        color: textColor,
        fontFamily: TEMA.fontes.titulo,
        fontSize: size,
        fontWeight: 800,
        whiteSpace: 'pre',
        opacity: Math.min(1, s * 3),
        rotate: `${rotate}deg`,
        scale: `${sc * (1 - sq)} ${sc * (1 + sq)}`,
        boxShadow: `0 12px 32px color-mix(in srgb, ${TEMA.cores.contorno} 35%, transparent)`,
      }}
    >
      {text}
    </div>
  );
};

/** Foto ou plano parado com push-in lento (Ken Burns). `to` ≤ 1,08; alterne in/out entre fotos seguidas. */
export const KenBurns: React.FC<{children: React.ReactNode; from?: number; to?: number; panX?: number}> = ({children, from = 1, to = 1.08, panX = 0}) => {
  const frame = useCurrentFrame();
  const durationInFrames = useDuracaoPlano();
  const sc = escala(frame, [0, durationInFrames], [from, to], EASE.inOutCubic);
  const x = interpolate(frame, [0, durationInFrames], [0, panX], {...CLAMP, easing: EASE.inOutCubic});
  return <AbsoluteFill style={{scale: sc, translate: `${x}px 0px`, overflow: 'hidden'}}>{children}</AbsoluteFill>;
};
