// Plano da rota `material` do shotlist: imagem MUDA (o som vem de audio/mix.wav, feito pela video-audio).
//   plano.midia = "plano/edl.json"          -> a timeline de cortes inteira (trecho = 1 <Series.Sequence>); com edl.camera, dentro da <Camera>
//   plano.midia = "brutos/video/x.mp4#4.0-6.5" -> 1 clipe, faixa em segundos (sem "#": do início)
//   plano.midia = imagem (jpg, png, webp...) -> foto em cover
// Legenda, trilha, transições e efeitos NÃO entram aqui: são da video-motion (src/motion) e do mix.
import {Video} from "@remotion/media";
import {AbsoluteFill, CanvasImage, Series, staticFile, useVideoConfig} from "remotion";
import {TEMA} from "../tema";
import {trechosEmFrames, type Edl} from "./edl";
import {Camera} from "./Camera";
import {Reenquadro} from "./Reenquadro";

export type PlanoMaterialRef = {id: string; midia: string; duracao_frames?: number | null};

const EXT_IMAGEM = /\.(jpe?g|png|webp|avif|gif|bmp)$/i;
const cheio = {width: "100%", height: "100%"} as const;

const Clipe: React.FC<{src: string; trimBefore: number; focos?: {frame: number; x: number}[]}> = ({src, trimBefore, focos}) => {
  const {width, height} = useVideoConfig();
  // focos: fonte 16:9 em composição vertical (outra proporção: use <Reenquadro> direto)
  if (focos && focos.length > 0 && height > width) {
    return <Reenquadro src={src} trimBefore={trimBefore} fonteLargura={1920} fonteAltura={1080} focos={focos} />;
  }
  return <Video src={src} trimBefore={trimBefore} muted objectFit="cover" style={cheio} />;
};

export const PlanoMaterial: React.FC<{plano: PlanoMaterialRef; edl?: Edl | null}> = ({plano, edl}) => {
  const {fps} = useVideoConfig();
  const [arquivo, faixa] = plano.midia.split("#");
  let conteudo: React.ReactNode = null;
  if (arquivo === "plano/edl.json") {
    if (!edl) throw new Error("PlanoMaterial: plano.midia aponta para plano/edl.json mas a prop edl está vazia");
    const timeline = (
      <Series>
        {trechosEmFrames(edl).map((t) => (
          <Series.Sequence key={t.id} name={t.id} durationInFrames={t.duration}>
            <Clipe src={t.src} trimBefore={t.trimBefore} focos={t.focos} />
          </Series.Sequence>
        ))}
      </Series>
    );
    // câmera do plano/camera.json (camera.py) por cima do reenquadro; sem ela, a timeline como está
    conteudo = edl.camera ? <Camera camera={edl.camera}>{timeline}</Camera> : timeline;
  } else if (EXT_IMAGEM.test(arquivo)) {
    conteudo = <CanvasImage src={staticFile(arquivo)} style={cheio} />;
  } else {
    const inicioS = faixa ? parseFloat(faixa.split("-")[0]) : 0;
    conteudo = <Clipe src={staticFile(arquivo)} trimBefore={Math.round(inicioS * fps)} />;
  }
  return <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo}}>{conteudo}</AbsoluteFill>;
};
