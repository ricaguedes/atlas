# Elenco: de onde vêm os personagens (conferido em 2026-11-30)

Toda fonte vai em `licencas.md` na raiz do projeto, uma linha por arquivo (o `elenco.mjs` grava). Ready Player Me foi desligado em jan/2026: não use.

## Baixa sozinho (`elenco.mjs catalogo`)

| fonte | formato | licença | serve para |
|---|---|---|---|
| `robot-expressive` | GLB 0,45 MB | CC0 | testar o pipeline: 14 clipes (Idle, Wave, Walking, Dance, Yes, No, ThumbsUp…), morphs Angry/Surprised/Sad. **Sem boca** (`boca: mandibula`/`nenhuma`) |
| `vrm-twist` | VRM1 10 MB | VRM Public License 1.0 (pixiv), uso comercial permitido, sem crédito | visemas aa/ih/ou/ee/oh, piscar, expressões; melhor para provar lip sync |
| `seed-san` | VRM1 10 MB | VRM Public License 1.0 (VirtualCast), uso comercial permitido, **crédito obrigatório** | acessório grande (braço mecânico) |

VRM não traz clipes (a cena usa pose procedural).

## Banco de modelos: só pelo `acervo`

Sketchfab (token do usuário; CC0 ou CC BY, com crédito) e Poly Haven (CC0): `python3 <skills>/acervo/scripts/acervo.py baixar 3d <fonte>:<id> --elenco --como <id> --projeto <pasta>` grava em `elenco/modelos/<id>/` e a linha em `licencas.md`; depois `node <skills>/video-3d/scripts/elenco.mjs registrar <arquivo principal impresso> --id <id> --projeto <pasta>` (sem `--licenca`). O `elenco.mjs` não baixa de banco.

## Não baixa sozinho (passo humano único, depois fica em cache no projeto)

- **Quaternius** (CC0): `quaternius.com/packs/<pack>.html`; o botão leva ao Google Drive ou itch.io, que pedem clique. Rigs humanoides com clipes em glTF, boca só em textura (`boca: mandibula`/`nenhuma`). "Universal Animation Library 1/2" (120+ clipes) está no itch.io.
- **Kenney** (CC0): `opengameart.org/sites/default/files/kenney_animated-characters-1.zip` vem em **FBX** (clipes separados) e blocado: converta para GLB no Blender antes (FBX2glTF não testado).
- **Mixamo** (grátis com login Adobe; uso comercial liberado, proibido redistribuir os arquivos nem treinar IA): o usuário baixa FBX/GLB. Rig `mixamorig`; depois `elenco.mjs registrar`.
- **Poly Pizza** (CC0; cenário e props): baixe no navegador e `registrar`.
- **VRoid Studio / VRoid Hub**: confira `commercialUsage` no VRM (`elenco.mjs inspecionar` mostra).

## Escolha

| precisa de | use |
|---|---|
| boca mexendo de verdade, estilo anime | VRM (vogais) |
| clipes de corpo variados | GLB com clipes (Quaternius, Mixamo) + `boca: mandibula` |
| cartoon 3D com boca morph | GLB com morphs `viseme_*` ou ARKit `jawOpen` (Avaturn, VRoid exportado, MPFB) |
| pessoa realista | rota `ia` (video-ia), não 3D de código |

`viseme_aa`/`viseme_PP` (Oculus) usam o `peso` direto; só `jawOpen` usa a abertura; 5 vogais VRM usam o mapa de `visemas.ts`. Nome fora do padrão: `elenco.mjs registrar ... --boca-alvo <morph|osso>` grava `boca_alvo`, que vale antes da busca automática.

## Conferir antes de gastar render

1. `elenco.mjs inspecionar` mostra `boca sugerida` e o mapa de ações. Ação sem clipe cai em `parado`: avise o usuário.
2. Modelo acima de ~15 MB ou 100 mil triângulos: reduza (`npx @gltf-transform/cli optimize`, não testado) ou escolha outro; cada aba de render carrega o arquivo.
3. Licença com "crédito obrigatório": crédito em `texto_tela`/legenda final; a entrega copia o `licencas.md` para o `entrega.md`.
4. O inspetor lê o JSON do GLB sem dependência; para validar glTF: `npx gltf-validator`.
