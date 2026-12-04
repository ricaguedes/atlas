---
name: video
description: 'Porta de entrada para qualquer vídeo e para cada etapa dele: reels, stories, shorts, TikTok, anúncio, vídeo de produto, motion design, animação 2D/3D com personagens, efeitos visuais, roteiro do vídeo, narração, trilha, legenda, cortar silêncios e "ahn", render e revisão; "edita esses vídeos", "tem uma pasta com vídeos". Chama as etapas video-* na ordem e aprende as preferências de cada usuário. Also: make a video, edit my footage, HyperFrames, Remotion.'
---

# Vídeo — porta de entrada

Você coordena; cada etapa é de uma sub-skill `video-*` (leia o `SKILL.md` dela ao chegar na etapa; ausente: avise e siga sem aquela parte). `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`.

## Regras de ouro (nenhuma preferência desliga)

1. **Primeiro organizar e planejar, depois fazer:** pasta do vídeo confirmada, cada arquivo identificado com o seu uso, roteiro aprovado. Só então produzir; daí em diante, autônomo até a entrega.
2. Montar e renderizar só pelo motor do projeto: HyperFrames (principal, `video-motion/scripts/montar_hf.py`) ou Remotion (secundário: 3D com personagens e vfx). ffmpeg só para analisar, proxy, extrair, mixar, medir e a voz editada.
3. Nunca apagar nem sobrescrever material bruto ou render anterior (versões `v01`, `v02`…).
4. "Pronto" só com a `video-revisao` aprovada e o `ffprobe` do arquivo final conferido; sem validar, diga.
5. Nunca edite a pasta de nenhuma skill. O que é do usuário e dos clientes fica no estúdio (`~/.config/estudio/`, skill `estudio`).
6. Chave de API só por variável de ambiente (`GEMINI_API_KEY`, `REPLICATE_API_TOKEN`, `FAL_KEY`, `ELEVENLABS_API_KEY`), nunca em arquivo do projeto nem no chat.

## Etapas (só esta skill as chama)

As etapas `video-*` não aparecem sozinhas para o assistente: abra o `SKILL.md` delas (`<skills>/video-<etapa>/SKILL.md`) quando o caminho chegar nelas. Pedido de **uma etapa só**, sem vídeo novo: vá direto à etapa, sem o brief inteiro.

| pedido de uma etapa | etapa |
|---|---|
| cortar silêncios e "ahn", legendar vídeo gravado, organizar pasta de mídia, reenquadrar 16:9 → 9:16 | `video-editar` |
| roteiro e lista de planos de um vídeo | `video-roteiro` |
| narração, voz, trilha, música por IA, efeitos sonoros, mixagem, transcrever fala | `video-audio` |
| mapa de animação, motion, transições, texto animado, render | `video-motion` |
| personagem 3D falando | `video-3d` |
| clipe ou imagem por IA (Google AI Studio) | `video-ia` |
| tirar fundo do vídeo, texto atrás da pessoa, rastrear, câmera lenta, profundidade | `video-vfx` |
| gameplay, gravação de jogo ou live: melhores momentos, rosto em cima e jogo embaixo | `video-gameplay` |
| revisar, render final, entrega | `video-revisao` |

## 0. Estúdio (sempre primeiro)

1ª vez neste computador (ou erro de ferramenta faltando): `python3 <skills>/video/scripts/preparar.py` mostra o que tem e o que falta, com o comando de cada item; instale um por vez, só com o OK do usuário (`--instalar <item>`), dizendo em 1 linha para que serve. `estudio.py mostrar` (se ainda não rodou nesta conversa): cliente ativo, marca, temporada e preferências, que são o padrão das perguntas e decisões. Pedido cita outro cliente: `estudio.py cliente usar <slug>` antes (novo: skill `estudio`). Projeto com `projeto.md`: retome da `etapa` registrada.

## 1. Pasta do vídeo e material (todo vídeo, qualquer caminho)

