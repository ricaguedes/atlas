# Elenco: de onde vêm os personagens (conferido em 2026-11-30)

Toda fonte vai em `licencas.md` na raiz do projeto, uma linha por arquivo (o `elenco.mjs` grava). Ready Player Me foi desligado em jan/2026: não use.

## Baixa sozinho (`elenco.mjs catalogo`)

| fonte | formato | licença | serve para |
|---|---|---|---|
| `robot-expressive` | GLB 0,45 MB | CC0 | testar o pipeline: 14 clipes (Idle, Wave, Walking, Dance, Yes, No, ThumbsUp…), morphs Angry/Surprised/Sad. **Sem boca**: fala por pulso na cabeça (`boca: mandibula`/`nenhuma`) |
| `vrm-twist` | VRM1 10 MB | VRM Public License 1.0 (pixiv), uso comercial permitido, sem crédito | humanoide com visemas aa/ih/ou/ee/oh, piscar, expressões. Melhor para provar lip sync |
| `seed-san` | VRM1 10 MB | VRM Public License 1.0 (VirtualCast), uso comercial permitido, **crédito obrigatório** | humanoide com acessório grande (braço mecânico) |

URLs são `raw.githubusercontent.com` e `threejs.org/examples`, estáveis. VRM não traz clipes (a cena usa pose procedural).

## Banco de modelos: só pelo `acervo`

Sketchfab (token do usuário; CC0 ou CC BY, com crédito) e Poly Haven (CC0): `python3 <skills>/acervo/scripts/acervo.py baixar 3d <fonte>:<id> --elenco --como <id> --projeto <pasta>` grava em `elenco/modelos/<id>/` e a linha em `licencas.md`; depois `node <skills>/video-3d/scripts/elenco.mjs registrar <arquivo principal impresso> --id <id> --projeto <pasta>` (sem `--licenca`). O `elenco.mjs` não baixa de banco.

## Não baixa sozinho (passo humano único, depois fica em cache no projeto)

- **Quaternius** (CC0; personagens, animais, monstros, kits): página `quaternius.com/packs/<pack>.html`; o botão leva a uma pasta do Google Drive ou ao itch.io, que pedem clique. Os rigs são humanoides com clipes em glTF, boca só em textura (use `boca: mandibula`/`nenhuma`). "Universal Animation Library 1/2" (120+ clipes) está no itch.io, versão grátis ou paga.
- **Kenney** (CC0): `opengameart.org/sites/default/files/kenney_animated-characters-1.zip` baixa direto, mas vem em **FBX** (modelo + idle/run/jump separados) e blocado. Converta para GLB antes (importar e exportar no Blender; FBX2glTF não foi testado aqui).
- **Mixamo** (gratuito com login Adobe; uso comercial liberado, proibido redistribuir os arquivos nem treinar IA): o usuário baixa FBX/GLB manualmente. Rig `mixamorig`. O `elenco.mjs registrar` aceita o arquivo depois.
- **Poly Pizza** (CC0; cenário e props): baixe no navegador e `registrar`.
- **VRoid Studio / VRoid Hub**: criar personagem anime; confira `commercialUsage` no VRM (`elenco.mjs inspecionar` mostra).

## Escolha

| precisa de | use |
|---|---|
| boca mexendo de verdade, estilo anime | VRM (vogais) |
| clipes de corpo variados | GLB com clipes (Quaternius, Mixamo) + `boca: mandibula` |
| estilo cartoon 3D com boca morph | GLB com morphs `viseme_*` ou ARKit `jawOpen` (Avaturn, VRoid exportado, MPFB) |
| pessoa realista | rota `ia` (video-ia), não 3D de código |

Visemas por `viseme_aa`/`viseme_PP` (conjunto Oculus) usam o `peso` direto. Modelo só com `jawOpen` usa a abertura. Com 5 vogais VRM usa o mapa de `visemas.ts`. Boca com nome fora do padrão: `elenco.mjs registrar ... --boca-alvo <morph|osso>` grava `boca_alvo`, que vale antes da busca automática.

## Conferir antes de gastar render

1. `elenco.mjs inspecionar` mostra `boca sugerida` e o mapa de ações. Ação do shotlist sem clipe cai em `parado`: avise o usuário.
2. Modelo acima de ~15 MB ou com mais de 100 mil triângulos: reduza (`npx @gltf-transform/cli optimize` , não testado aqui) ou escolha outro. Cada aba de render carrega o arquivo.
3. Licença com "crédito obrigatório": ponha o crédito em `texto_tela`/legenda final; a entrega copia o `licencas.md` para o `entrega.md`.
4. O inspetor lê o JSON do GLB direto (sem dependência). Para validar conformidade glTF use `npx gltf-validator`.
