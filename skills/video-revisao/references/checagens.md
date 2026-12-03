# Checagens do qa.py e quem corrige

Leia ao interpretar o relatório e no passo 4.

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
| palavra perdida (só no render final, ou com `--retranscrever`) | palavra de `palavras.json` ausente na transcrição do arquivo, a ±0,3 s de uma emenda do `edl.json` (palavra a mais na transcrição, como "tchau" inventado sobre a música, não conta) | ausente longe de emenda (nomes, marcas e palavras de até 2 letras não contam) | whisper da video-audio já instalado (`large-v3-turbo`, senão `small`; nunca instala); procura palavra parecida a até 1 s |
| fala cortada | a voz da fala termina alta (último trecho antes do 1º silêncio acima de −35 dBFS e a menos de 10 dB do corpo da fala) | sem voz isolada (só o mix): "não medido", nunca ok | voz isolada da `fonte` do `palavras.json` (senão `narracao.wav`/`voz_editada.wav`; mix só de reserva): 1º silêncio de 40 ms abaixo de −45 dBFS entre −100 e +200 ms do fim da fala; calibrado em TTS real (fim natural fica 15–29 dB abaixo) |
| fundo da versão sem legenda (`entrega.py`) | duração ou codec diferente da final; fundo diferente (média acima de 2 níveis de 255, 1 quadro por segundo, cinza) no topo (y < 11%) ou na base (y > 80%), fora da zona da legenda; ffmpeg que não leu os quadros = erro | - | compara `<final>_sem-legenda.mp4` com a final; a faixa escura atrás da legenda cobre a base; ruído de codificação medido ≤ 0,4 |
| mídia simulada | `entrega.py` recusa (nem `--forcar` libera) | `qa.py` avisa | `<arquivo>.json` (ou `<nome>.json`) com `"simulado": true` ao lado do `midia` de cada plano e de qualquer arquivo nas pastas do projeto (`hf/`, `remotion/public/**`) (segue os links) |

Todo limite tem opção (`--lufs`, `--pico`, `--silencio-max`, `--congelado-max`…); mude só com pedido do usuário ou do brief (ex.: −16 LUFS para YouTube) e anote no relatório.

## Pontos olhados (stills e tiras)

Stills (até 40, 540 px de largura, 960 em horizontal), `pNN_still_<segundos>_<motivo>.jpg`: meio de cada problema, gancho (0; 0,5; 1,0; 1,5 s), 1 s antes do fim e último quadro, meio do último plano (CTA), cada emenda `checar`/`inseguro` (0,1 s depois do corte; até 20, `inseguro` primeiro) e logo após cada troca de plano. Folha: até 24 quadros do vídeo todo.

Tiras `pNN_tira_<segundos>_<motivo>.jpg`: 8 quadros seguidos (4 por linha), uma no 1º 1,5 s (`gancho`) e uma em cada transição `whip`/`fade`/`zoom` (0,1 s antes a 0,5 s depois; até 12; sem shotlist, trocas de cena detectadas). Mostram curva, ordem e direção do movimento.

## Quem corrige

| defeito | causa provável | conserto (na fonte) |
|---|---|---|
| tela preta | plano sem mídia, `<Sequence>` fora do tempo, render falhou | montagem do motor (`montar_hf.py` / composição Remotion) e `midia` do plano (video-motion / video-editar) |
| congelado | imagem parada sem animação, vídeo que acabou antes do plano | revelação nova no plano (elemento ou texto que entra na fala) ou trocar a mídia; nunca loop de respiração (video-motion) |
| duração errada | `durationInFrames` ≠ soma dos planos | recalcular frames a partir de `palavras.json` (video-audio) e ajustar a composição |
| loudness ou pico | mix sem normalizar, volume do `<Audio>` alto | refazer `mix.wav` com loudnorm 2 passes e limitador (video-audio) |
| fala cortada | composição de vozes cortou no tempo do alinhamento (o whisper marca o fim cedo) | `compor_voz.py` (bordas pelo som) ou refazer o corte da fala (video-audio) |
| fundo diferente sem legenda | elemento visual (véu, faixa, scrim) preso à variável de legenda | só o texto depende da legenda (video-motion) |
| silêncio ou fala em silêncio | narração não entrou, offset errado, trilha ausente | `<Audio>` da narração e da trilha na composição; offset (video-audio) |
| fala fora do plano | frames do shotlist desatualizados | recalcular `inicio_frame`/`duracao_frames` (video-audio) |
| resolução ou fps | composição com outro tamanho | `width`, `height`, `fps` da composição = brief |
| plano diferente do shotlist (visto no still) | cena errada ou incompleta | refazer só aquele plano (video-3d / video-ia / video-motion) |
| emenda ruim (still `emenda-*`) ou palavra perdida junto da emenda | corte no meio de palavra ou de gesto | empurrar o corte para uma pausa ou mantê-lo no `edl.json` e renderizar de novo (video-editar) |
| movimento linear, travado ou dois elementos brigando (tira) | animação sem curva, entradas simultâneas | curva e sequência de entrada na composição (video-motion) |
| mídia simulada | clipe, imagem ou efeito de `--simular` | gerar de verdade e escolher de novo (video-ia / video-vfx) |

Causa no roteiro (fala longa demais para o plano): volte à `video-roteiro`, valide e peça novo OK; mudança de roteiro não é correção automática.
