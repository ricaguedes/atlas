# Reenquadrar 16:9 para 9:16 (opcional)

Leia só quando a fonte for horizontal e a entrega for Reels/Stories/Shorts/TikTok (1080×1920).

## Como funciona

Componente `assets/Reenquadro.tsx` (em `src/editar/`): o vídeo é escalado para a **altura** da composição (fonte 1728×1080 vira 3072×1920) e uma janela de 1080 px de largura desliza sobre ele, via `translate`, entre **pontos de foco**: `{frame, x}`, com `x` de 0 (esquerda) a 1 (direita) = centro do assunto e `frame` **local ao trecho** (0 = primeiro frame do trecho). Entre dois focos o movimento é `interpolate` com `Easing.inOut(Easing.cubic)`: câmera suave, sem solavanco. O deslocamento é limitado às bordas (nunca mostra faixa preta). Um foco só = recorte fixo. Sempre sem som (o som é do `mix.wav`).

Pelo EDL: acrescente ao trecho do `edl.json` `"focos": [{"frame": 0, "x": 0.3}, {"frame": 90, "x": 0.62}]` e rode `montar_edl.py --validar`. Refazer o `montar_edl.py` recomeça o arquivo e apaga os `focos`: acrescente-os por último. O `PlanoMaterial` usa o `Reenquadro` nos trechos com `focos`, assumindo fonte 16:9. Outra proporção ou uso fora do EDL:

```tsx
<Reenquadro src={staticFile("proxies/x.mp4")} trimBefore={120} fonteLargura={1728} fonteAltura={1080}
  focos={[{frame: 0, x: 0.3}, {frame: 90, x: 0.62}]} />
```

## Escolher os focos

1. Olhe a folha de contato do trecho (`folha_contato.py`) e anote onde está o assunto (rosto, produto, ponto da tela) em cada momento. Um foco por mudança de posição; não persiga micro-movimento (≥ 1 s entre focos).
2. Gravação de tela (tutorial): o assunto é onde o cursor atua; prefira recorte fixo por trecho e corte entre áreas em vez de pan longo.
3. Pessoa falando: centralize o rosto; se houver duas pessoas, um foco por quem fala (mude no corte, não em pan).
4. Detecção automática de rosto (MediaPipe) **não faz parte desta skill** e não foi testada. Se o usuário pedir, rode detecção a ~2 fps, suavize e gere a lista de `focos`.

## Cuidados

- O recorte joga fora ~65% da largura: texto pequeno de tela de computador pode ficar ilegível; confira o still em tamanho real. Se não ler, use a fonte inteira com fundo e faixas (`objectFit="contain"`) em vez de recortar.
- Legenda e elementos de marca ficam por cima, dentro da safe zone (`contratos.md`).
- Fonte vertical já pronta: não use isto.
