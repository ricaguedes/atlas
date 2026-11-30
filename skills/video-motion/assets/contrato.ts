// Dados do contrato (skills/video/references/contratos.md): tipos, leitura dos JSON via staticFile e linha do tempo do shotlist.
import {staticFile} from 'remotion';
import type {PalavrasJson} from './legenda';
import {framesDaTransicao, type TransicaoNome} from './transicoes';

export type Plano = {
  id: string;
  rota: 'codigo' | 'ia' | 'material' | 'motion' | string;
  falas?: string[];
  duracao_s_estimada?: number | null;
  inicio_frame?: number | null;
  duracao_frames?: number | null;
  texto_tela?: string | null;
  midia?: string | null;
  vfx?: string[];
  sfx?: string[];
  transicao_saida?: string | null;
};
export type Shotlist = {fps: number; largura: number; altura: number; planos: Plano[]};
export type Batidas = {bpm?: number; batidas_ms: number[]; fortes_ms: number[]};

/** Lê um JSON de public/ (link para a pasta do projeto). Ausente ou inválido = null. */
export const lerJson = async <T,>(caminho: string): Promise<T | null> => {
  try {
    const r = await fetch(staticFile(caminho));
    return r.ok ? ((await r.json()) as T) : null;
  } catch {
    return null;
  }
};

/** O arquivo existe em public/? (o Studio responde 200 com HTML para o que não existe). */
export const existe = async (caminho: string) => {
  try {
    const r = await fetch(staticFile(caminho), {method: 'HEAD'});
    return r.ok && !(r.headers.get('content-type') ?? '').includes('text/html');
  } catch {
    return false;
  }
};

export type PlanoT = {
  plano: Plano;
  i: number;
  inicio: number; // frame em que o plano começa na linha do tempo (áudio é o relógio)
  dur: number; // frames até o início do seguinte (último plano: o seu duracao_frames)
  saida: TransicaoNome; // transição de saída efetiva (último plano: corte)
  T: number; // frames que o plano fica a mais na tela por causa da transição de saída
  entradaT: number; // T da transição que traz este plano (texto espera ela acabar)
};

/** Linha do tempo do shotlist. inicio_frame/duracao_frames vêm do cronometrar.py; se ainda forem null, encadeia por
 * `edlFrames` (plano com plano/edl.json) ou round(duracao_s_estimada × fps). */
export const temporizar = (s: Shotlist, edlFrames: number | null): PlanoT[] => {
  let acc = 0;
  const base = s.planos.map((plano) => {
    const inicio = plano.inicio_frame ?? acc;
    const dur = plano.duracao_frames ?? (plano.midia === 'plano/edl.json' && edlFrames ? edlFrames : Math.round((plano.duracao_s_estimada ?? 3) * s.fps));
    acc = inicio + dur;
    return {plano, inicio, dur};
  });
  return base.map((b, i) => {
    const prox = base[i + 1];
    const pedida = (b.plano.transicao_saida ?? 'corte') as TransicaoNome;
    const saida = prox ? pedida : 'corte';
    return {
      ...b,
      i,
      dur: prox ? prox.inicio - b.inicio : b.dur,
      saida,
      T: framesDaTransicao(saida),
      entradaT: i > 0 ? framesDaTransicao(base[i - 1].plano.transicao_saida) : 0,
    };
  });
};

export const duracaoTotal = (planos: PlanoT[]) => (planos.length ? planos[planos.length - 1].inicio + planos[planos.length - 1].dur : 1);
