# Recorte de fundo (imagem parada), licenças e ferramentas

Leia quando o recorte falhar, ao escolher motor ou ao pensar em relight/upscale. Conferido em 30/11/2026. Licenças e motores de vídeo: `<skills>/video-vfx/references/licencas-apis.md` (fonte única).

## Motores (`recortar.py --motor`)

| motor | quando | custo | licença |
|---|---|---|---|
| `birefnet` (padrão) | objeto vazado e fino (grade, alça, renda); qualquer SO | ~4 a 18 s por foto no Mac | MIT; uso comercial livre com o aviso de licença |
| `apple` | mac, sem instalar nada; lote grande; produto maciço | ~0,6 s por foto; **preenche o vazio de objetos vazados** | API do sistema (macOS 14+) |
| API `fal-bria` (`fal_run.py` da video-vfx) | sem GPU, qualidade de estúdio | pago, `--simular` antes | Bria, comercial pelo serviço |

- **BiRefNet** usa o `BiRefNet_lite` via `matte.py` da `video-vfx`. Se errar em borda fina, use a API ou registre com `estudio.py propor`.
- **Bloqueados:** RMBG-2.0 e RMBG 1.4 (CC BY-NC; comercial só com contrato com a Bria), IC-Light V2 (não comercial). `recortar.py` sai com erro 4 (lista `video-vfx/scripts/licencas.json`).
- **rembg** (MIT): a licença dos pesos varia por modelo; confira antes de usar em produto de cliente. Não está no ambiente padrão.

## Receita que funciona

- `recortar.py` mantém o RGB do original, só troca o alpha, limpa a franja de cor do fundo antigo e fecha o que é quase 0 ou 1 (`--corte`).
- Grade, alça e renda: os furos precisam ficar transparentes; confira na folha com `--fundo "#ff00ff"`.
- Halo em fundo escuro ou colorido: `--erodir 1` e `--suavizar 0.8`.
- Resultado com 3% ou 98% de produto no quadro vira aviso de recorte suspeito.
- Reflexo em superfície espelhada entra no recorte: fotografe sobre superfície fosca ou recorte à mão.
- Produto escuro em fundo escuro, branco em fundo claro, vidro e porcelana: o modelo falha. Refaça a foto contrastando o fundo; não "conserte" com IA generativa.
- Recorte manual do usuário: o PNG com alpha serve (`recortar.py` reaproveita transparência).

## Sombra e luz sem IA

`padronizar.py` faz sombra `suave` (alpha borrado, 30% de preto) e `contato` (elipse sob a base). Relighting por IA (IC-Light: V1 OpenRAIL-M, V2 não comercial) muda a luz do produto real e fica fora do fluxo: luz diferente = refotografar.

## Ampliação

Peça a foto maior primeiro. Se não houver: `<skills>/video-vfx/scripts/upscale.py foto.png --fator 2` (Real-ESRGAN, BSD-3), que inventa textura em texto e logo: compare com o original. Sem IA: lanczos + nitidez leve (`ffx.py nitidez`).

## Instalar

Ambiente do recorte (torch, transformers, Pillow, numpy; ~3 GB): `python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar py` (Windows: `python`). Pesos do BiRefNet baixam na 1ª execução (~200 MB). Para `padronizar.py`, `contato.py`, `catalogo.py` e `organizar.py` basta `python3 -m pip install pillow`.
