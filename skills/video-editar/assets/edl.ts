// plano/edl.json (formato em references/corte-transcricao.md) e a conversão de ms para frames.
// Uma só conta de frames: PlanoMaterial (imagem muda) e VozEditada (som da edição) usam trechosEmFrames,
// então a imagem e o audio/voz_editada.wav têm a mesma duração e as mesmas emendas.
import {staticFile} from "remotion";
import {z} from "zod";
import {carregarCamera, type Camera} from "./cameraDados";

export const edlSchema = z.object({
  versao: z.literal(1),
  fps: z.number(),
  largura: z.number(),
  altura: z.number(),
  fontes: z.record(z.string(), z.object({arquivo: z.string(), proxy: z.string().nullable(), duracao_ms: z.number()})),
  trechos: z.array(
    z.object({
      id: z.string(),
      fonte: z.string(),
      inicio_ms: z.number(),
      fim_ms: z.number(),
      fade_ms: z.number(),
      focos: z.array(z.object({frame: z.number(), x: z.number()})).optional(), // reenquadro 16:9 -> 9:16 (Reenquadro.tsx)
    }),
  ),
  duracao_ms: z.number(),
});
export type Edl = z.infer<typeof edlSchema> & {camera?: Camera | null}; // camera: plano/camera.json, se existir

// Chame no calculateMetadata (nada de fetch dentro de componente). Carrega junto o plano/camera.json (câmera do material),
// se houver; camera.json de outra edição (duração diferente) para o render com a instrução de refazer.
export const carregarEdl = async (caminho = "plano/edl.json"): Promise<Edl> => {
  const edl: Edl = edlSchema.parse(await (await fetch(staticFile(caminho))).json());
  const caminhoCamera = caminho.replace(/edl\.json$/, "camera.json");
  const camera = caminhoCamera === caminho ? null : await carregarCamera(caminhoCamera);
  if (camera && camera.duracao_frames !== duracaoEmFrames(edl)) {
    throw new Error(`camera.json desatualizado (${camera.duracao_frames} frames, o EDL tem ${duracaoEmFrames(edl)}): rode camera.py de novo`);
  }
  return {...edl, camera};
};

export type TrechoFrames = {
  id: string;
  src: string; // proxy quando existe (mesma duração e tempos do original)
  trimBefore: number; // frame da fonte onde o trecho começa
  duration: number;
  fadeFrames: number;
  focos?: {frame: number; x: number}[];
};

// A duração de cada trecho sai da diferença entre posições acumuladas e arredondadas: sem deriva de arredondamento.
export const trechosEmFrames = (edl: Edl): TrechoFrames[] => {
  let acumuladoMs = 0;
  let fimAnterior = 0;
  return edl.trechos.map((t) => {
    acumuladoMs += t.fim_ms - t.inicio_ms;
    const fim = Math.max(fimAnterior + 1, Math.round((acumuladoMs * edl.fps) / 1000));
    const duration = fim - fimAnterior;
    fimAnterior = fim;
    const f = edl.fontes[t.fonte];
    return {
      id: t.id,
      src: staticFile(f.proxy ?? f.arquivo),
      trimBefore: Math.round((t.inicio_ms * edl.fps) / 1000),
      duration,
      fadeFrames: Math.max(1, Math.round((t.fade_ms * edl.fps) / 1000)),
      focos: t.focos,
    };
  });
};

export const duracaoEmFrames = (edl: Edl): number => trechosEmFrames(edl).reduce((s, t) => s + t.duration, 0);
