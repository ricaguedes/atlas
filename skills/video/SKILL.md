---
name: video
description: 'Porta de entrada para qualquer vídeo: reels, stories, shorts, TikTok, anúncio, vídeo de produto ou lançamento, motion design, animação 2D/3D com personagens e narração, efeitos visuais, legenda no vídeo, "edita esses vídeos", "tem uma pasta com vídeos/fotos". Escolhe o caminho, chama as sub-skills video-* e se adapta às preferências de cada usuário. Use também para "make a video", "edit my footage", "animated explainer", Remotion.'
---

# Vídeo — porta de entrada

Você coordena. O trabalho de cada etapa está nas sub-skills `video-*`. `<skills>` é a pasta-mãe da pasta desta skill (onde ficam as irmãs `estudio`, `video-*`); `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Leia o `SKILL.md` da sub-skill quando chegar na etapa dela. Sub-skill ausente: avise e siga sem aquela parte.

## Regras de ouro (valem sempre, nenhuma preferência desliga)

1. Roteiro aprovado pelo usuário **antes** de produzir. Depois disso, o resto é autônomo até a entrega.
2. Editar só com Remotion. ffmpeg só para analisar, proxy, extrair, mixar e medir.
3. Nunca apagar nem sobrescrever material bruto ou render anterior. Versões `v01`, `v02`…
4. Antes de dizer "pronto": a `video-revisao` aprovou e o `ffprobe` do arquivo final confere. Se não deu para validar, diga isso.
5. Nunca edite a pasta de nenhuma skill. O que é do usuário e dos clientes dele fica no estúdio (`~/.config/estudio/`, via skill `estudio`).
6. Chave de API só por variável de ambiente (`GEMINI_API_KEY`, `REPLICATE_API_TOKEN`, `FAL_KEY`, `ELEVENLABS_API_KEY`). Nunca em arquivo do projeto nem no chat.

## 0. Estúdio: cliente, marca e preferências (sempre primeiro)

```bash
estudio.py mostrar          # se ainda não rodou nesta conversa
```

Mostra cliente ativo, marca, temporada em vigor e preferências (com a precedência). Se o pedido cita outro cliente, troque antes (`estudio.py cliente usar <slug>`; cliente novo: skill `estudio`). Use tudo como padrão das perguntas e decisões.
Se o projeto já tem `projeto.md`, leia e retome da `etapa` registrada.

## 1. Entender o pedido e escolher o caminho

| pedido | caminho | sub-skills, em ordem |
|---|---|---|
| tem material gravado (vídeos/fotos) para editar | `editar` | video-editar (organizar, assistir, transcrever, propor cortes) → video-roteiro → **aprovação** → video-editar (montar) → (video-vfx) → video-audio (trilha, batidas, cronometrar) → video-motion → video-audio (mix) → video-revisao |
| animação gráfica, texto, produto, sem filmagem | `motion` | video-roteiro → **aprovação** → video-audio → video-motion → video-audio (mix) → video-revisao |
| animação 3D com personagens, narração, história | `3d` | video-roteiro → **aprovação** → video-audio → video-3d e/ou video-ia → video-motion (montagem, títulos) → video-audio (mix) → video-revisao |
| efeito visual num vídeo existente (recortar pessoa, rastrear, objeto 3D…) | `vfx` | video-editar (organizar, transcrever, propor cortes) → video-roteiro → **aprovação** → video-editar (montar, se há fala gravada) → video-vfx → video-audio (trilha, batidas, cronometrar) → video-motion → video-audio (mix) → video-revisao |

Misturas são normais: o `shotlist.json` diz a rota de cada plano. A video-motion sempre monta a composição final `Video`.
Pasta do projeto, projeto Remotion, nomes e formatos de arquivo: `references/contratos.md`. Siga à risca; é o que permite uma etapa continuar a outra.

## 2. Brief (uma rodada de perguntas)

Como perguntar: `<skills>/estudio/references/metodo.md` §Perguntar. Pule o que o estúdio ou o pedido já respondem.
- objetivo, plataforma/formato (Reels 1080×1920 é o padrão), duração;
- público, CTA, tom;
- voz e música (só se houver narração/trilha);
- orçamento para IA paga: `0` = só rota grátis;
- marca sem logo: nome em texto ou ícone simples?

Usuário mandou vídeo de referência: liste em `brief.referencia` e meça com `python3 <skills>/video-editar/scripts/referencia.py <vídeo>... --projeto <projeto>` antes do roteiro.
Grave `plano/brief.json` e `projeto.md`, e logo em seguida crie o projeto Remotion: `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo <caminho>`. Tema: o `tema.ts` sai do design system do cliente (contrato); sem design system aprovado, a skill `design` o cria, em paralelo ao roteiro.

## 3. Roteiro → aprovação

Use a `video-roteiro`. Tema novo (sem vídeo anterior aprovado com ele): depois do roteiro, gere o still do tema (styleframes da `video-motion`). Mostre ao usuário, numa mensagem só: a tabela do roteiro, a rota de cada plano, os cortes propostos (caminhos `editar` e `vfx`), o still do tema (se gerou) e o custo estimado (se houver gasto). **Espere o OK.** Ajuste e mostre de novo até aprovar. Registre a aprovação em `projeto.md`.

## 4. Produção (autônoma)

Siga a ordem do caminho. Atualize `etapa` em `projeto.md` ao fim de cada etapa.
- Falta mídia (foto, vídeo de apoio, música, efeito sonoro, ícone, fonte, textura): skill `acervo`, só com licença comercial, registrada em `licencas.md`.
- Sem chave de API para algo pago: use a alternativa grátis da sub-skill e diga no final o que ficaria melhor com a chave.
- Quando parar e perguntar (gasto acima do estimado, leituras opostas do roteiro) e como registrar o resto em `projeto.md`: `metodo.md` §Decidir. Tarefa grande (subagentes, papéis): `metodo.md` §Frentes e §Papéis.

## 5. Revisão e entrega

A `video-revisao` roda o QA, corrige (até 3 passes), mostra a prévia quando o usuário quiser acompanhar, faz o render final, a capa e o `entrega.md`.

## 6. Aprender com o uso (sempre, na entrega)

Antes da mensagem final, reveja a conversa e grave com chaves `video.*` (ex.: `video.transicoes`, `video.voz`, `video.cta`):
- pedido explícito ("sempre", "lembra", "nunca") ou correção → `estudio.py aprender <nível> <chave> <valor>` na hora;
- escolha feita nesta entrega → `estudio.py aprender <nível> <chave> <valor> --candidata` (vira preferência na 2ª entrega igual).
Níveis, esquecer e propor melhoria: seção "Aprender" da skill `estudio`. Registre a entrega com `estudio.py entregue "video <formato> <caminho>"`.

## Mensagem final

Caminho do arquivo, da versão sem legenda e da capa, duração e formato, o que foi usado (de `licencas.md`), custo real (`total_real`), o que ficou pendente e, só se algo foi gravado, 1 linha `Aprendi: … (diga "esquece <chave>" para desfazer).`

## Armadilhas

- Usuário mandou arquivos soltos: copie para a pasta do projeto, nunca mova de outro lugar.
- Remotion é grátis para pessoa física e empresa de até 3 pessoas; acima disso precisa de licença (remotion.dev/license). Avise uma vez. Com a chave em `REMOTION_LICENSE_KEY`, a `video-revisao` a passa no render final.
