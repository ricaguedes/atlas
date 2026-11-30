// Tokens de motion (30 fps). Curvas, durações em frames, springs medidos, perfis, stagger, batidas.
import {createContext, useContext} from 'react';
import {Easing, interpolate, spring, useVideoConfig, type SpringConfig} from 'remotion';

/** Curvas nomeadas (cubic-bezier). "Easy Ease" do AE = desacelera ao chegar = ease-out do CSS. */
export const EASE = {
  outExpo: Easing.bezier(0.16, 1, 0.3, 1), // entrada padrão: pico de velocidade no início, cauda longa
  outQuint: Easing.bezier(0.22, 1, 0.36, 1), // entrada mais suave
  outCubic: Easing.bezier(0.33, 1, 0.68, 1), // opacidade, ajustes pequenos
  inExpo: Easing.bezier(0.7, 0, 0.84, 0), // saída
  inOutExpo: Easing.bezier(0.87, 0, 0.13, 1), // A→B dramático, whip, wipe
  inOutCubic: Easing.bezier(0.65, 0, 0.35, 1), // deslocamento neutro, câmera, Ken Burns
  outBack: Easing.bezier(0.34, 1.56, 0.64, 1), // overshoot ~10% (pop)
  inBack: Easing.bezier(0.36, 0, 0.66, -0.56), // antecipação
  aeEasyEase: Easing.bezier(0.333, 0, 0.667, 1), // F9 do After Effects
  m3Emphasized: Easing.bezier(0.2, 0, 0, 1), // UI "premium"
} as const;

export const CLAMP = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Durações em frames a 30 fps (1 f = 33 ms). Saída ≈ 70% da entrada. */
export const DUR = {
  micro: 6, // destaque de palavra, ícone (4–7)
  pop: 10, // sticker/CTA (8–12)
  entrada: 16, // texto/card (12–18)
  hero: 24, // logo/movimento grande (20–30)
  saida: 11,
  transicao: 12, // cena (8–15)
  whip: 10, // (8–14)
  stagger: 3, // (2–4)
} as const;

/** Springs MEDIDOS (measureSpring, 30 fps, 99,5%). Os de damping alto: SEMPRE com durationInFrames. */
export const SPRING = {
  liso: {damping: 200}, // 0% overshoot; assenta em 23 f → passe durationInFrames 16–24
  snap: {damping: 30, stiffness: 400, mass: 0.6}, // 8 f, 0% (whip, entrada seca)
  suave: {damping: 40, stiffness: 150}, // 19 f, 0%
  vida: {damping: 20, stiffness: 200}, // 15 f, 4,2% (botão/CTA)
  pop: {damping: 15, stiffness: 300, mass: 0.5}, // 12 f, 8,7%
  sticker: {damping: 12, stiffness: 200, mass: 0.6}, // 16 f, 12,7% (preço, emoji)
} as const satisfies Record<string, Partial<SpringConfig>>;

/** Perfis por intenção: mesmos componentes, outra personalidade. */
export type PerfilNome = 'impacto' | 'luxo' | 'divertido';
export type Perfil = {
  spring: Partial<SpringConfig>;
  durationInFrames?: number; // obrigatório quando damping ≥ 100
  stagger: number; // frames entre itens
  desloc: number; // px de deslocamento na entrada
  blur: number; // px de blur inicial
  ease: (t: number) => number; // curva para interpolate
  dur: number; // duração da entrada (frames)
};
export const PERFIL: Record<PerfilNome, Perfil> = {
  impacto: {spring: SPRING.snap, stagger: 2, desloc: 70, blur: 10, ease: EASE.outExpo, dur: 12},
  luxo: {spring: SPRING.liso, durationInFrames: 24, stagger: 4, desloc: 28, blur: 14, ease: EASE.inOutCubic, dur: 24},
  divertido: {spring: SPRING.sticker, stagger: 3, desloc: 90, blur: 0, ease: EASE.outBack, dur: 16},
};

/** Progresso 0→1 de uma entrada do perfil, com atraso em frames. */
export const entrada = (frame: number, fps: number, perfil: Perfil, delay = 0) =>
  spring({frame, fps, delay, config: perfil.spring, durationInFrames: perfil.durationInFrames});

/** 0 → 1 entre [from, from+dur] com easing. */
export const ramp = (frame: number, from: number, dur: number, easing: (t: number) => number = EASE.outExpo) =>
  interpolate(frame, [from, from + dur], [0, 1], {...CLAMP, easing});

/** Escala animada com percepção linear (regra do guia oficial: escala sempre perceptual-scale). */
export const escala = (frame: number, input: number[], output: number[], easing: (t: number) => number = EASE.outExpo) =>
  interpolate(frame, input, output, {...CLAMP, easing, output: 'perceptual-scale'});

/** Stagger com orçamento total ≤ 12 f: n=4 → 4, n=7 → 2, n=13+ → 1. */
export const staggerFor = (n: number, max = 4, budget = 12) => (n <= 1 ? 0 : Math.max(1, Math.min(max, Math.floor(budget / (n - 1)))));

/** Frames (inteiros) das batidas de `audio/batidas.json` (`batidas_ms` ou `fortes_ms`). Contagem de batidas e BPM: skill video-audio. */
export const framesDeBatidas = (ms: number[], fps = 30) => ms.map((m) => Math.round((m / 1000) * fps));

/** Duração do plano em quadros, fornecida por `Cenas`. Dentro de um plano use `useDuracaoPlano()`, não `useVideoConfig().durationInFrames`
 * (a composição inteira: o <AbsoluteFill> e a TransitionSeries escondem a duração da Sequence). */
export const DuracaoPlano = createContext<number | null>(null);
export const useDuracaoPlano = () => {
  const plano = useContext(DuracaoPlano);
  const {durationInFrames} = useVideoConfig();
  return plano ?? durationInFrames;
};
