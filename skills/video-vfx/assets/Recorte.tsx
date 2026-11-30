// Recorte de pessoa (WebM com alpha do matte.py) em camadas: troca de fundo, texto atrás da pessoa, sticker com contorno.
// Todos recebem {plano, children}: children = o plano já renderizado (vídeo original). O recorte começa no frame 0 do plano
// (o matte.py corta o mesmo trecho do `midia#ini-fim`). Texto atrás: usa o TextBehind da video-motion (não recriado aqui).
import React from 'react';
import {AbsoluteFill, Img, staticFile, useVideoConfig} from 'remotion';
import {Video} from '@remotion/media';
import {StaggerText} from '../motion/texto';
import {TextBehind} from '../motion/efeitos';
import {TEMA} from '../tema';
import {useVfxObrigatorio, type PlanoVfx} from './vfx';

type Contorno = {cor?: string; largura?: number};
type Base = {plano: PlanoVfx; children: React.ReactNode};

const FILTRO = 'vfx-contorno';
/** Filtro SVG: engrossa o alfa (feMorphology) e pinta o contorno. Uniforme em todas as direções (melhor que drop-shadow empilhado). */
const FiltroContorno: React.FC<{cor: string; largura: number}> = ({cor, largura}) => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id={FILTRO} x="-10%" y="-10%" width="120%" height="120%">
      <feMorphology in="SourceAlpha" operator="dilate" radius={largura} result="grosso" />
      <feFlood floodColor={cor} result="cor" />
      <feComposite in="cor" in2="grosso" operator="in" result="borda" />
      <feMerge>
        <feMergeNode in="borda" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
  </svg>
);

/** A pessoa recortada (camada de cima). Sem contorno nem sombra = idêntica ao original, só que separada em camada. */
export const Pessoa: React.FC<{plano: PlanoVfx; contorno?: Contorno; sombra?: boolean}> = ({plano, contorno, sombra}) => {
  const rec = useVfxObrigatorio(plano.id, 'recorte', `python3 <skills>/video-vfx/scripts/matte.py <midia> --projeto . --plano ${plano.id}`);
  if (!rec) return null;
  const cor = contorno?.cor ?? TEMA.cores.texto;
  const filtros = [contorno ? `url(#${FILTRO})` : '', sombra ? `drop-shadow(0px 18px 28px ${TEMA.cores.contorno}99)` : ''].filter(Boolean).join(' ');
  return (
    <AbsoluteFill>
      {contorno ? <FiltroContorno cor={cor} largura={contorno.largura ?? 8} /> : null}
      <Video src={staticFile(rec.arquivo)} muted objectFit="cover" style={{width: '100%', height: '100%', filter: filtros || undefined}} />
    </AbsoluteFill>
  );
};

/** `recorte-pessoa`: separa a pessoa em camada (base de todos os outros). Opcional: contorno e sombra. */
export const RecortePessoa: React.FC<Base & {fundo?: React.ReactNode; contorno?: Contorno; sombra?: boolean}> = ({plano, children, fundo, contorno, sombra}) => (
  <AbsoluteFill>
    <AbsoluteFill>{fundo ?? children}</AbsoluteFill>
    <Pessoa plano={plano} contorno={contorno} sombra={sombra} />
  </AbsoluteFill>
);

/** `texto-atras`: texto entre o fundo e a pessoa. Texto = prop `texto` ou `plano.texto_tela` (a montagem deve pular o TextoTela deste plano).
 * `y` = altura do centro do texto (0 topo, 1 base; 0.30 = atrás da cabeça/ombros); `tamanho` bem maior que o título normal funciona melhor. */
export const TextoAtras: React.FC<Base & {texto?: string; tamanho?: number; cor?: string; inicio?: number; opacidade?: number; y?: number}> = ({
  plano, children, texto, tamanho = Math.round(TEMA.tipo.display * 1.4), cor = TEMA.cores.texto, inicio = 4, opacidade = 1, y = 0.3,
}) => {
  const {width, height} = useVideoConfig();
  return (
    <TextBehind fundo={children} frente={<Pessoa plano={plano} />}>
      <div style={{width: width * 0.9, opacity: opacidade, translate: `0px ${(y - 0.5) * height}px`}}>
        <StaggerText text={texto ?? plano.texto_tela ?? ''} start={inicio} size={tamanho} color={cor} />
      </div>
    </TextBehind>
  );
};

const FundoCamada: React.FC<{fundo?: string}> = ({fundo}) => {
  if (!fundo) return <AbsoluteFill style={{background: `linear-gradient(160deg, ${TEMA.cores.fundo}, ${TEMA.cores.marca})`}} />;
  if (/\.(mp4|webm|mov)$/i.test(fundo)) return <Video src={staticFile(fundo)} muted loop objectFit="cover" style={{width: '100%', height: '100%'}} />;
  if (/\.(png|jpe?g|webp)$/i.test(fundo)) return <Img src={staticFile(fundo)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  return <AbsoluteFill style={{background: fundo}} />; // cor ou gradiente CSS (use tokens do TEMA)
};

/** `troca-fundo`: a pessoa sobre outro fundo (imagem/vídeo em caminho do contrato, ou cor/gradiente CSS). O original não aparece. */
export const TrocaFundo: React.FC<Omit<Base, 'children'> & {children?: React.ReactNode; fundo?: string; contorno?: Contorno; sombra?: boolean}> = ({
  plano, fundo, contorno, sombra = true,
}) => (
  <AbsoluteFill>
    <FundoCamada fundo={fundo} />
    <Pessoa plano={plano} contorno={contorno} sombra={sombra} />
  </AbsoluteFill>
);

/** `sticker`: pessoa com contorno grosso e sombra sobre fundo chapado (cor do tema por padrão). */
export const Sticker: React.FC<Omit<Base, 'children'> & {children?: React.ReactNode; fundo?: string; cor?: string; largura?: number}> = ({
  plano, fundo = TEMA.cores.fundo, cor = TEMA.cores.texto, largura = 10,
}) => (
  <TrocaFundo plano={plano} fundo={fundo} contorno={{cor, largura}} sombra />
);
