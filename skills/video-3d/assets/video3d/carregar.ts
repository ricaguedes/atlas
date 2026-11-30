import { staticFile } from 'remotion';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as clonarSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { VRM, VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { ALTURA } from './tipos';

export type Modelo = {
  raiz: THREE.Group; // já normalizado: pés em y=0, centro em x/z=0, altura = ALTURA
  clipes: THREE.AnimationClip[];
  vrm: VRM | null;
  ossos: { cabeca?: THREE.Object3D; pescoco?: THREE.Object3D; mandibula?: THREE.Object3D };
  alturaCabeca: number; // y do centro da cabeça (unidades da cena), para enquadrar
  tamCabeca: number; // altura aproximada da cabeça
};

const bytes = new Map<string, Promise<ArrayBuffer>>(); // 1 download por arquivo
const lidos = new Map<string, Promise<any>>(); // GLB: 1 parse por arquivo (instâncias clonam)

const baixar = (url: string) => {
  if (!bytes.has(url)) bytes.set(url, fetch(url).then((r) => { if (!r.ok) throw new Error(`modelo ${url}: HTTP ${r.status}`); return r.arrayBuffer(); }));
  return bytes.get(url)!;
};
const parse = (loader: GLTFLoader, buf: ArrayBuffer) => new Promise<any>((ok, err) => loader.parse(buf.slice(0), '', ok, err));

const acha = (raiz: THREE.Object3D, re: RegExp) => {
  let r: THREE.Object3D | undefined;
  raiz.traverse((o) => { if (!r && re.test(o.name)) r = o; });
  return r;
};

const achaNome = (raiz: THREE.Object3D, nome: string) => raiz.getObjectByName(nome) ?? acha(raiz, new RegExp(`^${nome.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`, 'i'));

function normalizar(conteudo: THREE.Object3D, centro: THREE.Object3D | undefined): Modelo['raiz'] {
  const raiz = new THREE.Group();
  raiz.add(conteudo);
  raiz.updateMatrixWorld(true);
  const caixa = new THREE.Box3().setFromObject(conteudo, true);
  const tam = caixa.getSize(new THREE.Vector3());
  const k = ALTURA / (tam.y || 1);
  conteudo.scale.multiplyScalar(k);
  // centra no osso da cabeça (a caixa seria enganada por acessórios soltos, como um braço gigante); sem osso, centro da caixa
  const c = centro ? centro.getWorldPosition(new THREE.Vector3()) : caixa.getCenter(new THREE.Vector3());
  conteudo.position.set(-c.x * k, -caixa.min.y * k, -c.z * k);
  conteudo.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
  return raiz;
}

export async function carregarModelo(arquivo: string, formato: 'glb' | 'vrm', bocaAlvo?: string): Promise<Modelo> {
  const url = staticFile(arquivo);
  const loader = new GLTFLoader();
  let vrm: VRM | null = null, conteudo: THREE.Object3D, clipes: THREE.AnimationClip[];
  if (formato === 'vrm') {
    loader.register((p) => new VRMLoaderPlugin(p));
    const gltf = await parse(loader, await baixar(url)); // VRM: uma instância por uso (a VRM é dona da cena)
    vrm = gltf.userData.vrm as VRM;
    VRMUtils.rotateVRM0(vrm);
    conteudo = vrm.scene; clipes = gltf.animations || [];
  } else {
    if (!lidos.has(url)) lidos.set(url, baixar(url).then((b) => parse(loader, b)));
    const gltf = await lidos.get(url)!;
    conteudo = clonarSkinned(gltf.scene); clipes = gltf.animations;
  }
  const ossos = vrm
    ? { cabeca: vrm.humanoid.getNormalizedBoneNode('head') ?? undefined, pescoco: vrm.humanoid.getNormalizedBoneNode('neck') ?? undefined }
    : { cabeca: acha(conteudo, /(^|[^a-z])head($|[^a-z_])/i) ?? acha(conteudo, /head/i), pescoco: acha(conteudo, /neck/i), mandibula: (bocaAlvo ? achaNome(conteudo, bocaAlvo) : undefined) ?? acha(conteudo, /jaw|mandib|chin/i) };
  const raiz = normalizar(conteudo, ossos.cabeca);
  raiz.updateMatrixWorld(true);
  // o osso da cabeça fica na base dela: centro = meio entre o osso e o topo do modelo
  const yOsso = ossos.cabeca ? ossos.cabeca.getWorldPosition(new THREE.Vector3()).y : ALTURA * 0.88;
  const tamCabeca = Math.max(0.15, ALTURA - yOsso);
  return { raiz, clipes, vrm, ossos, alturaCabeca: yOsso + tamCabeca / 2, tamCabeca };
}

type Slot = { p: Promise<void>; v?: Modelo; e?: unknown };
const slots = new Map<string, Slot>();

/** Leitura compatível com Suspense: lança a promessa enquanto carrega. O <ThreeCanvas> do Remotion segura o render
 * (delayRender) durante o Suspense, então o 1º frame só sai com o modelo pronto. `chave` separa instâncias e precisa ser estável entre tentativas (use plano.id; useId muda a cada retry do Suspense e recarrega para sempre). */
export function lerModelo(arquivo: string, formato: 'glb' | 'vrm', chave: string, bocaAlvo?: string): Modelo {
  const k = `${arquivo}#${chave}`;
  let s = slots.get(k);
  if (!s) {
    const novo: Slot = { p: Promise.resolve() };
    novo.p = carregarModelo(arquivo, formato, bocaAlvo).then((v) => { novo.v = v; }, (e) => { novo.e = e; });
    slots.set(k, (s = novo));
  }
  if (s.e) throw s.e;
  if (!s.v) throw s.p;
  return s.v;
}
