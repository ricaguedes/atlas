// Reenquadra fonte horizontal (16:9) para vertical (9:16): janela vertical que desliza entre pontos de foco.
// Uso: <Reenquadro src={staticFile(...)} fonteLargura={1920} fonteAltura={1080} focos={[{frame: 0, x: 0.3}, {frame: 90, x: 0.6}]} />
// `frame` dos focos é local ao trecho (0 = primeiro frame do trecho). Imagem muda: o som vem de audio/mix.wav.
import {Video} from "@remotion/media";
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from "remotion";

export type Foco = {frame: number; x: number}; // x: centro do assunto, 0 (esquerda) a 1 (direita) da largura da fonte

const Janela: React.FC<{src: string; trimBefore: number; larguraVideo: number; focos: Foco[]}> = ({src, trimBefore, larguraVideo, focos}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const lista = [...focos].sort((a, b) => a.frame - b.frame);
  const centro =
    lista.length === 1
      ? lista[0].x
      : interpolate(frame, lista.map((f) => f.frame), lista.map((f) => f.x), {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.inOut(Easing.cubic), // suave: câmera que acompanha, sem solavanco
        });
  const deslocamento = Math.min(Math.max(centro * larguraVideo - width / 2, 0), larguraVideo - width);
  return (
    <Video
      src={src}
      trimBefore={trimBefore}
      muted
      objectFit="cover"
      style={{position: "absolute", top: 0, left: 0, width: larguraVideo, height, translate: `${-deslocamento}px 0px`}}
    />
  );
};

export const Reenquadro: React.FC<{src: string; trimBefore?: number; fonteLargura: number; fonteAltura: number; focos: Foco[]}> = ({src, trimBefore = 0, fonteLargura, fonteAltura, focos}) => {
  const {height} = useVideoConfig();
  return (
    <AbsoluteFill style={{overflow: "hidden"}}>
      <Janela src={src} trimBefore={trimBefore} larguraVideo={Math.round((height * fonteLargura) / fonteAltura)} focos={focos} />
    </AbsoluteFill>
  );
};
