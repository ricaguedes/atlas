# Processo da sessão e contrato do `ideias.json`

Leia ao rodar uma sessão (completa ou rápida) e ao gravar ou ler o `ideias.json`.

## Passo a passo (números são o padrão)

**0. Contexto.** `estudio.py mostrar` (cliente, marca, público, tom, temporada e datas). Leia os `ideias/*/ideias.json` anteriores da pasta do trabalho: conceitos já usados e clichês já proibidos não voltam. Falta o essencial: até 3 perguntas numa rodada (objetivo, público, restrição de verba/prazo/canal).

**1. Brief de 1 página** (os 11 campos do contrato). Reescreva o problema como 3–5 perguntas "Como poderíamos…?" em escalas diferentes: estreita ("…fazer a mãe provar o bolo novo?"), média, larga ("…virar o lugar do domingo da família?").

**2. Matéria-prima: 15–25 fatos concretos.** Um fato é verificável e só deste cliente. Fontes: produto (como é feito, detalhe curioso, origem, defeito assumido), cliente (frases reais, objeções, rituais, onde usa), dono (história), lugar (bairro, cidade, sotaque), momento (data, estação, notícia local). "Qualidade", "atendimento" e "tradição" não são fatos. Faltou: pergunte ao usuário ou marque `"a confirmar"`; nunca invente fato do cliente.

**3. Insights: 3–5 candidatos, 1–2 escolhidos.** Escreva como tensão: "Eu quero X, mas Y" (ou "Todo mundo faz X; ninguém fala de Y"). Teste: o público diria "sou eu"? Dado ("70% compram no celular") e benefício ("bolo fresquinho") não são insight.

**4. Divergir: 30–50 ideias em 5–6 lotes de 6–10.** Cada lote usa 1 técnica e é gerado **sem ver os outros** (subagente por lote, ou contexto limpo; sem subagente, escreva cada lote antes de reler os anteriores).
- Lote 1, de propósito: os 8–10 clichês do segmento e da data. Viram `cliches` (lista de proibidos) e não entram como ideia.
- Lotes 2–6: técnicas diferentes, uma com estímulo sorteado por `scripts/sortear.py`.
- Ideia = 1 linha, começa com verbo, cita 1 fato (`fato` = índice em `fatos`) e traz `prob` (chance estimada de outra marca do segmento ter a mesma ideia, 0–1).
- Ao fim: `scripts/dedupe.py` e corte as repetidas; remova as que batem com `cliches`.

**5. Temas: 5–8.** Agrupe as ideias por ângulo ("o defeito vira charme", "bastidor da madrugada"). Em cada tema marque a mais forte e a mais estranha.

**6. 3 conceitos de temas diferentes:** `seguro` (eficaz, fácil), `intermediario`, `ousado` (o que dá medo; só **um** elemento ousado, o resto familiar). Campos no contrato abaixo. Conceito que não rende 3 peças é peça, não conceito.

**7. Avaliar.** Filtros eliminatórios, depois matriz (critérios, pesos e testes na avaliação). Avaliação em **outro passo** (outro agente ou contexto limpo que recebe só brief, fatos e os 3 conceitos). Recomende 1 em 2 linhas, mostre os 3, **o humano escolhe** (`escolhido` fica `null` até ele dizer).

**8. Desdobrar o escolhido em 5–12 peças:** tipo, objetivo, chamada e skill dona (`copy` textos, `roteiro-viral`/`roteiro` vídeos, `conteudo` posts e calendário, `design`/`identidade` tema visual, `video` produção).

**9. Registrar:** `estudio.py entregue "criatividade <tema> <caminho do ideias.json>"`; datas na temporada (calendário).

## Modo rápido (chamada por outra skill)

Sem perguntar: passos 0, 2 (8–15 fatos do estúdio e do pedido), 3 (1 insight), 4 (3 lotes, 15–25 ideias, o 1º de clichês), 6 e filtros do 7. Entregue os 3 conceitos e devolva o caminho do `ideias.json` à skill que chamou; `escolhido` fica `null` até o usuário escolher.

## Contrato do `ideias.json` (as outras skills leem; não mude nomes)

Caminho: `<pasta do trabalho>/ideias/AAAA-MM-DD_<tema>/ideias.json` + `ideias.md` (a mesma coisa, legível). Pasta do trabalho: a que o usuário indicar; sem indicação, `~/Conteudo/<cliente>` (Windows `%USERPROFILE%\Conteudo\<cliente>`). Confira com `scripts/validar_ideias.py`.

```json
{
  "versao": 1, "cliente": "slug", "tema": "dia-das-maes", "data": "AAAA-MM-DD",
  "modo": "completo | rapido",
  "brief": {"objetivo": "", "publico": "", "get_to_by": "", "hoje_x_queremos": "",
            "insight": "", "proposta": "", "razao_para_crer": "", "tom": "",
            "obrigatorios_proibidos": "", "canais_verba_prazo": "", "como_medir": "",
            "perguntas": ["Como poderíamos…?"]},
  "fatos": ["fato concreto do cliente"],
  "insights": [{"texto": "Eu quero X, mas Y", "escolhido": true}],
  "cliches": ["ideia óbvia do segmento, agora proibida"],
  "ideias": [{"id": "L2-01", "lote": 2, "tecnica": "scamper", "texto": "Verbo…",
              "fato": 3, "prob": 0.2, "tema": "bastidor"}],
  "temas": [{"nome": "bastidor", "ideias": ["L2-01"], "mais_forte": "L2-01", "mais_estranha": "L5-04"}],
  "conceitos": [{"nivel": "seguro | intermediario | ousado", "nome": "2–4 palavras",
                 "frase": "≤12 palavras", "insight": "", "post": "", "reels_gancho": "",
                 "offline": "", "por_que_marca": "", "custo": "R$ e horas", "risco": "",
                 "ideias": ["L2-01"]}],
  "avaliacao": {"filtros": {"<nome>": {"etica_conar": true, "orcamento_prazo": true,
                                       "executavel": true, "sem_terceiros": true}},
                "pesos": {"relevante": 0.25, "original": 0.2, "de_marca": 0.2,
                          "memoravel": 0.15, "executavel": 0.2},
                "notas": {"<nome>": {"relevante": 4, "original": 3, "de_marca": 4,
                                     "memoravel": 3, "executavel": 5}},
                "testes": {"<nome>": "resultado dos testes rápidos em 1 linha"},
                "recomendado": "<nome>", "avaliador": "outro agente | contexto limpo"},
  "escolhido": null,
  "pecas": [{"tipo": "reels", "objetivo": "", "chamada": "", "skill": "roteiro-viral"}]
}
```

Regras que o validador cobra: 15–25 fatos (8+ no rápido); 3–5 insights (1+ no rápido); 30–50 ideias (15+ no rápido), ids únicos, `fato` válido, `prob` entre 0 e 1; 5–8 temas (completo); exatamente 3 conceitos, um de cada nível, `frase` ≤ 12 palavras, todos os campos preenchidos; notas 1–5, pesos somando 1; recomendado passa nos filtros e tem `original` ≥ 3; `escolhido` é `null` ou nome de conceito; `pecas` 5–12 quando há escolhido.
