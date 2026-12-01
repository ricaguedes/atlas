// Composição final `Video` (contratos.md): monta o shotlist inteiro. Lê os JSON do contrato, escolhe o componente de cada plano pela rota,
// liga os planos com a regra de transição (plano de saída dura duracao_frames + T; o seguinte começa no seu inicio_frame),
// desenha os itens de plano/mapa.json por cima dos planos (src/motion/mapa.tsx), toca SÓ audio/mix.wav e põe a legenda (palavras.json)
// por cima, menos durante a cartela final e as ênfases do mapa. Em src/Video.tsx.
import React, {useMemo} from 'react';
import {AbsoluteFill, Freeze, Sequence, staticFile, useVideoConfig, type CalculateMetadataFunction} from 'remotion';
import {Audio, Video as Clipe} from '@remotion/media';
import {carregarEdl, duracaoEmFrames, type Edl} from './editar/edl';
import {PlanoMaterial} from './editar/PlanoMaterial';
import {Plano3D} from './video3d/Plano3D';
import {marcaDeTema} from './video3d/util3d';
import * as VFX from './vfx';
import {TEMA} from './tema';
import {CtaFinal} from './motion/cta';
import {existe, lerJson, duracaoTotal, temporizar, type Batidas, type PlanoT, type Shotlist} from './motion/contrato';
import {Cenas} from './motion/transicoes';
import {Legenda, captionsDePalavras, type PalavrasJson} from './motion/legenda';
import {Finishing} from './motion/efeitos';
import {TextoTela} from './motion/texto';
import {PLANOS} from './motion/planos';
import {ItensMapa, semLegenda, type Mapa} from './motion/mapa';

const EDL = 'plano/edl.json';
const MARCA_3D = TEMA.cena3d ?? marcaDeTema(TEMA.cores); // cena 3D nas cores do tema; `cena3d` só para paleta própria

type Elenco = React.ComponentProps<typeof Plano3D>['elenco'];
type Visemas = React.ComponentProps<typeof Plano3D>['visemas'];

export type Dados = {
  shotlist: Shotlist;
  palavras: PalavrasJson | null;
  visemas: Visemas | null;
  elenco: Elenco | null;
  edl: Edl | null;
  batidas: Batidas | null;
  mix: boolean; // audio/mix.wav existe
  cube: string | null; // LUT da marca (TEMA.look.lut)
  mapa?: Mapa | null; // plano/mapa.json (animações aprovadas); ausente = Video sem itens de mapa
};
export type VideoProps = {legenda: boolean; dados?: Dados};

export const calcularVideo: CalculateMetadataFunction<VideoProps> = async ({props}) => {
  const shotlist = await lerJson<Shotlist>('plano/shotlist.json');
  // só pede o que o shotlist usa: sem plano `material` o EDL, sem plano `codigo` o elenco e os visemas (nada de 404 no log)
  const usa = (rota: string, midiaEdl = false) => !shotlist || shotlist.planos.some((p) => p.rota === rota && (!midiaEdl || (p.midia ?? EDL) === EDL));
  const [palavras, visemas, elenco, batidas, mix, temEdl, mapa] = await Promise.all([
    lerJson<PalavrasJson>('audio/palavras.json'),
    usa('codigo') ? lerJson<Visemas>('audio/visemas.json') : null,
    usa('codigo') ? lerJson<Elenco>('elenco/elenco.json') : null,
    lerJson<Batidas>('audio/batidas.json'),
    existe('audio/mix.wav'),
    usa('material', true) ? existe(EDL) : false,
    lerJson<Mapa>('plano/mapa.json'),
  ]);
  const edl = temEdl ? await carregarEdl() : null;
  const lista: Shotlist | null = shotlist ?? (edl ? {fps: edl.fps, largura: edl.largura, altura: edl.altura, planos: [{id: 'p01', rota: 'material', midia: EDL}]} : null);
  if (!lista) throw new Error('Video: falta plano/shotlist.json (ou plano/edl.json). Rode o video-roteiro antes da montagem.');
  const cubeRes = TEMA.look.lut ? await fetch(staticFile(TEMA.look.lut)) : null;
  const dados: Dados = {shotlist: lista, palavras, visemas, elenco, edl, batidas, mix, cube: cubeRes?.ok ? await cubeRes.text() : null, mapa};
  const planos = temporizar(lista, edl ? duracaoEmFrames(edl) : null);
  return {durationInFrames: duracaoTotal(planos), fps: lista.fps, width: lista.largura, height: lista.altura, props: {...props, dados}};
};

// 'texto-atras' → TextoAtras; 'track:logo' → Track (o alvo depois de ':' é lido pelo próprio componente).
const pascal = (nome: string) => nome.split(':')[0].split('-').map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join('');

/** Cartela final: último plano `motion` com texto_tela e sem componente próprio em planos.tsx. */
const ehCartela = (plano: PlanoT['plano'], ultimo: boolean): plano is PlanoT['plano'] & {texto_tela: string} =>
  ultimo && plano.rota === 'motion' && !!plano.texto_tela && !PLANOS[plano.id];

/** Plano `ia`: clipe gerado, mudo. `midia` pode levar #inicio-fim em segundos. */
const PlanoIA: React.FC<{midia: string}> = ({midia}) => {
  const {fps} = useVideoConfig();
  const [arquivo, faixa] = midia.split('#');
  const inicio = faixa ? Math.round(parseFloat(faixa.split('-')[0]) * fps) : 0;
  return <Clipe src={staticFile(arquivo)} trimBefore={inicio} muted loop objectFit="cover" style={{width: '100%', height: '100%'}} />;
};

