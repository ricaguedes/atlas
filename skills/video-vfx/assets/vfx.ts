// Base dos efeitos VFX: tipos, leitura do manifesto (gerado/vfx/manifesto.json, escrito pelos scripts da video-vfx) e helpers.
// Todo arquivo entra por staticFile("<caminho do contrato>"). Nenhum componente toca áudio (vídeos entram mudos).
import {useEffect, useState} from 'react';
import {staticFile, useDelayRender} from 'remotion';

/** Subconjunto do plano do shotlist que os efeitos usam. */
export type PlanoVfx = {id: string; midia?: string; texto_tela?: string; vfx?: string[]; duracao_frames?: number | null};
export type EntradaVfx = {arquivo: string; base?: string; fps?: number; [k: string]: unknown};
export type Manifesto = Record<string, Record<string, EntradaVfx>>;

const cache = new Map<string, Promise<unknown>>();
const lerCache = (caminho: string) => {
  if (!cache.has(caminho)) cache.set(caminho, fetch(staticFile(caminho)).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  return cache.get(caminho) as Promise<unknown>;
};

/** Lê um JSON do projeto e segura o render até chegar. `undefined` = carregando; `null` = não existe.
 * Passe `undefined` como caminho enquanto ainda não o conhece (ex.: o manifesto está carregando): o render continua preso. */
export function useJson<T>(caminho: string | null | undefined): T | null | undefined {
  const {delayRender, continueRender} = useDelayRender();
  const [dado, setDado] = useState<T | null | undefined>(undefined);
  const [handle] = useState(() => (caminho === null ? null : delayRender(`vfx json ${caminho ?? '(aguardando manifesto)'}`)));
  useEffect(() => {
    if (caminho === undefined) return;
    let vivo = true;
    if (caminho === null) {
      if (handle !== null) continueRender(handle);
      return;
    }
    lerCache(caminho).then((v) => {
      if (vivo) setDado(v as T | null);
      if (handle !== null) continueRender(handle);
    });
    return () => {
      vivo = false;
    };
  }, [caminho, handle, continueRender]);
  return caminho === null ? null : dado;
}

/** Entrada do manifesto para (plano, tipo). Tipos: recorte, mascara, profundidade, camera, reenquadro, track-<alvo>, objeto. */
export function useVfx(plano: string, tipo: string): EntradaVfx | null | undefined {
  const m = useJson<Manifesto>('gerado/vfx/manifesto.json');
  if (m === undefined) return undefined;
  return m?.[plano]?.[tipo] ?? null;
}

/** Como useVfx, mas para o render com erro claro se o arquivo não foi gerado (nunca entrega vídeo sem o efeito). */
export function useVfxObrigatorio(plano: string, tipo: string, comando: string): EntradaVfx | undefined {
  const e = useVfx(plano, tipo);
  if (e === null) throw new Error(`vfx: plano ${plano} sem "${tipo}" em gerado/vfx/manifesto.json. Rode: ${comando}`);
  return e;
}

/** Entrada obrigatória do manifesto + o JSON que ela aponta (track, câmera, reenquadro). `dado` undefined = ainda carregando. */
export function useVfxJson<T>(plano: string, tipo: string, comando: string): {ent: EntradaVfx | undefined; dado: T | null | undefined} {
  const ent = useVfxObrigatorio(plano, tipo, comando);
  const dado = useJson<T>(ent === undefined ? undefined : ent.arquivo);
  return {ent, dado};
}

/** "brutos/video/a.mp4#4.0-6.5" -> {arquivo, ini, fim} (segundos). */
export const partesMidia = (midia: string) => {
  const [arquivo, faixa] = midia.split('#');
  const [a, b] = (faixa ?? '').split('-');
  return {arquivo, ini: a ? Number(a) : 0, fim: b ? Number(b) : null};
};

/** Alvo de `track:<alvo>` na lista vfx do plano (o Video.tsx não passa o alvo: lemos daqui). */
export const alvoDoPlano = (plano: PlanoVfx, prefixo = 'track'): string | undefined =>
  plano.vfx?.find((v) => v.startsWith(prefixo + ':'))?.slice(prefixo.length + 1);

/** Média móvel centrada (janela 2n+1) sobre números; segura o último valor válido. */
export const suavizar = (v: number[], n = 2): number[] => v.map((_, i) => {
  const a = v.slice(Math.max(0, i - n), i + n + 1);
  return a.reduce((s, x) => s + x, 0) / a.length;
});

/** Ajuste "cover" de um vídeo de origem (w×h) numa composição (W×H). */
export const cover = (vw: number, vh: number, W: number, H: number) => {
  const s = Math.max(W / vw, H / vh);
  return {s, dx: (W - vw * s) / 2, dy: (H - vh * s) / 2};
};

/** Focos para o <Reenquadro> da video-editar a partir do JSON do reenquadrar.py. */
export const focosDeReenquadro = (j: {focos: {frame: number; x: number}[]}) => j.focos;
