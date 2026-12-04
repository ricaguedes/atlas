# Detecção de momentos

Como o `momentos.py` acha candidatos e como deixar isso preciso para um jogo. A decisão final é sempre olhando as folhas e lendo a fala.

## Sinais e peso padrão

| sinal | como | peso | serve para |
|---|---|---|---|
| pico de áudio | RMS a cada 0,25 s; ≥ 9 dB acima da mediana móvel (±15 s) e acima de −40 dBFS | 1 (+0,1 por dB além de 9, até 2) | reação, grito, tiro, explosão; fraco em gameplay sem voz |
| troca de cena | `scene > 0,3` em resolução baixa | 0,3 (só reforço; sozinho não forma momento) | menu, morte, troca de câmera |
| eliminação, vitória, contador | OCR em regiões fixas do HUD (perfil do jogo), 2 quadros/s | 3, 6, 3 (+2 por eliminação extra no mesmo momento) | o segundo exato do evento |
| fala | palavras do perfil na transcrição da gravação | 2 | "não acredito", "clipa", nome do item |

Eventos a até 10 s um do outro (`--juntar`) formam um momento; a janela começa 4 s antes do 1º evento (`--antes`) e termina 2,5 s depois do último (`--depois`); 5–60 s.

## OCR no Mac

- Apple Vision pelo pacote `ocrmac` (MIT): ~64 ms por recorte no modo rápido, acentos certos. Tela cheia leva 5–300× mais: só recortes.
- Instalar num venv próprio (pip antigo falha ao compilar o pyobjc; atualize antes):
  `python3 -m venv ~/.cache/estudio/ocr-venv && ~/.cache/estudio/ocr-venv/bin/pip install -U pip && ~/.cache/estudio/ocr-venv/bin/pip install ocrmac`
  e rode o `momentos.py` com `~/.cache/estudio/ocr-venv/bin/python`. Sem `ocrmac`, o script avisa e segue com áudio, cena e fala.
- O modo rápido às vezes corta a última letra: as chaves casam por **prefixo**, sem acento e em maiúsculas.
- Windows e Linux: sem OCR por enquanto (áudio, cena e fala funcionam).

## Perfil de jogo

`assets/perfis/<jogo>.json`:
```
{ "nome": "<jogo>", "calibrar": "<estado da calibração>", "ocr_fps": 2,
  "regioes": [ { "nome": "<nome>", "x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0, "evento": "eliminacao | vitoria | contador | <outro>",
                 "tipo": "texto | contador", "chaves": ["<PREFIXO>"] } ],
  "falas": ["<expressão>"], "pesos": { "<evento>": 0 } }
```
- `x, y, w, h` em frações do quadro; `contador` lê só dígitos e dispara quando o número sobe.
- Idioma do HUD muda o texto: ponha as chaves nos idiomas que o usuário joga.
- **Calibrar** na 1ª gravação: `momentos.py <projeto> <gravação> --perfil <jogo> --calibrar <segundo com o aviso na tela>` grava `plano/gameplay/calibrar.png` com as regiões desenhadas. Ajuste até o aviso cair dentro com folga, rode um trecho com `--ocr` e confira se as eliminações conhecidas apareceram. Guarde o perfil calibrado em `~/.config/estudio/gameplay/<jogo>.json` (resolução e interface do usuário) e passe o caminho em `--perfil`.
- Jogo sem perfil: `generico` (áudio, cena e fala) e, se valer, crie o perfil do jogo do mesmo jeito.

## Limites

- Áudio: gameplay mudo ou trilha alta esconde a reação; separar voz e jogo antes ajuda (`separar.py` da `video-audio`, ou faixas separadas na gravação).
- OCR: HUD escondido, outra resolução ou proporção, interface reposicionada pelo jogador, idioma diferente das chaves.
- Momentos de história (conversa, susto sem som alto) só aparecem pela fala: transcreva a gravação.
- Gravação longa: 1 h leva alguns minutos sem OCR; com OCR, cerca de 0,1 s por quadro analisado (2 quadros/s × regiões). Teste num trecho e estime antes.
