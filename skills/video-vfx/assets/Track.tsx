// Gráfico colado em alvo rastreado (track_caixa.py = caixa/ponto; track_rosto.py = rosto/pose/mão). Coordenadas do JSON são
// pixels do vídeo de origem; aqui viram pixels da composição (ajuste "cover", o vídeo ocupa o quadro todo).
// O Video.tsx chama <Track plano>{base}</Track>; o alvo vem da prop `alvo` ou do token `track:<alvo>` do plano.vfx.
import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {TEMA} from '../tema';
import {alvoDoPlano, cover, suavizar, useVfxJson, type PlanoVfx} from './vfx';

type Quadro = {f: number; ok: boolean; x: number; y: number; w: number; h: number; rot?: number; ancoras?: Record<string, [number, number]>};
export type TrackJson = {fps: number; width: number; height: number; track: Quadro[]};

/** Posição suavizada de um quadro do track (média móvel de ±n quadros; quadro perdido mantém o último válido). */
export const usarTrack = (j: TrackJson | null | undefined, frame: number, n = 2) => {
  const pre = useMemo(() => {
    if (!j) return null;
    let ult = j.track[0];
    const q = j.track.map((r) => (r.ok ? (ult = r) : { ...ult, f: r.f }));
    const xs = suavizar(q.map((r) => r.x), n), ys = suavizar(q.map((r) => r.y), n);
    const ws = suavizar(q.map((r) => r.w), n), hs = suavizar(q.map((r) => r.h), n), rs = suavizar(q.map((r) => r.rot ?? 0), n);
    return {q, xs, ys, ws, hs, rs};
  }, [j, n]);
  if (!j || !pre) return null;
  const i = Math.min(Math.max(frame, 0), pre.q.length - 1);
  return {x: pre.xs[i], y: pre.ys[i], w: pre.ws[i], h: pre.hs[i], rot: pre.rs[i], ancoras: pre.q[i].ancoras, ok: j.track[i].ok};
};

type Ancora = 'centro' | 'topo' | 'base' | string; // string = nome em ancoras (ex.: testa, nariz, ombro_e)

export const Track: React.FC<{
  plano: PlanoVfx; children: React.ReactNode; alvo?: string; grafico?: React.ReactNode; ancora?: Ancora;
  offset?: {x: number; y: number}; escala?: number; seguirRotacao?: boolean; suavizacao?: number;
}> = ({plano, children, alvo, grafico, ancora = 'centro', offset = {x: 0, y: 0}, escala = 1, seguirRotacao = false, suavizacao = 2}) => {
  const frame = useCurrentFrame();
  const {width: W, height: H} = useVideoConfig();
  const nome = alvo ?? alvoDoPlano(plano);
  if (!nome) throw new Error(`Track: plano ${plano.id} sem alvo (use "track:<alvo>" no vfx ou a prop alvo)`);
  const {dado: j} = useVfxJson<TrackJson>(plano.id, `track-${nome}`, `track_caixa.py|track_rosto.py <midia> --nome ${nome} --projeto . --plano ${plano.id}`);
  const t = usarTrack(j, frame, suavizacao);
  if (!j || !t) return <>{children}</>;
  const {s, dx, dy} = cover(j.width, j.height, W, H);
  const P = (px: number, py: number) => [px * s + dx, py * s + dy] as const;
  let [ax, ay] = P(t.x + t.w / 2, t.y + t.h / 2);
  if (ancora === 'topo') [ax, ay] = P(t.x + t.w / 2, t.y);
  else if (ancora === 'base') [ax, ay] = P(t.x + t.w / 2, t.y + t.h);
  else if (ancora !== 'centro' && t.ancoras?.[ancora]) [ax, ay] = P(...t.ancoras[ancora]);
  const bw = t.w * s * escala, bh = t.h * s * escala;
  return (
    <AbsoluteFill>
      <AbsoluteFill>{children}</AbsoluteFill>
      <div style={{position: 'absolute', left: ax + offset.x, top: ay + offset.y, translate: '-50% -50%', rotate: seguirRotacao ? `${t.rot}deg` : undefined, opacity: t.ok ? 1 : 0.55}}>
        {grafico ?? <div style={{width: bw, height: bh, border: `${Math.max(4, W / 180)}px solid ${TEMA.cores.destaque}`, borderRadius: 16}} />}
      </div>
    </AbsoluteFill>
  );
};
