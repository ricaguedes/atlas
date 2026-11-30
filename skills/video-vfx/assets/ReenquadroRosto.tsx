// Reenquadro 16:9 -> 9:16 seguindo o rosto (reenquadrar.py). Mostra o vídeo de `plano.midia` (com #ini-fim) deslizando atrás da
// janela vertical pelo `centerX` por frame. Para plano `material` com EDL, use os `focos` do JSON no <Reenquadro> da video-editar.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, staticFile} from 'remotion';
import {Video} from '@remotion/media';
import {partesMidia, useVfxJson, type PlanoVfx} from './vfx';

type ReenqJson = {width: number; height: number; centerX: number[]};

export const ReenquadroRosto: React.FC<{plano: PlanoVfx; children?: React.ReactNode}> = ({plano, children}) => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const {dado: j} = useVfxJson<ReenqJson>(plano.id, 'reenquadro', `python3 <skills>/video-vfx/scripts/reenquadrar.py <midia> --projeto . --plano ${plano.id}`);
  if (!plano.midia) return <>{children}</>;
  if (!j) return null;
  const {arquivo, ini} = partesMidia(plano.midia);
  const larguraVideo = Math.round((height * j.width) / j.height);
  const centro = j.centerX[Math.min(frame, j.centerX.length - 1)];
  const dx = Math.min(Math.max(centro * larguraVideo - width / 2, 0), Math.max(larguraVideo - width, 0));
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <Video src={staticFile(arquivo)} muted trimBefore={Math.round(ini * fps)} objectFit="cover"
        style={{position: 'absolute', left: 0, top: 0, width: larguraVideo, height, translate: `${-dx}px 0px`}} />
    </AbsoluteFill>
  );
};
