// plano/camera.json (formato em references/camera.md): câmera do material gravado, um quadro [escala, cx, cy] por frame
// da linha do tempo final. escala >= 1; (cx, cy) = ponto da imagem (0 a 1) que fica no centro da tela. Gerado por camera.py.
import {staticFile} from "remotion";
import {z} from "zod";

export const cameraSchema = z.object({
  versao: z.literal(1),
  fps: z.number(),
  largura: z.number(),
  altura: z.number(),
  duracao_frames: z.number(),
  quadros: z.array(z.tuple([z.number(), z.number(), z.number()])),
});
export type Camera = z.infer<typeof cameraSchema>;

// Chame no calculateMetadata (junto do EDL: carregarEdl() já faz isso). Sem camera.json devolve null e a imagem fica como está.
export const carregarCamera = async (caminho = "plano/camera.json"): Promise<Camera | null> => {
  const r = await fetch(staticFile(caminho));
  if (!r.ok || !(r.headers.get("content-type") ?? "").includes("json")) return null; // o servidor do Studio responde HTML a arquivo ausente
  return cameraSchema.parse(await r.json());
};
