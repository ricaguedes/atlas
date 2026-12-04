---
name: video-revisao
description: 'Etapa do pacote `video`. Revisa e entrega o vídeo renderizado: QA técnico (duração, resolução, loudness, tela preta, imagem congelada), agente crítico, correções e render final com entrega.md. Use antes de dizer que o vídeo está pronto. Gatilhos: revisar vídeo, QA, checar render, render final, entrega, review the video, final render.'
disable-model-invocation: true
---

# Vídeo — revisão e entrega

Etapa do pacote `video`. Pedido de vídeo completo? Siga a skill `video`. `<skills>` = pasta-mãe da pasta desta skill; `estudio.py` = `python3 <skills>/estudio/scripts/estudio.py`. Chamada direta: `estudio.py mostrar`, se ainda não rodou nesta conversa.

Entrada: mp4 renderizado e o projeto. Saída: `saidas/revisao/relatorio.md` (formato em `<skills>/video/references/contratos.md`), render final versionado, capa, versão sem legenda e `saidas/entrega.md`.

## Regras críticas

1. Nunca "pronto" sem relatório `aprovado` deste mesmo arquivo e sem `entrega.md`.
2. No máximo 3 passes de correção por conta própria (1º QA e QA do render final não contam; o `relatorio.md` diz "Correções usadas: N de 3"). Passou: pare e mostre o `relatorio.md` com o que falta.
3. Você não ouve: diga e reporte os números (loudness, pico, silêncios). Quadros, só em imagem parada.
4. Corrija na fonte (composição, shotlist, mix), nunca remendando o mp4 com ffmpeg. Renders nunca se sobrescrevem (`vNN`).
5. Defeito objetivo (preto, congelado, volume, duração): corrija sozinho. Gosto e dúvida de roteiro: pergunte.
6. Vale o pior veredito: script ou crítico reprovou = `corrigir` ("o script passou" não basta: o crítico vê gancho, texto cortado, personagem inconsistente).

Dependência: ffmpeg e ffprobe no PATH (mac `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg`) e python 3.9+. Scripts em `<skills>/video-revisao/scripts/`, todos com `--help`.

## Fluxo

1. **Render candidato** em prévia leve: `python3 <skills>/video-motion/scripts/montar_hf.py <projeto> --render previa --escala 0.5` (motor Remotion, `motor: remotion@…` no `projeto.md`: `npx remotion render Video ../saidas/preview_vNN.mp4 --scale=0.5 --crf=28` em `remotion/`; com `REMOTION_LICENSE_KEY`, `--is-production=false`).
2. **QA objetivo** (na pasta do projeto):
   `python3 <skills>/video-revisao/scripts/qa.py saidas/preview_vNN.mp4 --escala 0.5`
   Acha sozinho `shotlist.json`, `edl.json`, `palavras.json` e `brief.json`; mede o que está em `references/checagens.md` (limites e quem corrige), pega fala cortada no meio da palavra (energia da voz no fim de cada fala de `palavras.json`) e avisa mídia simulada. Gera em `saidas/revisao/` folha, stills, tiras de movimento e `relatorio.md`. Exit 0 = aprovado pelo script, 1 = corrigir.
3. **Olhe as imagens de verdade** (folha, stills e tiras; não pule): cada troca mostra o que o plano descreve? O movimento tem curva, ordem e direção certas? Depois o **agente crítico** com o prompt pronto `saidas/revisao/pNN_critico_prompt.md` (leia `references/critico.md` agora; papel do revisor: `<skills>/estudio/references/metodo.md` §Revisor). Salve a resposta em `saidas/revisao/critico_pNN.md` e registre:
   `python3 <skills>/video-revisao/scripts/qa.py <mesmo mp4> --passe N --reusar --critico saidas/revisao/critico_pNN.md`
