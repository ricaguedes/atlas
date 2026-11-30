# Reenquadrar 16:9 para 9:16 (opcional)

Só para fonte horizontal com entrega 1080×1920.

## Como funciona

`assets/Reenquadro.tsx` (em `src/editar/`): o vídeo é escalado para a **altura** da composição (1728×1080 vira 3072×1920) e uma janela de 1080 px desliza (`translate`) entre **focos** `{frame, x}`: `x` de 0 (esquerda) a 1 (direita) = centro do assunto; `frame` **local ao trecho** (0 = 1º frame). Entre focos, `interpolate` com `Easing.inOut(Easing.cubic)`; deslocamento limitado às bordas (sem faixa preta). Um foco só = recorte fixo. Sempre mudo.

Pelo EDL: acrescente ao trecho `"focos": [{"frame": 0, "x": 0.3}, {"frame": 90, "x": 0.62}]` e rode `montar_edl.py --validar`. Refazer o `montar_edl.py` apaga os `focos`: acrescente-os por último. O `PlanoMaterial` usa o `Reenquadro` nos trechos com `focos`, assumindo 16:9. Outra proporção ou fora do EDL:

```tsx
<Reenquadro src={staticFile("proxies/x.mp4")} trimBefore={120} fonteLargura={1728} fonteAltura={1080}
  focos={[{frame: 0, x: 0.3}, {frame: 90, x: 0.62}]} />
```

## Escolher os focos

1. Pela folha de contato do trecho, anote onde está o assunto. Um foco por mudança de posição, ≥ 1 s entre focos (não persiga micro-movimento).
2. Gravação de tela: recorte fixo por trecho onde o cursor atua e corte entre áreas, em vez de pan longo.
3. Pessoa falando: rosto no centro; duas pessoas, um foco por quem fala (mude no corte, não em pan).
4. Detecção automática de rosto (MediaPipe) **não faz parte desta skill** e não foi testada; se pedirem: detecção a ~2 fps, suavizada, vira a lista de `focos`.

## Cuidados

- O recorte joga fora ~65% da largura: texto pequeno de tela pode ficar ilegível (confira o still em tamanho real); se não ler, fonte inteira com faixas (`objectFit="contain"`).
- Legenda e marca por cima, dentro da zona segura (`contratos.md`).
