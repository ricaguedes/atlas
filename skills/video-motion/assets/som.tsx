// Imagem reagindo ao áudio. Som em si (sfx, trilha, ducking, mix) é só da video-audio: aqui nenhum componente toca áudio.
import {staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {useWindowedAudioData, visualizeAudio} from '@remotion/media-utils';

/** Energia do grave (0–1) no frame atual: use em scale={1 + bass * 0.5}. `src` relativo a public/ (ex.: 'audio/mix.wav'). */
export const useBass = (src: string) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {audioData, dataOffsetInSeconds} = useWindowedAudioData({src: staticFile(src), frame, fps, windowInSeconds: 30});
  if (!audioData) return 0;
  const f = visualizeAudio({fps, frame, audioData, numberOfSamples: 128, optimizeFor: 'speed', dataOffsetInSeconds});
  const low = f.slice(0, 32);
  return low.reduce((a, b) => a + b, 0) / low.length;
};
