import React from 'react';
import {Composition} from 'remotion';
import {ComposicoesEditar} from './editar/Composicoes';
import {Video, calcularVideo} from './Video';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Video" component={Video} durationInFrames={30} fps={30} width={1080} height={1920} defaultProps={{legenda: true}} calculateMetadata={calcularVideo} />
    <ComposicoesEditar />
  </>
);
