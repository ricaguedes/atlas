# Recorte de fundo (imagem parada), licenças e ferramentas

Leia quando o recorte falhar, ao escolher motor ou ao pensar em relight/upscale. Conferido em 30/11/2026. Licenças e motores de vídeo: `<skills>/video-vfx/references/licencas-apis.md` (fonte única; esta página só cobre o que muda para foto parada).

## Motores (`recortar.py --motor`)

| motor | quando | custo | licença |
|---|---|---|---|
| `birefnet` (padrão) | objeto/produto, vazado e fino (grade, alça, renda); qualquer SO com o ambiente do video-vfx | ~4 a 18 s por foto no Mac (carrega o modelo a cada foto); alpha em 1024 px esticado ao tamanho da foto | MIT (pesos e código); uso comercial livre com o aviso de licença |
| `apple` | mac sem instalar nada; lote grande; produto maciço (caixa, garrafa, caneca) | ~0,6 s por foto; **preenche o vazio de objetos vazados** (alça, grade, corrente de bicicleta) | API do sistema (macOS 14+) |
| API `fal-bria` (video-vfx `fal_run.py`) | sem GPU e qualidade de estúdio | pago, `--simular` antes | Bria, comercial pelo serviço |

- **BiRefNet** roda o modelo leve (`BiRefNet_lite`) carregado pelo `matte.py` da `video-vfx`. As variantes maiores (`BiRefNet`, `_HR`, `_matting`) também são MIT, mas esta skill não as seleciona: se o lite errar em borda fina, use a API ou registre a necessidade com `estudio.py propor`.
- **Bloqueados:** RMBG-2.0 (CC BY-NC; uso comercial só com contrato com a Bria), RMBG 1.4 (idem), IC-Light V2 (não comercial). `recortar.py` sai com erro 4 (lista `video-vfx/scripts/licencas.json`).
- **rembg** (pacote MIT) é alternativa de instalação simples, mas os pesos que ele baixa variam de licença por modelo: confira antes de usar em produto de cliente. Não está no ambiente padrão.

## Receita que funciona

- `recortar.py` mantém o RGB do original e só troca o alpha; limpa a franja de cor do fundo antigo na borda semitransparente (fundo uniforme) e fecha o que é quase 0 ou 1 (`--corte`).
- Grade, alça e renda: o modelo precisa deixar os furos transparentes. Confira na folha com `--fundo "#ff00ff"` (cor chapada revela fundo velho preso nos furos e halo claro).
- Fundo escuro ou colorido: halo claro/escuro na borda → `--erodir 1` e `--suavizar 0.8`.
- Resultado com 3% ou 98% de produto no quadro vira aviso de recorte suspeito.
- Reflexo do objeto no fundo (superfície espelhada) entra no recorte: fotografe sobre superfície fosca ou recorte à mão.
- Produto escuro em fundo escuro, branco em fundo claro, vidro e porcelana: o modelo falha. Refaça a foto contrastando o fundo. Não "conserte" com IA generativa.
- Pedido de recorte manual do usuário (ferramenta dele): use o PNG com alpha como recorte; `recortar.py` reaproveita imagem que já tem transparência.

## Sombra e luz sem IA

`padronizar.py` faz sombra projetada `suave` (cópia do alpha, borrada, 30% de preto) e `contato` (elipse sob a base). Relighting por IA (IC-Light) muda a luz do produto real: V1 é OpenRAIL-M (SD 1.5, baixa resolução) e V2 é não comercial; por isso não entra no fluxo. Luz diferente = refotografar.

## Ampliação

Foto pequena ampliada fica mole. Primeiro peça a foto original maior. Se não houver: `<skills>/video-vfx/scripts/upscale.py foto.png --fator 2` (Real-ESRGAN, BSD-3; pesos baixados 1x). Real-ESRGAN inventa textura em texto e logo: compare com o original. Sem IA: lanczos + nitidez leve (`ffx.py nitidez`).

## Instalar

Ambiente do recorte (torch, transformers, Pillow, numpy; ~3 GB, fora da skill): `python3 <skills>/video-vfx/scripts/vfx_doctor.py --instalar py` (mac e Windows; Windows: `python`). Pesos do BiRefNet baixam sozinhos na 1ª execução (~200 MB, cache do Hugging Face). Para só `padronizar.py`, `contato.py`, `catalogo.py` e `organizar.py` basta `python3 -m pip install pillow`.
