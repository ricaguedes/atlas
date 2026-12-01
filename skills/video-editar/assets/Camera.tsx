// Câmera do material gravado: escala e desloca a imagem (a timeline do EDL, já reenquadrada) pelos quadros do camera.json.
// Vai dentro do plano `material` (frame local = frame da linha do tempo final, o plano do EDL começa no 0). Só useCurrentFrame.
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import type {Camera as CameraDados} from "./cameraDados";

export const Camera: React.FC<{camera: CameraDados; children: React.ReactNode}> = ({camera, children}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const [escala, cx, cy] = camera.quadros[Math.min(Math.max(frame, 0), camera.quadros.length - 1)];
  // o ponto (cx, cy) da imagem vai ao centro da tela; camera.py garante que a borda do quadro nunca aparece
  const transform = `translate(${width / 2}px, ${height / 2}px) scale(${escala}) translate(${-cx * width}px, ${-cy * height}px)`;
  return (
    <AbsoluteFill style={{overflow: "hidden"}}>
      <AbsoluteFill style={{transformOrigin: "0px 0px", transform}}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};
