#!/usr/bin/env node
// projeto3d.mjs — atualiza a cena 3D de um projeto Remotion criado por video/scripts/criar_projeto.py (--modelo 3d).
// O criador copia assets/video3d para remotion/src/video3d SEM sobrescrever; depois de editar a skill, use `atualizar`.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const AJUDA = `projeto3d.mjs atualizar [--projeto <raiz>]
  Sobrescreve remotion/src/video3d com a versão atual da skill (Plano3D, Camera, Cenario, rig...).
  Não toca em Root.tsx, tema, config nem nos dados: mídia e JSON entram por staticFile() via os links de remotion/public.
`;
const a = process.argv.slice(2);
if (a[0] !== 'atualizar') { console.log(AJUDA); process.exit(a[0] && a[0] !== '--help' && a[0] !== '-h' ? 2 : 0); }
const i = a.indexOf('--projeto');
const rem = path.join(path.resolve(i >= 0 ? a[i + 1] : '.'), 'remotion');
if (!fs.existsSync(rem)) { console.error(`erro: ${rem} não existe (crie o projeto com criar_projeto.py --modelo 3d)`); process.exit(1); }
const origem = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'assets', 'video3d');
fs.cpSync(origem, path.join(rem, 'src', 'video3d'), { recursive: true });
console.log('cena atualizada em remotion/src/video3d');