4. **Corrigir** por causa (tabela em `checagens.md`), renderize e rode o QA com o que mudou:
   `qa.py <novo mp4> --corrigido "refiz o mix em -14 LUFS" --corrigido "plano p03 sem mídia"`
   `p02`, `p03`, `p04` = correções 1, 2 e 3; a 4ª o script recusa (exit 3).
5. **Prévia ao usuário**, só se ele quis acompanhar: `preview_vNN.mp4`, folha e o que já foi corrigido; espere. Ajuste pedido por ele zera a contagem de correções.
6. **Render final e entrega.**
   - Nome: `python3 <skills>/video-revisao/scripts/entrega.py --proximo-nome --nome <projeto> --formato reels`
   - Render: `montar_hf.py <projeto> --render final --saida <nome impresso>` (confere h264, yuv420p, aac e a duração). Remotion, em `remotion/`: `npx remotion render Video ../saidas/<nome> --codec=h264 --crf=18 --pixel-format=yuv420p --audio-codec=aac` (+ `--license-key=<REMOTION_LICENSE_KEY>` se existir).
   - `legenda: true`: versão sem legenda, o mesmo comando com `--sem-legenda` (grava `<nome>_sem-legenda.mp4`). Remotion: saída `_sem-legenda.mp4` e `--props='{"legenda":false}'` (PowerShell: JSON em arquivo, `--props=sem-legenda.json`).
   - QA no arquivo final (sem `--escala`; não conta como correção; retranscreve e compara com `palavras.json`; palavra a mais no fim, inventada sobre a música, não conta): tem que dar `aprovado`. QA de outro arquivo, o `entrega.py` recusa.
   - Capa: o segundo do quadro mais forte (gancho ou resultado) com texto principal e produto dentro do recorte 4:5 (contrato). O `entrega.py` grava `saidas/capa_vNN.png` (1080×1920) e `saidas/revisao/capa_vNN_recorte.png` (o que o grid mostra) e avisa detalhe fora do recorte; abra-o: texto cortado = outro `--capa-tempo`.
   - `python3 <skills>/video-revisao/scripts/entrega.py <arquivo final> --capa-tempo <s> --pendente "o que ficou pendente"`
     Recusa se `plano/ajustes.md` tiver pedido em aberto; gera `<final>.srt` de `audio/palavras.json`; avisa se falta `saidas/publicacao_vNN.md` (conteúdo: skill `video` §6). Depois da aprovação e com OK: `arquivar.py <projeto>`.
     Confere nome, h264, yuv420p, aac, o relatório deste arquivo e a versão sem legenda (duração e fundo fora da zona da legenda, em `references/checagens.md`); recusa se algo falhar e **sempre** com mídia simulada no shotlist ou nas pastas do projeto vistas pelo motor (`hf/`, `remotion/public/`) (`--forcar` não libera; troque pela real). Escreve `saidas/entrega.md` (arquivo, formato, medidas, revisão, capa, custo real, licenças, pendências) e, aprovada a entrega, registra no estúdio sozinho só a 1ª entrega aprovada do projeto (`estudio.py entregue`; sem o estúdio, só avisa): não repita, e grave `--candidata` antes de rodá-lo.
7. **Mensagem final**: a da skill `video` (seção Mensagem final), com o `entrega.md` como fonte e a frase de que o áudio foi medido, não ouvido.

## Armadilhas

- Sem `inicio_frame`/`duracao_frames` no shotlist, tempos de plano aproximados; o relatório não cruza fala com plano.
- Congelado em cartela parada: revelação nova (elemento que entra na palavra da fala, CTA depois do logo), nunca loop de respiração ou zoom contínuo; ou aceite com motivo escrito no relatório.
- `loudnorm` de 1 passada só aproxima; o mix final usa 2 passes (video-audio). Volume do `<Audio>` não normaliza.
- ffmpeg sem `drawtext`: folha sem rótulo de tempo; quadro n = (n-1) × intervalo do relatório.
- Prévia em escala diferente sem `--escala`: o QA acusa resolução errada.
