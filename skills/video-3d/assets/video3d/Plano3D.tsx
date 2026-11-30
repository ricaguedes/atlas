import React, { useMemo } from 'react';
import { ThreeCanvas } from '@remotion/three';
import { useVideoConfig } from 'remotion';
import * as THREE from 'three';
import { CameraCfg, useCamera } from './Camera';
import { Cenario, escolherPreset } from './Cenario';
import { Personagem } from './Personagem';
import { extensaoAcao, lerPersonagem } from './rig';
import { Elenco, MARCA_PADRAO, Marca, Plano, QuadroVisema, Visemas } from './tipos';

const X: Record<string, number> = { esquerda: -0.6, direita: 0.6, centro: 0 };

type Dados = { plano: Plano; elenco: Elenco; visemas: Visemas; marca: Marca; largura: number; altura: number; duracao: number; inicio: number; handheld: number };

const Cena: React.FC<Dados> = ({ plano, elenco, visemas, marca, largura, altura, duracao, inicio, handheld }) => {
  const { fps } = useVideoConfig();
  const n = plano.personagens.length;
  const itens = plano.personagens.map((p, i) => {
    const el = elenco.personagens.find((x) => x.id === p.id);
    if (!el) throw new Error(`personagem "${p.id}" do plano ${plano.id} não está em elenco/elenco.json`);
    const x = 0; // posição real (espaçamento pela largura dos corpos) é definida abaixo
    const quadros: QuadroVisema[] = visemas.falas.filter((f) => f.personagem === p.id).flatMap((f) => f.quadros).sort((a, b) => a.frame - b.frame);
    return { p, el, x, quadros, rig: lerPersonagem(el, `${plano.id}-${i}`) };
  });
  // dois ou mais personagens: espaçamento pela largura real dos corpos; esquerda/direita define a ordem
  const ordem = itens.map((it, i) => ({ it, i, k: X[it.p.posicao ?? ''] ?? (i - (n - 1) / 2) * 0.1 })).sort((a, b) => a.k - b.k);
  const larg = (it: (typeof itens)[number]) => Math.max(it.rig.marcas.larguraCorpo, it.rig.marcas.larguraCabeca, 0.5);
  let cursor = 0;
  ordem.forEach(({ it }, j) => { if (j > 0) cursor += (larg(ordem[j - 1].it) + larg(it)) / 2 * 0.8 + 0.25; it.x = cursor; });
  const med = n > 1 ? (ordem[0].it.x + ordem[n - 1].it.x) / 2 : 0;
  itens.forEach((it) => { it.x -= med; });
  // extremidades (mãos, cotovelos) ao longo da ação: a câmera não corta o gesto
  const ext = useMemo(() => itens.map((it) => extensaoAcao(it.rig, it.p.acao, duracao, fps)), [plano.id, duracao, fps]); // eslint-disable-line react-hooks/exhaustive-deps
  const hh = (plano.camera as { handheld?: number }).handheld ?? handheld;
  const cfg: CameraCfg = useMemo(() => ({
    enquadramento: plano.camera.enquadramento, movimento: plano.camera.movimento, aspecto: largura / altura, fps, handheld: hh, seed: plano.id,
    personagens: itens.map((it, i) => ({ x: it.x, acao: it.p.acao, marcas: it.rig.marcas, extensao: ext[i], posicao: it.p.posicao })),
  }), [plano.id, largura, altura, fps, hh, ext]); // eslint-disable-line react-hooks/exhaustive-deps
  const r = useCamera(cfg, duracao);
  const xs = itens.map((i) => i.x), foco = r.cx;
  return (
    <>
      <Cenario marca={marca} preset={escolherPreset(plano.cenario)} xs={xs} foco={foco} seed={plano.cenario ?? 'estudio'} />
      {itens.map(({ p, x, quadros, rig }, i) => (
        // sobre-o-ombro: o segundo fica de costas para a câmera, de frente para o foco; o foco vira levemente para ele
        <Personagem key={p.id} rig={rig} acao={p.acao} expressao={p.expressao} posicao={[x, 0, 0]} giroY={r.ots ? (i === 0 ? r.lado * 0.4 : -r.lado * 1.15) : n > 1 ? -x * 0.3 : Math.sign(r.desloc) * 0.2}
          quadros={quadros} inicioFrame={inicio} olharPara={r.pos} duracao={duracao} seed={p.id} />
      ))}
    </>
  );
};

export type Plano3DProps = {
  plano: Plano; elenco: Elenco; visemas: Visemas; marca?: Marca; largura: number; altura: number;
  handheld?: number; // câmera na mão: 0 = tripé, 1 = bem presente (padrão 0,6)
  duracao?: number; // frames que o plano fica na tela; padrão: a duração da <Sequence> pai (duracao_frames + T da transição)
};

/** Plano `rota: "codigo"` do shotlist: canvas + cenário + câmera + personagens.
 * Coloque dentro de `<Sequence from={plano.inicio_frame} durationInFrames={duracao_frames + T} premountFor={30}>`: o frame local
 * vem da Sequence, o frame absoluto dos visemas é `inicio_frame + frame`. Pode durar além de duracao_frames (T da transição): a animação continua. Não toca áudio. */
export const Plano3D: React.FC<Plano3DProps> = ({ plano, elenco, visemas, marca = MARCA_PADRAO, largura, altura, handheld = 0.6, duracao }) => {
  const cfg = useVideoConfig();
  const inicio = plano.inicio_frame ?? 0, dur = duracao ?? cfg.durationInFrames;
  return (
    <ThreeCanvas width={largura} height={altura} style={{ position: 'absolute', top: 0, left: 0 }} shadows="soft"
      camera={{ fov: 40, near: 0.05, far: 120, position: [0, 1.5, 4] }} gl={{ antialias: true, preserveDrawingBuffer: true }} onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 0.68; }}>
      <Cena plano={plano} elenco={elenco} visemas={visemas} marca={marca} largura={largura} altura={altura} duracao={dur} inicio={inicio} handheld={handheld} />
    </ThreeCanvas>
  );
};
