---
name: video-revisao
description: 'Etapa do pacote `video`. Revisa e entrega o vídeo renderizado: QA técnico (duração, resolução, loudness, tela preta, imagem congelada), agente crítico, correções e render final com entrega.md. Use antes de dizer que o vídeo está pronto. Gatilhos: revisar vídeo, QA, checar render, render final, entrega, review the video, final render.'
---

# Vídeo — revisão e entrega

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Entrada: um mp4 renderizado e o projeto (`plano/shotlist.json`, `plano/edl.json`, `audio/palavras.json`, `plano/brief.json`, usados quando existem). Saída: `saidas/revisao/relatorio.md` (formato em `<skills>/video/references/contratos.md`), render final versionado, capa, versão sem legenda e `saidas/entrega.md`.

## Regras críticas

1. Nunca diga "pronto" sem relatório com veredito `aprovado` neste mesmo arquivo e sem `entrega.md`.
2. No máximo 3 passes de correção por conta própria (o 1º QA e o QA do render final não contam; o `relatorio.md` diz "Correções usadas: N de 3"). Passou disso, pare e mostre o `relatorio.md` ao usuário com o que falta.
3. Você não consegue ouvir: diga isso e reporte os números (loudness, pico, silêncios). Quadros também só são vistos em imagem parada.
4. Corrija na fonte (composição Remotion, shotlist, mix), nunca remendando o mp4 com ffmpeg. Renders nunca se sobrescrevem: `vNN`.
5. Defeito objetivo (preto, congelado, volume, duração): corrija sozinho. Gosto e dúvida de roteiro: pergunte ao usuário.
6. Vale o pior veredito: script reprovou ou o crítico reprovou = `corrigir`.

Dependência: ffmpeg e ffprobe no PATH (mac `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg`) e python 3.9+. Scripts em `<skills>/video-revisao/scripts/`, todos com `--help`.

## Fluxo

1. **Render candidato** (comandos e composição `Video`: contrato). Passes de correção em prévia leve: `npx remotion render Video ../saidas/preview_vNN.mp4 --scale=0.5 --crf=28` (com `REMOTION_LICENSE_KEY` no ambiente, some `--is-production=false`: prévia não é cobrada). Se a versão do Remotion mudou, confira os flags com `npx remotion render --help`.
2. **QA objetivo** (na pasta do projeto):
   `python3 <skills>/video-revisao/scripts/qa.py saidas/preview_vNN.mp4 --escala 0.5`
   Acha sozinho `shotlist.json`, `edl.json`, `palavras.json` e `brief.json` do projeto. Mede e confere o que está em `references/checagens.md` (limites e quem corrige cada defeito) e avisa se há mídia simulada. Gera, em `saidas/revisao/`, `pNN_folha.jpg`, `pNN_still_*.jpg` (inclusive em cada emenda `checar`/`inseguro` do `edl.json`), `pNN_tira_*.jpg` (tiras de movimento) e o `relatorio.md`. Exit 0 = aprovado pelo script, 1 = corrigir.
3. **Olhe as imagens de verdade** (abra a folha, os stills e as tiras; não pule). Compare com o shotlist: cada troca mostra o que o plano descreve? Nas tiras, o movimento tem curva, ordem e direção certas? Depois chame o **agente crítico** com o prompt pronto `saidas/revisao/pNN_critico_prompt.md` (leia `references/critico.md` agora; sem subagentes, a autoavaliação também está lá; papel do revisor: `<skills>/estudio/references/metodo.md` §Revisor). Salve a resposta dele em `saidas/revisao/critico_pNN.md` e registre:
   `python3 <skills>/video-revisao/scripts/qa.py <mesmo mp4> --passe N --reusar --critico saidas/revisao/critico_pNN.md`
4. **Corrigir.** Junte os problemas do script e do crítico, conserte por causa (tabela em `checagens.md`), renderize de novo e rode o QA outra vez com o que mudou:
   `qa.py <novo mp4> --corrigido "refiz o mix em -14 LUFS" --corrigido "plano p03 sem mídia"`
   Cada rodada é um passe (`p02`, `p03`, `p04` = correções 1, 2 e 3); o `relatorio.md` guarda todos, o mais novo primeiro. Uma 4ª correção o script recusa (exit 3).
5. **Prévia ao usuário**, só se ele quis acompanhar: mostre `preview_vNN.mp4`, a folha de contato e os problemas já corrigidos, e espere. Cada ajuste pedido por ele zera a contagem de correções automáticas.
6. **Render final e entrega.**
   - Nome: `python3 <skills>/video-revisao/scripts/entrega.py --proximo-nome --nome <projeto> --formato reels`
   - Render, em `remotion/`: `npx remotion render Video ../saidas/<nome impresso, sem a pasta> --codec=h264 --crf=18 --pixel-format=yuv420p --audio-codec=aac`, mais `--license-key=<valor de REMOTION_LICENSE_KEY>` se a variável existir.
   - Se `legenda: true`, a versão sem legenda, em `remotion/`: o mesmo comando com saída `../saidas/<nome sem .mp4>_sem-legenda.mp4` e `--props='{"legenda":false}'` (PowerShell: grave o JSON em `sem-legenda.json` e use `--props=sem-legenda.json`).
   - QA no arquivo final (sem `--escala`; não conta como correção). Ele também retranscreve o áudio e compara com `palavras.json`. Tem que dar `aprovado`.
   - Capa: nos stills, escolha o segundo do quadro mais forte (gancho ou resultado) cujo texto principal e produto caem dentro do recorte 4:5 (contrato). O `entrega.py` grava `saidas/capa_vNN.png` (1080×1920) e `saidas/revisao/capa_vNN_recorte.png` (o que o grid do perfil mostra) e avisa se há detalhe fora do recorte. Abra o recorte; texto cortado = outro `--capa-tempo`.
   - `python3 <skills>/video-revisao/scripts/entrega.py <arquivo final> --capa-tempo <s> --pendente "o que ficou pendente"`
     Confere nome, h264, yuv420p, aac, o relatório deste arquivo e a versão sem legenda; recusa se algo falhar e **sempre** se houver mídia simulada no shotlist ou em `remotion/public/**` (`--forcar` não libera). Escreve `saidas/entrega.md` (arquivo, formato, medidas, revisão, capa, custo real, licenças de `licencas.md`, pendências).
7. **Mensagem final**: a da skill `video` (seção Mensagem final), com o `entrega.md` como fonte e a frase de que o áudio foi medido, não ouvido.

## Armadilhas

- QA em arquivo que não é o final: o `entrega.py` recusa. Rode o `qa.py` de novo no render final.
- Sem `inicio_frame`/`duracao_frames` no shotlist os tempos dos planos são aproximados; o relatório não cruza fala com plano.
- Imagem congelada acusada em cartela parada: resolva com revelação nova (um elemento que entra na palavra da fala, o CTA depois do logo), nunca com loop de respiração ou zoom contínuo. Ou aceite com motivo escrito no relatório.
- `loudnorm` de 1 passada só aproxima o alvo; o mix final usa 2 passes (video-audio). Volume do `<Audio>` no Remotion não normaliza.
- ffmpeg sem `drawtext`: a folha sai sem rótulo de tempo; quadro n = (n-1) × intervalo do relatório.
- Aprovar porque "o script passou": o crítico olha o que o script não vê (gancho, texto cortado, personagem inconsistente).
- Prévia em escala diferente sem `--escala`: o QA acusa resolução errada.
- Mídia simulada (`"simulado": true` ao lado do arquivo) é placeholder de modo `--simular`: troque pela real antes de entregar.