- Todo vídeo tem **uma pasta com o nome do vídeo** e todo o material dentro (gravações, fotos, logo, áudios, roteiro, referências). Pergunte qual é; com o caminho dado, **confirme listando** ("é esta, com 6 vídeos e 3 fotos?"). Sem pasta: crie `~/Videos/<nome-do-video>` (Windows `%USERPROFILE%\Videos\…`) e peça para colocar o material lá; arquivo solto mandado no chat é **copiado** para ela.
- Essa pasta é o projeto (`references/contratos.md`). Organize sempre, mesmo com poucos arquivos: `python3 <skills>/video-editar/scripts/organizar_midia.py <pasta>` (dry-run → OK → `--aplicar`).
- **Identifique cada arquivo:** veja ou assista (folha de contato; fala transcrita, `video-editar` fase A) e preencha no `_organizacao/inventario.md` as colunas **o que tem** e **uso no vídeo** (plano ou função: gancho, apoio, fundo, trilha, logo, referência, descartar). Várias tomadas da mesma fala: ★ na melhor (nada se apaga). Roteiro ou briefing do usuário na pasta: leia agora.
- **Peças aprovadas do cliente** (as que o `mostrar` lista: abertura, encerramento, logo animado, lower third, trilha, CTA): entram como material; copie para `marca/` as que o roteiro usar.
- Vídeo sem material (tudo gerado): a pasta existe igual; o material virá do `acervo`, da IA ou do código.

## 2. Entender o pedido e escolher o caminho

| pedido | caminho | sub-skills, em ordem |
|---|---|---|
| material gravado (vídeos/fotos) para editar | `editar` | video-editar (transcrever, 1º corte) → video-roteiro → **aprovação** → video-editar (fechar o corte) → (video-vfx) → video-audio (trilha, batidas, cronometrar) → video-motion (**mapa**) → video-editar (câmera, pessoa falando) → video-motion (itens e montagem) → video-audio (sfx dos eventos, mix) → video-revisao |
| gravação de jogo (gameplay, live) | `editar` | video-gameplay (momentos → **aprovação** → corte, layout) → video-editar (voz editada, legenda) → video-audio (trilha, cronometrar) → video-motion (**mapa**) → video-editar (câmera) → video-motion (montagem) → video-audio (sfx, mix) → video-revisao |
| animação gráfica, texto, produto, sem filmagem | `motion` | video-roteiro → **aprovação** → video-audio → video-motion (**mapa**, itens, montagem) → video-audio (sfx dos eventos, mix) → video-revisao |
| animação 3D com personagens, narração, história | `3d` | video-roteiro → **aprovação** → video-audio → video-3d e/ou video-ia → video-motion (montagem, títulos) → video-audio (mix) → video-revisao |
| efeito visual num vídeo existente (recortar pessoa, rastrear, objeto 3D…) | `vfx` | video-editar (transcrever, 1º corte) → video-roteiro → **aprovação** → video-editar (montar, se há fala gravada) → video-vfx → video-audio (trilha, batidas, cronometrar) → video-motion (**mapa**, itens, montagem) → video-audio (sfx dos eventos, mix) → video-revisao |

Misturas são normais (o `shotlist.json` dá a rota de cada plano); a video-motion sempre monta o vídeo final. Pastas, projeto de render, nomes e formatos: `references/contratos.md`, à risca.

## 3. Brief (uma rodada de perguntas)

Como perguntar: `<skills>/estudio/references/metodo.md` §Perguntar; pule o que o estúdio ou o pedido já respondem. Objetivo, plataforma/formato (padrão Reels 1080×1920), duração; público, CTA, tom; voz e música (se houver); orçamento para IA paga (`0` = só rota grátis); marca sem logo: nome em texto ou ícone simples?

Vídeo de referência do usuário: liste em `brief.referencia` e meça antes do roteiro com `python3 <skills>/video-editar/scripts/referencia.py <vídeo>... --projeto <projeto>`.
Grave `plano/brief.json` e `projeto.md` e crie logo o projeto: `python3 <skills>/video/scripts/criar_projeto.py <projeto> --modelo <caminho>` (HyperFrames; `3d` e `vfx` vão para o Remotion). O tema sai do design system do cliente; sem um aprovado, a skill `design` o cria em paralelo ao roteiro.

## 4. Roteiro → aprovação

