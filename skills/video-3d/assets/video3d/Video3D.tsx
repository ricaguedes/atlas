import React from 'react';
import { AbsoluteFill, Audio, CalculateMetadataFunction, Sequence, staticFile } from 'remotion';
import { Plano3D } from './Plano3D';
import { Elenco, MARCA_PADRAO, Marca, Shotlist, Visemas } from './tipos';

// Composição de TESTE da video-3d (só planos `codigo`). A composição final é a `Video` da video-motion, que usa <Plano3D>.
export type Video3DProps = {
  shotlist: Shotlist | null; elenco: Elenco | null; visemas: Visemas | null;
  marca: Marca; audio: string | null; // só para conferir a prévia; na entrega o áudio é o mix.wav tocado pela composição Video
  handheld?: number;
};
export const props3DPadrao: Video3DProps = { shotlist: null, elenco: null, visemas: null, marca: MARCA_PADRAO, audio: 'audio/narracao.wav' };

const ler = async <T,>(arq: string) => (await fetch(staticFile(arq))).json() as Promise<T>;
/** Lê os JSON do contrato via staticFile (remotion/public liga para as pastas do projeto). */
export const lerDados3D = async () => {
  const [shotlist, elenco, visemas] = await Promise.all([ler<Shotlist>('plano/shotlist.json'), ler<Elenco>('elenco/elenco.json'), ler<Visemas>('audio/visemas.json')]);
  return { shotlist, elenco, visemas };
};
/** Frames extras de cada transição de saída (contratos.md): o plano fica na tela duracao_frames + T. */
export const TRANSICAO: Record<string, number> = { corte: 0, whip: 10, zoom: 10, fade: 12 };

export const calcularMetadados: CalculateMetadataFunction<Video3DProps> = async ({ props }) => {
  const d = await lerDados3D();
  const fim = Math.max(...d.shotlist.planos.map((p) => (p.inicio_frame ?? 0) + (p.duracao_frames ?? 0)));
  return { durationInFrames: fim, fps: d.shotlist.fps, width: d.shotlist.largura, height: d.shotlist.altura, props: { ...props, ...d } };
};

export const Video3D: React.FC<Video3DProps> = ({ shotlist, elenco, visemas, marca, audio, handheld }) => {
  if (!shotlist || !elenco || !visemas) return null;
  return (
    <AbsoluteFill style={{ background: marca.fundo }}>
      {shotlist.planos.filter((p) => p.rota === 'codigo').map((p) => (
        <Sequence key={p.id} from={p.inicio_frame ?? 0} durationInFrames={(p.duracao_frames ?? 90) + (TRANSICAO[p.transicao_saida ?? 'corte'] ?? 0)} premountFor={30}>
          <Plano3D plano={p} elenco={elenco} visemas={visemas} marca={marca} largura={shotlist.largura} altura={shotlist.altura} handheld={handheld} />
        </Sequence>
      ))}
      {audio ? <Audio src={staticFile(audio)} /> : null}
    </AbsoluteFill>
  );
};
