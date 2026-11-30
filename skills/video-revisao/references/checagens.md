# Checagens do qa.py e quem corrige

Leia ao interpretar o relatório ou ao decidir a correção (passo 4).

## Limites medidos

| checagem | erro (bloqueia) | aviso | como mede |
|---|---|---|---|
| resolução, fps | diferente do shotlist/brief (com `--escala`, esperado × escala) | - | ffprobe |
| duração | fora de ±2 quadros do shotlist com frames; sem frames, `duracao_ms` do `edl.json` (±2 quadros se o corte é o vídeo todo; ±15% se há outros planos); ±15% se só estimado ou só brief; menor que o fim da última fala | mais de 4 s depois da última fala | ffprobe + `edl.json` + `palavras.json` |
| codec | - | não h264, pixel format não yuv420p, áudio não aac (no final vira erro no `entrega.py`) | ffprobe |
| áudio ausente | sim, salvo `--sem-audio` ou brief sem voz e sem música | - | ffprobe |
| loudness integrado | fora de −14 ±1 LUFS; ou sem sinal | LRA acima de 14 LU | `ebur128` no arquivo final |
| pico | true peak acima de −1 dBTP | - | `ebur128 peak=true` |
| silêncio | 1,5 s ou mais abaixo de −50 dB | 1,0 a 1,5 s | `silencedetect` |
| fala em silêncio | mais de 50% de uma fala de `palavras.json` cai em silêncio | - | cruza `silencedetect` e palavras |
| fala fora do plano | fala começa fora do seu plano (±0,35 s) | - | cruza `palavras.json` e frames do shotlist |
| tela preta | 0,3 s ou mais no meio; mais de 0,6 s na borda | preto curto, ou até 0,6 s na borda (fade) | `blackdetect` (pix ≤ 0,10) |
| imagem congelada | 2,0 s ou mais | 1,0 a 2,0 s | `freezedetect` (−60 dB); preto sólido não conta de novo |
| palavra perdida (só no render final, ou com `--retranscrever`) | palavra de `palavras.json` ausente na transcrição do arquivo, a ±0,3 s de uma emenda do `edl.json` | ausente longe de emenda (nomes, marcas e palavras de até 2 letras não contam) | whisper da video-audio já instalado (`large-v3-turbo`, senão `small`; nunca instala); procura palavra parecida a até 1 s |
| mídia simulada | `entrega.py` recusa (nem `--forcar` libera) | `qa.py` avisa | `<arquivo>.json` (ou `<nome>.json`) com `"simulado": true` ao lado do `midia` de cada plano e de qualquer arquivo em `remotion/public/**` (segue os links) |

Todos os limites têm opção na linha de comando (`--lufs`, `--pico`, `--silencio-max`, `--congelado-max`…). Mude só com pedido do usuário ou do brief (ex.: −16 LUFS para YouTube), e anote no relatório.

## Pontos olhados (stills e tiras)

Stills: máximo de 40, 540 px de largura (960 em horizontal), nome `pNN_still_<segundos>_<motivo>.jpg`: o meio de cada problema achado, gancho (0; 0,5; 1,0; 1,5 s), 1 s antes do fim e último quadro, meio do último plano (CTA), cada emenda `checar`/`inseguro` do `edl.json` (0,1 s depois do corte; até 20, as `inseguro` primeiro) e logo após cada troca de plano. A folha tem até 24 quadros do vídeo todo.

Tiras de movimento, `pNN_tira_<segundos>_<motivo>.jpg`: 8 quadros seguidos em uma imagem (4 por linha), uma no 1º 1,5 s (`gancho`) e uma em cada transição `whip`/`fade`/`zoom` do shotlist (0,1 s antes até 0,5 s depois da emenda; até 12; sem shotlist, todas as trocas de cena detectadas). Mostram o que o still não mostra: curva, ordem e direção do movimento.

## Quem corrige

| defeito | causa provável | conserto (na fonte) |
|---|---|---|
| tela preta | plano sem mídia, `<Sequence>` fora do tempo, render falhou | composição Remotion e `midia` do plano (video-motion / video-editar) |
| congelado | imagem parada sem animação, vídeo que acabou antes do plano | revelação nova no plano (elemento ou texto que entra na fala) ou trocar a mídia; nunca loop de respiração (video-motion) |
| duração errada | `durationInFrames` ≠ soma dos planos | recalcular frames a partir de `palavras.json` (video-audio) e ajustar a composição |
| loudness ou pico | mix sem normalizar, volume do `<Audio>` alto | refazer `mix.wav` com loudnorm 2 passes e limitador (video-audio) |
| silêncio ou fala em silêncio | narração não entrou, offset errado, trilha ausente | `<Audio>` da narração e da trilha na composição; offset (video-audio) |
| fala fora do plano | frames do shotlist desatualizados | recalcular `inicio_frame`/`duracao_frames` (video-audio) |
| resolução ou fps | composição com outro tamanho | `width`, `height`, `fps` da composição = brief |
| plano diferente do shotlist (visto no still) | cena errada ou incompleta | refazer só aquele plano (video-3d / video-ia / video-motion) |
| emenda ruim (still `emenda-*`) ou palavra perdida junto da emenda | corte no meio de palavra ou de gesto | empurrar o corte para uma pausa ou mantê-lo no `edl.json` e renderizar de novo (video-editar) |
| movimento linear, travado ou dois elementos brigando (tira) | animação sem curva, entradas simultâneas | curva e sequência de entrada na composição (video-motion) |
| mídia simulada | clipe, imagem ou efeito de `--simular` | gerar de verdade e escolher de novo (video-ia / video-vfx) |

Se a causa é o roteiro (fala longa demais para o plano), volte à `video-roteiro`, ajuste, valide e peça novo OK ao usuário: mudança de roteiro não é correção automática.
