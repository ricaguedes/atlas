# Organizar a pasta de material bruto

Antes de editar, a pasta fica inventariada, com nomes padronizados e o conteúdo descrito. Assim o roteiro cita arquivos pelo nome e nada se perde. Estrutura final: ver `contratos.md` da skill `video`.

## Padrão de nome

`{tipo}_{NNN}_{orientacao}_{duracao}s_{slug}.{ext}`

| tipo | exemplo |
|---|---|
| vídeo | `video_003_vertical_12s_entrevista-cliente.mp4` |
| imagem | `imagem_007_horizontal_vitrine-loja.jpg` (sem duração) |
| áudio | `audio_002_95s_trilha-lancamento.mp3` (sem orientação) |
| fonte | vai para `marca/` com o nome original |
| docs/outros | `docs/contrato.pdf` (só o slug) |

- `NNN` por tipo, em ordem de data (metadado QuickTime/EXIF; sem ele, data do arquivo). Pasta já organizada continua do maior número; os antigos não mudam.
- `orientacao`: `vertical`, `horizontal`, `quadrado` (diferença até 2%), já considerando a rotação do celular. `slug`: nome original sem acento, minúsculo, até 40 caracteres. Colisão: sufixo `-2`. Nunca sobrescreve.

## Script (dry-run, aprovação, aplicar, desfazer)

```bash
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta>             # dry-run: nada é movido
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta> --aplicar   # executa o plano.csv aprovado
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta> --desfazer  # reverte pelo log
```

1. Rode o dry-run. Mostre ao usuário o resumo, a lista de/para e as **duplicatas** (só sinalizadas, nada some). Ele pode pedir ajuste no `plano.csv`.
2. Pergunte (opções): "Aplico essa organização? Sim, aplicar (recomendado) / Ajustar antes / Não organizar".
3. Só com o sim: `--aplicar`. `--aplicar` lê o `plano.csv` já aprovado (não recalcula): se entrar arquivo novo, rode o dry-run de novo antes.
4. Rodar o dry-run de novo é seguro: o que já está no lugar vira `manter` e a coluna "o que tem" do `inventario.md` é preservada.
5. Logo, paleta e manual da marca achados em `brutos/imagem` ou `docs`: proponha mover para `marca/` e mova só com OK; anote no inventário (fora do log).

O script ignora as pastas do contrato (`_organizacao/`, `remotion/`, `saidas/`, `proxies/`, `plano/`, `audio/`, `elenco/`, `gerado/`), `node_modules/` e o que começa com `.`: material do usuário numa pasta com esses nomes, renomeie antes. Sem ffprobe, avisa e usa só extensão e data. Ele sinaliza no fim quais vídeos são HEVC/ProRes/VFR: esses pedem proxy (`proxies.py`, na fase B).

## Assistir o material (obrigatório antes do roteiro)

```bash
python3 <skills>/video-editar/scripts/folha_contato.py <projeto>/brutos/video          # um .jpg por clipe em _organizacao/folhas/
python3 <skills>/video-editar/scripts/folha_contato.py <clipe> --momento 4.5          # um quadro em tamanho real
```

Até 24 quadros por folha (clipe < 10 s: 1 por segundo); o script imprime o tempo de cada quadro. **Olhe as imagens** e preencha a coluna "o que tem" do `inventario.md` com uma linha: o que aparece, enquadramento, qualidade (luz, foco, tremido), melhores trechos em segundos, falas marcantes. Marque o inutilizável ("desfocado, descartar"). Imagens: abra direto. Clipe com fala: transcreva (etapa A3 do `SKILL.md`).

Vídeo longo de celular (vários takes num arquivo)? Ache as cenas, opcional:

```bash
python3 -m pip install "scenedetect[opencv-headless]"        # uma vez (Windows: py -m pip ...)
python3 <skills>/video-editar/scripts/cenas.py <clipe>       # _organizacao/cenas/<nome>/: CSV + 1 imagem por cena
```

`detect-adaptive` por padrão (câmera na mão); `--rapido` para cortes secos de edição. Vídeo já editado vira dezenas de cenas de ~1,5 s: serve para localizar trechos, não para cortar.

Com muitos clipes: um agente por lote, cada um escrevendo `_organizacao/analise-lote-N.md`; o principal consolida o `inventario.md`. A organização em si (mover/renomear) é de **um agente só**.