/** Plano `motion`: componente registrado em planos.tsx pelo id, ou o padrão (fundo da marca + texto_tela; no último plano, a cartela CtaFinal).
 * Look da marca em volta, se ativo. */
const PlanoMotion: React.FC<{p: PlanoT; d: Dados; ultimo: boolean; loop: React.ReactNode}> = ({p, d, ultimo, loop}) => {
  const {plano} = p;
  const saida = p.saida === 'corte' && !ultimo;
  const Custom = PLANOS[plano.id];
  const conteudo = Custom ? (
    <Custom plano={plano} duracao={p.dur} atraso={p.entradaT} saida={saida} />
  ) : ehCartela(plano, ultimo) ? (
    <CtaFinal texto={plano.texto_tela} loop={loop} />
  ) : plano.texto_tela ? (
    <TextoTela texto={plano.texto_tela} duracao={p.dur} atraso={p.entradaT} saida={saida} />
  ) : null;
  const base = <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo}}>{conteudo}</AbsoluteFill>;
  return TEMA.look.ativo ? <Finishing cube={d.cube}>{base}</Finishing> : base;
};

/** Um plano completo: rota → componente, efeitos vfx por nome (src/vfx), texto_tela sobre mídia. */
const PlanoCompleto: React.FC<{p: PlanoT; d: Dados; ultimo: boolean; loop: React.ReactNode}> = ({p, d, ultimo, loop}) => {
  const {plano} = p;
  const {largura, altura} = d.shotlist;
  let base: React.ReactNode = null;
  if (plano.rota === 'material') {
    base = <PlanoMaterial plano={{id: plano.id, midia: plano.midia ?? EDL, duracao_frames: p.dur}} edl={d.edl} />;
  } else if (plano.rota === 'codigo') {
    if (!d.elenco || !d.visemas) throw new Error(`Video: plano ${plano.id} (codigo) precisa de elenco/elenco.json e audio/visemas.json`);
    base = <Plano3D plano={plano as unknown as React.ComponentProps<typeof Plano3D>['plano']} elenco={d.elenco} visemas={d.visemas} marca={MARCA_3D} largura={largura} altura={altura} duracao={p.dur + p.T} />;
  } else if (plano.rota === 'ia') {
    if (!plano.midia) throw new Error(`Video: plano ${plano.id} (ia) sem midia no shotlist`);
    base = <PlanoIA midia={plano.midia} />;
  } else if (plano.rota === 'motion') {
    base = <PlanoMotion p={p} d={d} ultimo={ultimo} loop={loop} />;
  } else {
    throw new Error(`Video: rota desconhecida "${plano.rota}" no plano ${plano.id}`);
  }
  const lib = VFX as unknown as Record<string, React.ComponentType<{plano: typeof plano; children: React.ReactNode}> | undefined>;
  for (const nome of plano.vfx ?? []) {
    const C = lib[pascal(nome)];
    if (!C) throw new Error(`Video: vfx "${nome}" do plano ${plano.id} sem componente em src/vfx (esperado: ${pascal(nome)})`);
    base = <C plano={plano}>{base}</C>;
  }
  return (
    <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo}}>
      {base}
      {plano.rota !== 'motion' && plano.texto_tela && !(plano.vfx ?? []).includes('texto-atras') ? (
        <TextoTela texto={plano.texto_tela} duracao={p.dur} atraso={p.entradaT} saida={p.saida === 'corte' && !ultimo} sobreMidia />
      ) : null}
    </AbsoluteFill>
  );
};

export const Video: React.FC<VideoProps> = ({legenda = true, dados}) => {
  const captions = useMemo(() => {
    const fora = semLegenda(dados?.mapa ?? null);
    return (dados?.palavras ? captionsDePalavras(dados.palavras) : []).filter((c) => !fora.some(([a, b]) => c.startMs >= a && c.startMs < b));
  }, [dados]);
  if (!dados) return null;
  const planos = temporizar(dados.shotlist, dados.edl ? duracaoEmFrames(dados.edl) : null);
  const n = planos.length;
  const fimLegenda = n && ehCartela(planos[n - 1].plano, true) ? planos[n - 1].inicio : Infinity; // a cartela já traz o CTA em texto
  const loop =
    n > 1 ? (
      <Freeze frame={0}>
        <PlanoCompleto p={planos[0]} d={dados} ultimo={false} loop={null} />
      </Freeze>
    ) : null;
  return (
    <AbsoluteFill style={{backgroundColor: TEMA.cores.fundo}}>
      <Cenas cenas={planos.map((p, i) => ({duracao_frames: p.dur, saida: p.saida, children: <PlanoCompleto p={p} d={dados} ultimo={i === n - 1} loop={loop} />}))} />
      {dados.mapa?.itens?.length ? <ItensMapa mapa={dados.mapa} palavras={dados.palavras} /> : null}
      {legenda && captions.length && fimLegenda > 0 ? (
        <Sequence layout="none" durationInFrames={fimLegenda}>
          <Legenda captions={captions} origem="composicao" />
        </Sequence>
      ) : null}
      {dados.mix ? <Audio src={staticFile('audio/mix.wav')} /> : null}
    </AbsoluteFill>
  );
};
