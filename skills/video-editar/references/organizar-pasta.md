# Organizar a pasta de material bruto

Antes de editar: pasta inventariada, nomes padronizados, conteúdo descrito (o roteiro cita arquivos pelo nome). Estrutura: `contratos.md` da skill `video`.

## Padrão de nome

`{tipo}_{NNN}_{orientacao}_{duracao}s_{slug}.{ext}`

Imagem sem duração (`imagem_007_horizontal_vitrine.jpg`), áudio sem orientação (`audio_002_95s_trilha.mp3`); fonte vai para `marca/` com o nome original; docs/outros: `docs/<slug>.pdf`.

- `NNN` por tipo, em ordem de data (metadado QuickTime/EXIF; sem ele, data do arquivo). Pasta já organizada continua do maior número; os antigos não mudam.
- `orientacao`: `vertical`, `horizontal`, `quadrado` (diferença até 2%), já considerando a rotação do celular. `slug`: nome original sem acento, minúsculo, até 40 caracteres. Colisão: sufixo `-2`. Nunca sobrescreve.

## Script (dry-run, aprovação, aplicar, desfazer)

```bash
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta>             # dry-run: nada é movido
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta> --aplicar   # executa o plano.csv aprovado
python3 <skills>/video-editar/scripts/organizar_midia.py <pasta> --desfazer  # reverte pelo log
```

1. Dry-run: mostre resumo, de/para e **duplicatas** (só sinalizadas, nada some); ajuste no `plano.csv` se pedir.
2. Pergunte: aplicar (recomendado) / ajustar antes / não organizar.
3. Só com o sim: `--aplicar`, que lê o `plano.csv` aprovado sem recalcular: arquivo novo exige novo dry-run.
4. Repetir o dry-run é seguro: o que está no lugar vira `manter` e as colunas "o que tem" e "uso no vídeo" do `inventario.md` ficam.
5. Logo, paleta e manual da marca em `brutos/imagem` ou `docs`: proponha mover para `marca/`, só com OK; anote no inventário (fora do log).

Ignora as pastas do contrato (`_organizacao/`, `hf/`, `remotion/`, `saidas/`, `proxies/`, `plano/`, `audio/`, `elenco/`, `gerado/`), `node_modules/` e o que começa com `.` (material do usuário com esses nomes: renomeie antes). Sem ffprobe, usa só extensão e data. No fim sinaliza HEVC/ProRes/VFR, que pedem proxy (`proxies.py`, fase B).

## Assistir o material (obrigatório antes do roteiro)

```bash
python3 <skills>/video-editar/scripts/folha_contato.py <projeto>/brutos/video          # um .jpg por clipe em _organizacao/folhas/
python3 <skills>/video-editar/scripts/folha_contato.py <clipe> --momento 4.5          # um quadro em tamanho real
```

Até 24 quadros por folha (clipe < 10 s: 1 por segundo), com o tempo de cada um impresso. **Olhe as imagens** e preencha "o que tem" (e "uso no vídeo": plano ou função) do `inventario.md` em uma linha: o que aparece, enquadramento, qualidade (luz, foco, tremido), melhores trechos em segundos, falas marcantes; marque o inutilizável. Imagens: abra direto. Clipe com fala: etapa A3 do `SKILL.md`.

Vários takes num arquivo (opcional):

```bash
python3 -m pip install "scenedetect[opencv-headless]"        # uma vez (Windows: py -m pip ...)
python3 <skills>/video-editar/scripts/cenas.py <clipe>       # _organizacao/cenas/<nome>/: CSV + 1 imagem por cena
```

`detect-adaptive` por padrão (câmera na mão); `--rapido` para cortes secos. Vídeo já editado vira dezenas de cenas de ~1,5 s: serve para localizar, não para cortar.

Muitos clipes: um agente por lote, cada um em `_organizacao/analise-lote-N.md`; o principal consolida o `inventario.md`. Mover/renomear: **um agente só**.
