// Tipos dos contratos (skills/video/references/contratos.md). Não inventar campo aqui.
export type Boca = 'morph' | 'mandibula' | 'nenhuma';

export type ElencoPersonagem = {
  id: string;
  modelo: string; // caminho relativo ao projeto, ex.: elenco/modelos/ana.glb (vai em public/ com o mesmo caminho)
  formato: 'glb' | 'vrm';
  animacoes: Record<string, string>; // ação do shotlist -> nome do clipe
  boca: Boca;
  boca_alvo?: string; // opcional: nome do morph ou do osso da boca (vale antes da busca automática)
  referencia?: string;
};
export type Elenco = { personagens: ElencoPersonagem[] };

export type PersonagemNoPlano = { id: string; acao: string; expressao?: string; posicao?: string };
export type Plano = {
  id: string;
  rota: string;
  falas: string[];
  inicio_frame: number | null;
  duracao_frames: number | null;
  duracao_s_estimada?: number;
  personagens: PersonagemNoPlano[];
  cenario?: string; // texto livre: casa por palavra-chave (negócio: padaria, escritório, loja de roupas, consultório; ou externo, casa; senão estúdio)
  transicao_saida?: string;
  camera: { enquadramento: 'close' | 'medio' | 'aberto'; movimento: 'parada' | 'dolly-in' | 'orbita' | 'pan' | string };
};
export type Shotlist = { fps: number; largura: number; altura: number; planos: Plano[] };

export type QuadroVisema = { frame: number; visema: string; peso?: number };
export type Visemas = { fps: number; conjunto: string; falas: { id: string; personagem: string; quadros: QuadroVisema[] }[] };

// Tokens de cor da marca (hex). Sempre vêm da marca do cliente, nunca fixos na cena.
// `destaque` é opcional: sem ele a cena deriva o acento da própria paleta (matiz da luz de recorte).
export type Marca = { fundo: string; fundo2: string; chao: string; luzChave: string; luzRecorte: string; destaque?: string };
export const MARCA_PADRAO: Marca = { fundo: '#cfe3ff', fundo2: '#f4f7ff', chao: '#e9eefc', luzChave: '#fff1e0', luzRecorte: '#9ec5ff' };

// Alturas do corpo (unidades da cena, pés em y=0) medidas nos ossos/caixa do modelo; a câmera compõe a partir delas.
export type Marcas = { topo: number; olhos: number; queixo: number; pescoco: number; ombros: number; larguraOmbros: number; larguraCabeca: number; larguraCorpo: number; quadril: number; pes: number };
export type PresetCenario = 'estudio' | 'ambiente-externo' | 'aconchegante' | 'interior'; // interior = sala vazia + objetos do segmento (segmentos.tsx)

export const ALTURA = 1.8; // todo personagem é normalizado para esta altura (unidades da cena)
