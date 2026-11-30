# Revisão e "cara de IA"

Leia no passo 5 (revisões) e sempre que outra skill mandar revisar texto. Fonte única do pacote para "texto com cara de IA" em pt-BR; a lista de termos mora em `assets/proibidas.txt` (o `scripts/checar_copy.py` a aplica).

## 1. Passes de revisão (um de cada vez, nesta ordem)

Ideia dos "sete passes" de copy-editing (Copyhackers/Joanna Wiebe), adaptada:

1. **Clareza:** entende em 5 s? Uma ideia por frase? Algum termo que o público não usa?
2. **Voz:** bate com o `tom_de_voz` da marca? Leia em voz alta; onde tropeçar, reescreva.
3. **"E daí?":** toda característica virou ganho concreto da pessoa?
4. **Prova:** toda promessa tem a prova ao lado (tabela afirmação → prova do `pesquisa.md`)?
5. **Especificidade:** troque vago por número, prazo, bairro, nome, processo.
6. **Atrito:** o CTA diz o que acontece depois? O risco foi reduzido (garantia, troca, prazo de resposta)?
7. **Corte:** tire 20–30% (advérbios, "muito", "realmente", introduções, repetição do título no corpo).
8. **Anti-IA + legal + limite do canal:** seção 2 abaixo, depois o script (limites e termos legais estão nele).

## 2. O que denuncia texto de IA

- **Palavras-clichê e aberturas de fórmula:** `assets/proibidas.txt` (com a troca sugerida em cada linha).
- **Construções:** "não é apenas X, é Y"; trio de adjetivos em toda frase ("rápido, fácil e seguro"); frases todas do mesmo tamanho; fechar com pergunta retórica; Title Case Em Português; negrito em tudo.
- **Pontuação e emoji:** travessão (—) a cada parágrafo; emoji abrindo cada linha (foguete, brilho, lâmpada, check).
- **Conteúdo:** falar da empresa ("somos referência", "há 10 anos no mercado") em vez do resultado do cliente; anos de mercado só valem como prova ao lado de uma promessa. Prova genérica ("clientes satisfeitos") sem nome nem número.
- **Hype importado:** carta de vendas americana ao pé da letra soa golpe no Brasil, sobretudo com renda, emagrecimento e dinheiro rápido.

## 3. Como corrigir

1. **Teste do concorrente:** se qualquer concorrente pudesse assinar a frase, ela está vazia. Troque por um fato do negócio.
2. **Frase literal do cliente** (do `pesquisa.md`) no lugar da frase "bonita".
3. **Ritmo:** depois de uma frase de 20 palavras, uma de 3.
4. **Emoji:** no máximo 1 por bloco e só se o `tom_de_voz` permitir; nunca no lugar de palavra.
5. **Travessão:** troque por ponto, vírgula ou dois-pontos (o script avisa acima de 1 por bloco).
6. **Um adjetivo por substantivo**, no máximo.
7. **Português falado:** "você", frases curtas, sem mesóclise nem "outrossim". Formal demais soa banco; informal demais soa golpe. Gíria só se o público usa.

## 4. Checagem automática

```bash
python3 <skills>/copy/scripts/checar_copy.py <arquivo.md ou pasta> [--canal meta] [--json]
```

Reprova (sai com 1): limite rígido do canal; colchete ou placeholder esquecido (`[nome]`, `{preço}`, `XXX`, `lorem`); termo de `assets/proibidas.txt`; termo de risco legal de `assets/risco-legal.txt` (a mensagem diz a seção do guia legal a ler). Avisa: limite de "visível", travessão, emoji, CAIXA ALTA e exclamação em série. Risco legal conferido com o usuário (ex.: sorteio com autorização, à vista igual ao parcelado): rode de novo com `--liberar "sorteio,sem juros"` e anote no `pesquisa.md` o que foi conferido.

Lista extra do cliente: preferência `copy.palavras_evitar` (via `estudio.py`) passada com `--evitar "termo1,termo2"`.
