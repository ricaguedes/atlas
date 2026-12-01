// Receitas de mão (track_rosto.py --modo mao): MaoPalma (elemento preso na palma), MaoDedos (número em cima de cada dedo levantado)
// e MaoTraco (traço desenhado no ar pela ponta do indicador). Leem `track-mao` do manifesto; tudo por useCurrentFrame (sem CSS transition).
// O alvo do plano é `mao-palma`, `mao-dedos` ou `mao-traco` no `vfx`; o vídeo da mão é o `children`. Palma de frente para a câmera.
import React, {useMemo} from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {TEMA} from '../tema';
import {cover, suavizar, useVfxJson, type PlanoVfx} from './vfx';

type Quadro = {f: number; ok: boolean; x: number; y: number; w: number; h: number; rot?: number; ancoras?: Record<string, [number, number]>; dedos?: number[]};
type MaoJson = {fps: number; width: number; height: number; track: Quadro[]};
export const DEDOS = ['polegar', 'indicador', 'meio', 'anelar', 'mindinho'] as const;

const preparar = (j: MaoJson, n: number) => {
  let ult = j.track.find((r) => r.ok) ?? j.track[0];
  const q = j.track.map((r) => (r.ok ? (ult = r) : {...ult, f: r.f}));   // quadro perdido segura o último válido
  const xs: Record<string, number[]> = {}, ys: Record<string, number[]> = {};
  for (const nome of Object.keys(q[0].ancoras ?? {})) {
    xs[nome] = suavizar(q.map((r) => r.ancoras?.[nome]?.[0] ?? r.x), n);
    ys[nome] = suavizar(q.map((r) => r.ancoras?.[nome]?.[1] ?? r.y), n);
  }
  const dedos = DEDOS.map((_, i) => suavizar(q.map((r) => r.dedos?.[i] ?? 0), 2).map((v) => (v >= 0.5 ? 1 : 0)));  // voto em 5 quadros
  const desde = dedos.map((a) => { let ini = 0; return a.map((v, k) => { if (k === 0 || v !== a[k - 1]) ini = k; return ini; }); });
  return {xs, ys, dedos, desde, rot: suavizar(q.map((r) => r.rot ?? 0), n), presenca: suavizar(j.track.map((r) => (r.ok ? 1 : 0)), 3),
    w: suavizar(q.map((r) => r.w), n), h: suavizar(q.map((r) => r.h), n), tem: q.some((r) => r.dedos)};
};

/** Dados da mão no quadro atual, já em pixels da composição (cover). `null` enquanto o JSON carrega. */
export const useMao = (plano: PlanoVfx, suavizacao = 2) => {
  const frame = useCurrentFrame();
  const {width: W, height: H} = useVideoConfig();
  const {dado: j} = useVfxJson<MaoJson>(plano.id, 'track-mao', `python3 <skills>/video-vfx/scripts/track_rosto.py <midia> --modo mao --projeto . --plano ${plano.id}`);
  const pre = useMemo(() => (j ? preparar(j, suavizacao) : null), [j, suavizacao]);
  if (!j || !pre) return null;
  const i = Math.min(Math.max(frame, 0), j.track.length - 1);
  const {s, dx, dy} = cover(j.width, j.height, W, H);
  const em = (nome: string, f: number) => (pre.xs[nome] ? ([pre.xs[nome][f] * s + dx, pre.ys[nome][f] * s + dy] as const) : null);   // âncora no quadro f
  const P = (nome: string) => em(nome, i);
  return {i, W, H, s, P, em, rot: pre.rot[i], presenca: pre.presenca[i], dedos: pre.dedos.map((a) => a[i]), desde: pre.desde.map((a) => a[i]),
    tam: Math.sqrt(pre.w[i] * pre.h[i]) * s, tem: pre.tem, pre, ok: j.track[i].ok};
};

const exigeDedos = (m: NonNullable<ReturnType<typeof useMao>>, plano: PlanoVfx) => {
  if (!m.tem) throw new Error(`MaoDedos: track-mao do plano ${plano.id} sem "dedos" (gerado por versão antiga). Regere: track_rosto.py <midia> --modo mao --plano ${plano.id}`);
};

/** Elemento preso na palma: segue posição, tamanho e inclinação da mão; entra e sai pela presença da mão (sem corte seco). */
export const MaoPalma: React.FC<{plano: PlanoVfx; children?: React.ReactNode; grafico?: React.ReactNode; escala?: number;
  offset?: {x: number; y: number}; seguirRotacao?: boolean; suavizacao?: number}> = ({plano, children, grafico, escala = 1, offset = {x: 0, y: 0}, seguirRotacao = true, suavizacao = 2}) => {
  const m = useMao(plano, suavizacao);
  if (!m) return <>{children}</>;
  const p = m.P('palma') ?? [m.W / 2, m.H / 2];
  const lado = m.tam * 0.6 * escala;
  return (
    <AbsoluteFill>
      <AbsoluteFill>{children}</AbsoluteFill>
      <div style={{position: 'absolute', left: p[0] + offset.x, top: p[1] + offset.y, width: lado, height: lado, translate: '-50% -50%',
        rotate: seguirRotacao ? `${m.rot}deg` : undefined, opacity: m.presenca, scale: String(0.6 + 0.4 * m.presenca)}}>
        {grafico ?? (
          <svg viewBox="0 0 200 200" width="100%" height="100%" style={{filter: `drop-shadow(0 0 ${lado / 10}px ${TEMA.cores.destaque})`}}>
            <path d={TEMA.logoPath} fill={TEMA.cores.destaque} stroke={TEMA.cores.contorno} strokeWidth={4} strokeLinejoin="round" />
          </svg>
        )}
      </div>
    </AbsoluteFill>
  );
};