Use a `video-roteiro`. **Usuário trouxe roteiro** (arquivo na pasta ou colado): parta dele e ajuste ao formato. **Não trouxe:** faça junto com ele (proponha, pergunte, refine). Cada plano cita o arquivo do inventário que usa ou a rota que vai gerá-lo. **O que falta** (plano sem arquivo nem rota que o gere): `plano/faltas.md` (o quê, quem providencia, até quando), mostrado junto; se o usuário vai gravar, mande os itens que valem de `<skills>/video-editar/references/gravacao.md`. Tema sem vídeo anterior aprovado: gere depois o still do tema (styleframes da `video-motion`). Numa mensagem só: tabela do roteiro, rota de cada plano, 1º corte (`editar` e `vfx`: prévia, o que já saiu e o que ficou marcado para ele decidir), still do tema (se gerou) e custo estimado (se houver gasto). **Espere o OK**; ajuste e mostre de novo até aprovar. Registre a aprovação em `decisoes:` do `projeto.md` (`- AAAA-MM-DD roteiro aprovado pelo usuário`): o render final recusa sem ela.

## 5. Produção (autônoma)

Siga a ordem do caminho; atualize `etapa` em `projeto.md` ao fim de cada etapa.
- **Mapa de animação** (`video-motion`): última aprovação antes de produzir. Uma linha por item (`mo01…`); o usuário aprova, ajusta ou risca por número. "Faz tudo sozinho": aprove você e liste o mapa na mensagem final.
- Falta mídia (foto, vídeo de apoio, música, sfx, ícone, fonte, textura): skill `acervo`, só licença comercial, registrada em `licencas.md`. Música com orçamento e chave Gemini: trilha original pela `video-audio` (Lyria).
- Sem chave para algo pago: alternativa grátis da sub-skill; diga no final o que a chave melhoraria.
- Quando parar e perguntar (gasto acima do estimado, leituras opostas do roteiro) e o registro em `projeto.md`: `metodo.md` §Decidir. Tarefa grande: `metodo.md` §Frentes e §Papéis.

## 6. Revisão e entrega

- A `video-revisao` faz QA, correções (até 3 passes), prévia se o usuário quiser acompanhar, render final, capa, `.srt` e `entrega.md`.
- **Pedido de ajuste** do usuário: uma linha por pedido em `plano/ajustes.md` com o tempo do vídeo (`- [ ] 0:12 — trocar a música (v01)`); ao resolver, `- [x] … resolvido em v02`. A entrega recusa ajuste em aberto e lista o que mudou na versão.
- **Pacote de publicação** `saidas/publicacao_vNN.md`: título, legenda do post e hashtags (regras da skill `conteudo`), capa e `.srt`; versões por plataforma ou duração só se o brief pedir.
- Peça nova aprovada (abertura, CTA animado, lower third): `estudio.py cliente peca <cliente> <arquivo> "<uso>"`, para os próximos vídeos.
- Entregue e aprovado: com OK, libere espaço com `python3 <skills>/video-revisao/scripts/arquivar.py <projeto>` (lista primeiro; `--aplicar` apaga só o que dá para refazer).

## 7. Aprender com o uso (sempre, na entrega)

Antes da mensagem final, grave com chaves `video.*` (ex.: `video.transicoes`, `video.voz`):
- pedido explícito ("sempre", "lembra", "nunca") ou correção → `estudio.py aprender <nível> <chave> <valor>` na hora;
- escolha desta entrega → `estudio.py aprender <nível> <chave> <valor> --candidata` (vira preferência na 2ª entrega igual).
Níveis, esquecer e propor melhoria: seção "Aprender" da skill `estudio`. O registro da entrega (`estudio.py entregue`) o `entrega.py` faz sozinho: grave as `--candidata` antes dele.

## Mensagem final

Caminho do arquivo, da versão sem legenda e da capa, duração e formato, o que foi usado (de `licencas.md`), custo real (`total_real`), o pendente e, só se algo foi gravado, 1 linha `Aprendi: … (diga "esquece <chave>" para desfazer).`

## Armadilhas

- Arquivos soltos do usuário: copie para a pasta do projeto, nunca mova.
- Projeto no Remotion (3D, vfx): grátis para pessoa física e empresa de até 3 pessoas; acima, licença (remotion.dev/license): avise uma vez. Com `REMOTION_LICENSE_KEY`, a `video-revisao` a passa no render final. O HyperFrames (Apache-2.0) não tem essa limitação.
