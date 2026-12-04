# Atlas

**32 skills para Claude Code e Codex: vídeo, identidade visual e design system, mídia com licença, conteúdo para redes, fotos de produto, documentos comerciais, sites, apps de celular e desktop, e migração sem parar.**

[Read in English](README.md) · [Changelog](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · MIT

## Instalar

Escolha **um** jeito (misturar duplica as skills):

```bash
# 1. Plugin do Claude Code (dentro do Claude Code)
/plugin marketplace add ricaguedes/atlas
/plugin install atlas@atlas-skills

# 2. Qualquer agente (Claude Code, Codex e outros), no terminal
npx skills add ricaguedes/atlas

# 3. Zip: baixe o atlas-vX.Y.Z.zip em Releases
#    (github.com/ricaguedes/atlas/releases), descompacte, entre na pasta e rode
bash instalar.sh                                                # Mac/Linux
powershell -ExecutionPolicy Bypass -File .\instalar.ps1         # Windows
```

Depois abra uma conversa **nova**. Comece pela skill `atlas`: em qualquer pedido de criar ou melhorar algo para um negócio ou cliente, ela encaminha para a skill certa. Sem programar nada: é só conversar.

## O que vem

| Família | Skills | O que fazem |
|---|---|---|
| **Base** (9) | `atlas` (portal), `estudio`, `identidade`, `design`, `acervo`, `migrar`, `professor`, `criar-skill`, `sabatina` | Encaminhamento; clientes, marcas e temporadas; logo, paleta e manual de marca; design system e tokens a partir da marca; banco de fotos, vídeos, músicas, efeitos e 3D com licença registrada; migrar o que funciona sem parar; aprender um assunto passo a passo; criar ou adicionar suas próprias skills, registradas no Atlas |
| **Vídeo** (10) | `video` (porta de entrada), `video-editar`, `video-roteiro`, `video-audio`, `video-motion`, `video-3d`, `video-ia`, `video-vfx`, `video-gameplay`, `video-revisao` | Reels, stories, shorts e anúncios, a partir de material gravado, gravação de jogo ou do zero, renderizados no HyperFrames (Remotion para personagens 3D e efeitos visuais) |
| **Sites e apps** (4) | `planejamento-projeto-web`, `web-escalar`, `app`, `programar` | Planejar e construir sites, lojas e sistemas; depois sair do Supabase/Vercel para servidor próprio sem parar; app de celular (Expo, lojas, OTA) e desktop (Electron); toda tarefa de código resolvida na fonte, sem remendo, com o menor diff e prova |
| **Negócio** (3) | `conteudo`, `documentos`, `fotos-produto` | Posts e carrosséis para redes; propostas, orçamentos, contratos e apresentações; fotos de produto limpas e padronizadas |
| **Criação** (6) | `criatividade`, `copy`, `roteiro-viral`, `roteiro`, `artes`, `thumbnail` | Design gráfico profissional (folder, flyer, cartão, banner, anúncio estático) com PDF pronto para gráfica; capas de vídeo que fazem clicar; ideias e conceitos de campanha fora do óbvio; textos que vendem (anúncio, página de vendas, e-mail) dentro da lei brasileira; roteiros virais de vídeo curto com ganchos e métricas; roteiros longos e falados (YouTube, VSL, institucional, aula, podcast) escritos para o ouvido |

```text
pedido ──> atlas (portal) ──> estudio (qual cliente? marca, temporada, preferências)
             │
             ├─ video ──> roteiro ──(você aprova)──> editar / motion / 3d / ia / vfx ──> audio ──> revisao ──> MP4 final
             │               └── acervo (banco com licença) · design (tema.ts)
             ├─ identidade (logo, paleta) ──> design (design system, tokens)
             ├─ planejamento-projeto-web ──> design system ──> plano ──> construir ──> web-escalar (fase 2)
             ├─ app (celular: Expo, lojas, OTA · desktop: Electron)
             ├─ conteudo · documentos · fotos-produto (usam a marca do cliente)
             ├─ migrar (todo "trocar X por Y sem parar")
             ├─ professor (aprender um assunto)
             ├─ criar-skill (criar ou adicionar suas próprias skills)
             └─ sabatina (testar um plano antes de fazer)
```

O assistente pergunta só o essencial, mostra o roteiro para você aprovar e só depois produz. Antes de gastar com IA paga, mostra o custo.

## Exemplos de pedidos

- `Faz um reels de 30 segundos para o lançamento do bolo de Natal da Padaria X`
- `Tenho uma pasta com vídeos da obra, corta os silêncios e monta um vídeo vertical com legenda`
- `Anima o logo da Padaria X com o texto "Fornada nova todo dia"`
- `Recorta a pessoa deste vídeo e coloca o título atrás dela`
- `Acha uma música livre para o reels`
- `Cria a identidade visual da Padaria X`
- `Quero criar uma loja virtual para a Padaria X`
- `Faz um app de celular da Padaria X e publica na Google Play`
- `Meu site no Supabase está caro, quero ir para um servidor próprio`
- `Escreve a legenda do post e um carrossel de 7 slides sobre o bolo novo`
- `Faz uma proposta comercial para o cliente` / `Deixa as fotos do produto com fundo branco`
- `Me ensina Remotion do zero`
- `Cria o cliente Padaria X` / `Temporada de Natal da Padaria X, de 15/11 a 26/12` / `Esquece a preferência de transição`

## Suas preferências ficam suas

O estúdio guarda seu jeito de trabalhar, a marca de cada cliente e as temporadas em arquivos de texto **fora** das skills:

- Mac/Linux: `~/.config/estudio` · Windows: `%USERPROFILE%\.config\estudio`
- Arquivos: `eu.md` (você), `clientes/<nome>/marca.md`, `preferencias.md`, `temporadas/`, `historico.md`.
- Precedência: pedido na tarefa > `DESIGN.md` do projeto > temporada > cliente > você > padrão das skills.
- Aprende só do que **você** disse, escolheu ou corrigiu, avisa em 1 linha o que gravou e esquece quando você pede ("esquece X").
- **Atualizar não apaga nada.** Os instaladores nunca tocam nessa pasta; skill de mesmo nome que não seja do Atlas, e a antiga `video-remotion`, são movidas (nunca apagadas) para `~/.config/estudio/backup-skills/`. Para apagar tudo que o assistente sabe, apague a pasta `estudio`.

## Opções de instalação

- O `instalar.sh` / `instalar.ps1` perguntam (s/N) se podem adicionar um bloco de 3 linhas, entre `<!-- atlas:inicio -->` e `<!-- atlas:fim -->`, em `~/.claude/CLAUDE.md` e `~/.codex/AGENTS.md`, mandando o assistente usar a skill `atlas`. Cria o arquivo se não existir, substitui o bloco se já existir, faz `.bak` antes e nunca mexe no resto. `--sim` aceita sem perguntar, `--nao` pula (PowerShell: `-Sim`, `-Nao`).
- Desinstalar: `bash desinstalar.sh` (Windows: `.\desinstalar.ps1`) remove as skills do Atlas (identificadas por um arquivo marcador) e esse bloco. Nunca toca em `~/.config/estudio`. Instalou pelo plugin ou pelo `npx skills`? Remova do mesmo jeito (`/plugin uninstall atlas@atlas-skills`, `npx skills remove`).

## Requisitos

- Claude Code ou Codex.
- Python 3.9+ (`python3`; no Windows `python` ou `py`). Pillow (fotos de produto) só quando usar: a skill mostra o comando de instalação.
- Node 22+: vídeo, sites e apps.
- ffmpeg: vídeo.
- Chrome, Edge ou Chromium: PDFs, carrosséis, prévias de logo e prints (`documentos`, `conteudo`, `identidade`, `design`).
- Voz e transcrição grátis no Mac: `brew install cmake espeak-ng`.
- Cada skill confere o que falta e mostra como instalar no Mac e no Windows.
- Desenvolvido e testado no macOS. O Windows é suportado no desenho (caminhos, `python`/`py`, instalador PowerShell), mas ainda não foi testado de ponta a ponta. Algumas rotas de VFX usam ferramentas só do macOS e têm alternativa multiplataforma.

## Chaves de API (opcionais)

Sem chave, tudo funciona pela rota grátis (com menos qualidade em alguns passos). Com chave, o assistente usa serviços pagos ou com limite e sempre mostra o custo antes. Nunca cole a chave no chat nem num arquivo do projeto; use variável de ambiente.

| Serviço | Variável | Para quê |
|---|---|---|
| Google AI Studio (Gemini) | `GEMINI_API_KEY` | Imagens e clipes por IA (Nano Banana, Veo), voz |
| ElevenLabs | `ELEVENLABS_API_KEY` | Vozes |
| fal | `FAL_KEY` | VFX pesado (alternativa ao Replicate) |
| Replicate | `REPLICATE_API_TOKEN` | VFX pesado |
| Pexels, Pixabay, Unsplash | `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `UNSPLASH_ACCESS_KEY` | Fotos e vídeos de banco |
| Freesound | `FREESOUND_API_KEY` | Efeitos sonoros |
| Sketchfab | `SKETCHFAB_API_TOKEN` | Modelos 3D |

As fontes abertas funcionam sem chave. Mac: `echo 'export GEMINI_API_KEY="cole-aqui"' >> ~/.zshrc`. Windows: `setx GEMINI_API_KEY "cole-aqui"`. Feche e abra o terminal e o assistente.

## Motores de vídeo e licenças

O vídeo é renderizado no [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0, sem limite de pessoas). Personagens 3D e efeitos visuais ainda usam o [Remotion](https://www.remotion.dev): grátis para pessoa física e empresa de até 3 pessoas; acima disso é preciso licença ([remotion.dev/license](https://www.remotion.dev/license)). O Atlas não copia código de terceiros; modelos e ferramentas são baixados na hora do uso, cada um com a sua licença (registrada no `licencas.md` do projeto).

## Contribuir

Achou um problema ou tem uma ideia? **Abra uma issue.** O assistente ajuda: `estudio.py propor "sua ideia"` só anota em `~/.config/estudio/propostas.md` (nada é enviado); depois você cola o texto numa issue nova. As regras para mudar skills (orçamentos de tamanho, estilo, fonte única) estão em [CONTRIBUTING.md](CONTRIBUTING.md); rode `python3 scripts/checar_pacote.py` antes de um pull request.

## Licença

[MIT](LICENSE) © 2026 ricaguedes
