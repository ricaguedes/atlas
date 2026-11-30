# Mini manual de marca (PDF pela skill `documentos`)

Leia no passo 5. O manual é curto (8 a 12 páginas 16:9): quem recebe é o próprio dono, a gráfica, quem faz o site e quem posta. Uma regra por linha, sem texto de agência.

## Conteúdo (uma página cada)

1. Capa: nome e "Manual de marca · v1 · <mês e ano>".
2. A ideia: diferença em 1 frase, o que o símbolo quer dizer, personalidade (do `brief.md`).
3. Logo principal: `logo-h` grande; onde usar horizontal, vertical e símbolo.
4. Versões: `previa-logo-h.png` (cor, mono, negativo em claro e escuro) e quando usar cada uma.
5. Área de respiro e tamanho mínimo: `respiro-logo-h.png` + mínimos em px e mm.
6. Cores: a faixa 60-30-10 com hex (screenshot do topo do `.html` do `paleta.py`) e o papel de cada cor; CMYK/Pantone só se a gráfica já aprovou.
7. Tipografia: famílias, pesos, papel e licença de cada uma.
8. Faça e não faça: 3 + 3 (esticar, girar, trocar a fonte do nome, sombra, contorno, degradê, logo colorido sobre foto confusa, cor fora da paleta).
9. Tom de voz: 3 regras com exemplo.
10. Encerramento: onde estão os arquivos e o aviso do INPI.

## Imagens

- Faixa de cores (só o topo da folha):
  ```bash
  "<Chrome>" --headless=new --hide-scrollbars --window-size=940,180 --screenshot="$PWD/identidade/manual/cores.png" \
    "file://$PWD/identidade/direcoes/A.html"
  ```
  Caminho do Chrome no mac e no Windows: skill `design`, passo 3.
- Logo, versões e respiro: os PNG do `logo_export.py` (`png/logo-h-cor-2048.png`, `previa-logo-h.png`, `respiro-logo-h.png`).
- Capa e encerramento têm fundo da cor da marca: o logo do cabeçalho (`emissor.logo`) é a versão **negativo**.

## JSON (`identidade/manual/manual.json`)

Caminhos relativos ao JSON. Tipos de slide e limites de texto: `<skills>/documentos/references/dados.md` §Por tipo (item apresentação); até 4 pontos por slide.

```json
{
  "tipo": "apresentacao",
  "titulo": "Manual de marca — <Nome>",
  "emissor": {"logo": "../logo/png/logo-h-negativo-1024.png"},
  "slides": [
    {"tipo": "capa", "titulo": "<Nome>", "subtitulo": "Manual de marca · v1 · <mês de ano>"},
    {"tipo": "pontos", "titulo": "A ideia", "pontos": ["<diferença>", "<o que o símbolo diz>", "<personalidade>"]},
    {"tipo": "imagem", "titulo": "Logo principal", "imagem": "../logo/png/logo-h-cor-2048.png", "pontos": ["..."]},
    {"tipo": "imagem", "titulo": "Versões", "imagem": "../logo/previa-logo-h.png", "pontos": ["..."]},
    {"tipo": "imagem", "titulo": "Área de respiro e tamanho mínimo", "imagem": "../logo/respiro-logo-h.png", "pontos": ["..."]},
    {"tipo": "imagem", "titulo": "Cores", "imagem": "cores.png", "pontos": ["<nome da cor> <hex>: <papel>"]},
    {"tipo": "duas-colunas", "titulo": "Tipografia",
     "esquerda": {"titulo": "<Família> (títulos)", "pontos": ["Pesos ...", "<licença>"]},
     "direita": {"titulo": "<Família> (texto)", "pontos": ["Pesos ...", "<licença>"]}},
    {"tipo": "duas-colunas", "titulo": "Faça e não faça",
     "esquerda": {"titulo": "Faça", "pontos": ["..."]}, "direita": {"titulo": "Não faça", "pontos": ["..."]}},
    {"tipo": "pontos", "titulo": "Tom de voz", "pontos": ["..."]},
    {"tipo": "encerramento", "titulo": "Arquivos da marca", "texto": "<onde estão>. Antes de registrar ou usar comercialmente, consulte o INPI.", "contato": "<pasta ou contato>"}
  ]
}
```

```bash
python3 <skills>/documentos/scripts/gerar.py identidade/manual/manual.json --projeto . --tokens design/tokens.json
pdftoppm -r 50 -png documentos/apresentacao/<numero>_v01.pdf identidade/manual/paginas/p
```

Sem `design/tokens.json` ainda, gere antes o rascunho (`paleta.py --tokens`, passo 6) para o PDF já sair com as cores e fontes da marca. Olhe cada página: logo visível na capa, imagem legível, nenhuma linha cortada. Revisão: o JSON gerado (`<numero>_v01.json`) já leva o número; edite e rode de novo para sair `_v02`.

## INPI: o que dizer ao usuário

- Busca: portal do INPI, busca de marcas (base pePI), por nome **e** por figura, na classe de Nice do negócio (ex.: 43 para cafeteria e restaurante; 30 para café vendido em pacote). Parecido na mesma classe já é risco.
- Pedido de registro: pelo sistema e-Marcas, com GRU paga por classe (valores na tabela de retribuições do INPI; há desconto para MEI, ME e pessoa física). O processo leva meses; usar antes do registro não dá exclusividade.
- Logo e nome podem ser registrados juntos (marca mista) ou separados (nominativa e figurativa). Na dúvida, um advogado ou agente de propriedade industrial.
- Domínio e @ nas redes não são marca: confira e reserve à parte.
