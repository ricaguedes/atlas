// TEMA: única fonte da marca no projeto (src/tema.ts). Cores, fontes, logo e perfil vêm do design (tokens.py --tema-ts); à mão, só `nome`, `tipo`, `legenda` e `look`.
// Componente nenhum tem cor, fonte, tamanho ou margem escritos: tudo sai daqui. Zona segura: números do contrato (contratos.md).
import {loadFont as loadTitulo} from '@remotion/google-fonts/Inter';
import type {PerfilNome} from './motion/motion';

// Troque a fonte pela da marca (@remotion/google-fonts/<Nome> ou @remotion/fonts com arquivo em marca/). loadFont no topo do módulo.
const titulo = loadTitulo('normal', {weights: ['500', '700', '800'], subsets: ['latin']});

export const TEMA = {
  cores: {
    fundo: '#12151a', // fundo escuro neutro
    texto: '#ffffff',
    textoSobreMarca: '#12151a',
    marca: '#d9b25e', // cor da marca (barras, sublinhados)
    destaque: '#ffd24a', // palavra ativa / CTA / dado-chave (uso mínimo: 10%)
    contorno: '#000000', // contorno de legenda, sombras e scrim
  },
  fontes: {titulo: titulo.fontFamily, corpo: titulo.fontFamily},
  /** Nome da marca. Sem `logo`, a cartela final (`CtaFinal`) mostra este nome em texto. */
  nome: '' as string,
  /** Logo em arquivo (caminho do contrato, ex.: 'marca/logo.png'). null = a cartela usa `nome`. */
  logo: null as string | null,
  /** Logo vetorial (path em viewBox 0 0 200 200) só para <LogoReveal>, quando o cliente tem um. */
  logoPath: 'M100 15 L120 75 L185 75 L132 112 L152 175 L100 138 L48 175 L68 112 L15 75 L80 75 Z',
  /** Personalidade de movimento da marca (texto_tela, CtaFinal): impacto | luxo | divertido. Vale o vídeo todo. */
  perfil: 'impacto' as PerfilNome,
  /** Grade de espaçamento em px (1080 de largura). Margens, folgas e tamanhos em múltiplos dela: `g(n)`. */
  grade: 8,
  /** Escala tipográfica em px (1080×1920; os componentes escalam pela largura). Título ≥ 84, apoio ≥ 44, legenda 56–72. */
  tipo: {display: 120, titulo: 104, subtitulo: 72, apoio: 48, rotulo: 40, legenda: 72},
  legenda: {peso: 800, contornoPx: 10, maiusculas: true},
  /** Look da marca, opcional. `ativo: false` = sem pós-processamento. `lut` = .cube em marca/ (ex.: 'marca/look.cube'). Grão/vinheta/brilho 0 = desligado. */
  look: {ativo: false, lut: null as string | null, grao: 0.12, vinheta: 0.3, brilho: 0.3},
  /** Só rota `codigo` (3D): cores da cena. null = derivadas de `cores` (`marcaDeTema`); preencha só para uma paleta própria. Campos: fundo, fundo2, chao, luzChave, luzRecorte, destaque?. */
  cena3d: null as null | {fundo: string; fundo2: string; chao: string; luzChave: string; luzRecorte: string; destaque?: string},
} as const;

/** Múltiplo da grade de 8 px. */
export const g = (n: number) => n * TEMA.grade;

/** Zona segura do contrato: em 1080×1920, x 60–940 e y 220–1500 (a base é da interface da plataforma). Outros formatos: mesma proporção. */
export const zonaSegura = (w: number, h: number) => {
  const x0 = Math.round((60 / 1080) * w);
  const x1 = Math.round((940 / 1080) * w);
  const y0 = Math.round((220 / 1920) * h);
  const y1 = Math.round((1500 / 1920) * h);
  return {x0, x1, y0, y1, largura: x1 - x0, altura: y1 - y0};
};