/** Número em cima de cada dedo levantado (1, 2, 3… na ordem polegar → mindinho; `total` mostra só a soma sobre a palma).
 * O número "estoura" (spring) no quadro em que o dedo sobe. Dedo = ponta do dedo + deslocamento para fora da mão (gira com ela). */
export const MaoDedos: React.FC<{plano: PlanoVfx; children?: React.ReactNode; modo?: 'ordem' | 'total'; suavizacao?: number}> = ({plano, children, modo = 'ordem', suavizacao = 2}) => {
  const m = useMao(plano, suavizacao);
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!m) return <>{children}</>;
  exigeDedos(m, plano);
  const lado = TEMA.tipo.rotulo * 1.6 * (m.W / 1080);
  const sobe = (k: number) => spring({frame: frame - m.desde[k], fps, config: {damping: 11, stiffness: 180}});
  const rad = (m.rot * Math.PI) / 180, fora = [Math.sin(rad), -Math.cos(rad)];   // "para cima" da mão
  const Selo: React.FC<{x: number; y: number; n: number; k: number; grande?: boolean}> = ({x, y, n, k, grande}) => (
    <div style={{position: 'absolute', left: x, top: y, width: lado * (grande ? 1.6 : 1), height: lado * (grande ? 1.6 : 1), translate: '-50% -50%',
      scale: String(sobe(k) * m.presenca), borderRadius: '50%', background: TEMA.cores.destaque, color: TEMA.cores.textoSobreMarca, border: `${lado / 14}px solid ${TEMA.cores.contorno}`,
      display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TEMA.fontes.titulo, fontWeight: 800, fontSize: lado * (grande ? 1.0 : 0.62)}}>{n}</div>
  );
  let n = 0;
  const total = m.dedos.reduce((a: number, b: number) => a + b, 0);
  const palma = m.P('palma');
  return (
    <AbsoluteFill>
      <AbsoluteFill>{children}</AbsoluteFill>
      {modo === 'total'
        ? total > 0 && palma && <Selo x={palma[0]} y={palma[1]} n={total} k={0} grande />
        : DEDOS.map((nome, k) => {
          if (!m.dedos[k]) return null;
          const p = m.P(nome);
          n += 1;
          return p ? <Selo key={nome} x={p[0] + fora[0] * lado * 0.9} y={p[1] + fora[1] * lado * 0.9} n={n} k={k} /> : null;
        })}
    </AbsoluteFill>
  );
};

/** Traço desenhado no ar pela ponta do indicador. `gatilho="indicador"`: só risca enquanto aponta (só o indicador levantado; levantou a caneta,
 * o traço seguinte começa em outro ponto). `cauda` = quadros que o traço dura antes de sumir (padrão: fica até o fim do plano). */
export const MaoTraco: React.FC<{plano: PlanoVfx; children?: React.ReactNode; cor?: string; espessura?: number; gatilho?: 'sempre' | 'indicador';
  cauda?: number; inicio?: number; suavizacao?: number}> = ({plano, children, cor, espessura = 1, gatilho = 'sempre', cauda, inicio = 0, suavizacao = 3}) => {
  const m = useMao(plano, suavizacao);
  if (!m) return <>{children}</>;
  if (gatilho === 'indicador') exigeDedos(m, plano);
  const {pre, W} = m;
  const largura = Math.max(6, (W / 90) * espessura);
  const de = Math.max(inicio, cauda ? m.i - cauda : 0);
  const segs: (readonly [number, number])[][] = [[]];
  for (let f = de; f <= m.i; f++) {
    const pode = pre.presenca[f] > 0.5 && (gatilho === 'sempre' || (pre.dedos[1][f] === 1 && pre.dedos[2][f] + pre.dedos[3][f] + pre.dedos[4][f] === 0));
    const p = m.em('indicador', f);
    if (pode && p) segs[segs.length - 1].push(p); else if (segs[segs.length - 1].length) segs.push([]);
  }
  const ponta = m.P('indicador');
  return (
    <AbsoluteFill>
      <AbsoluteFill>{children}</AbsoluteFill>
      <svg width={m.W} height={m.H} style={{position: 'absolute', left: 0, top: 0, filter: `drop-shadow(0 0 ${largura}px ${cor ?? TEMA.cores.destaque})`}}>
        {segs.filter((p) => p.length > 1).map((p, k) => (
          <polyline key={k} points={p.map((q) => q.join(',')).join(' ')} fill="none" stroke={cor ?? TEMA.cores.destaque} strokeWidth={largura} strokeLinecap="round" strokeLinejoin="round" />
        ))}
        {ponta && m.presenca > 0.5 && <circle cx={ponta[0]} cy={ponta[1]} r={largura * 0.9} fill={TEMA.cores.texto} />}
      </svg>
    </AbsoluteFill>
  );
};
