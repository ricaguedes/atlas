// Composições auxiliares da edição (não são o vídeo final: a `Video` é da video-motion).
//   VozEditada: SÓ áudio, os trechos do EDL com o som original e fade de 30 ms em cada emenda.
//     cd remotion && npx remotion render VozEditada ../audio/voz_editada.wav --codec=wav
//     Entrada da transcrição (audio/palavras.json) e do mix. Dura o mesmo que a imagem da edição.
//   PreviaEdicao: só a imagem do EDL (muda), para olhar as emendas em stills (npx remotion still PreviaEdicao ...).
// Registre no Root.tsx do projeto: <ComposicoesEditar />  (import de "./editar/Composicoes").
import {Audio} from "@remotion/media";
import {Composition, Series, interpolate, useCurrentFrame, type CalculateMetadataFunction} from "remotion";
import {carregarEdl, duracaoEmFrames, trechosEmFrames, type Edl, type TrechoFrames} from "./edl";
import {PlanoMaterial} from "./PlanoMaterial";

type Props = {edlPath: string; edl: Edl | null};

// useCurrentFrame() só aqui (menor componente): dentro do Series.Sequence vale o frame local do trecho.
const VozDoTrecho: React.FC<{t: TrechoFrames}> = ({t}) => {
  const local = useCurrentFrame();
  const volume = Math.min(
    interpolate(local, [-1, t.fadeFrames], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"}),
    interpolate(local, [t.duration - t.fadeFrames - 1, t.duration], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"}),
  );
  return <Audio src={t.src} trimBefore={t.trimBefore} volume={volume} />;
};

export const VozEditada: React.FC<Props> = ({edl}) => {
  if (!edl) return null;
  return (
    <Series>
      {trechosEmFrames(edl).map((t) => (
        <Series.Sequence key={t.id} name={t.id} durationInFrames={t.duration}>
          <VozDoTrecho t={t} />
        </Series.Sequence>
      ))}
    </Series>
  );
};

const calcular: CalculateMetadataFunction<Props> = async ({props}) => {
  const edl = await carregarEdl(props.edlPath);
  return {durationInFrames: duracaoEmFrames(edl), fps: edl.fps, width: edl.largura, height: edl.altura, props: {...props, edl}};
};

const Previa: React.FC<Props> = ({edl}) => <PlanoMaterial plano={{id: "previa", midia: "plano/edl.json"}} edl={edl} />;

export const ComposicoesEditar: React.FC = () => (
  <>
    {(["VozEditada", "PreviaEdicao"] as const).map((id) => (
      <Composition
        key={id}
        id={id}
        component={id === "VozEditada" ? VozEditada : Previa}
        calculateMetadata={calcular}
        defaultProps={{edlPath: "plano/edl.json", edl: null}}
        durationInFrames={30}
        fps={30}
        width={1080}
        height={1920}
      />
    ))}
  </>
);
