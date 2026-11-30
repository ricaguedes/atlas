# Escrever para o ouvido (pt-BR)

Fonte única do pacote para texto falado: `roteiro-viral` e `video-roteiro` apontam para cá. Leia antes do 1º tratamento e na revisão.

## Velocidade (estimar duração)

| quem fala | palavras/min | palavras/s |
|---|---|---|
| locutor profissional ou TTS (texto lido) | 150 | 2,5 |
| a própria pessoa (depoimento, aula, live, pitch, podcast) | 130 | 2,17 |
| público idoso, criança ou explicação densa | 120 | 2,0 |

- 130 é a taxa medida em fala espontânea de adultos brasileiros (≈ 252 sílabas/min); texto lido roda mais rápido. Fontes: estudo piloto de velocidade de fala (repositório UnB, acesso aberto) e CoDAS/SciELO (CC BY).
- Palavras do áudio ÷ taxa = duração. `scripts/tempo.py` faz por bloco. A leitura em voz alta cronometrada vale mais que a conta: a conta só estima.

## Frase

- Uma informação por frase. Sujeito, verbo, complemento. Ordem direta.
- Frase falada: até ~15 palavras; alvo 6–12. Acima de 20, quebre (o `tempo.py` aponta).
- Palavra que importa no **fim** da frase: é onde a voz cai e o ouvido guarda.
- Alterne curta e média. Pausa antes do número ou da revelação.
- Repita a ideia-chave 2–3 vezes em formato longo. No papel seria redundância; no ouvido é âncora.
- Evite: gerúndio em cascata, voz passiva, "o mesmo/a mesma", "onde" no lugar de "em que", parênteses e aposto longo (o ouvido perde o fio).

## Palavras

- Curtas, concretas, de uso falado: usar > utilizar, ajudar > auxiliar, comprar > adquirir, por isso > consequentemente, começar > iniciar.
- Escreva como a pessoa fala: "a gente" cabe em fala de dono de negócio; "nós" cabe em locução formal. Decida no brief e mantenha.

## Números

- **Um número por frase.** Dois números na mesma frase: o ouvido guarda nenhum.
- **Por extenso** no texto falado: "cento e noventa e nove reais" (não "R$ 199,90"), "dia cinco de dezembro", "das oito às seis".
- Arredonde quando a precisão não importa: "quase mil clientes" > "novecentos e oitenta e sete".
- Dê escala humana: "três horas por semana: um dia de folga por mês".
- Telefone, site e @: devagar, em blocos, repetidos no fim. Site: "padaria ponto com ponto bê erre".
- Sigla: decida se lê como palavra (ONU) ou letra a letra (CNPJ → "cê ene pê jota") e escreva como deve soar.
- Na coluna de vídeo e no texto na tela, o número fica em algarismo (R$ 199,90). Só o áudio vai por extenso.

## Cacófatos, ecos e trava-língua

Ache lendo em voz alta. O `tempo.py` pega só o mecânico.
- Cacófato: junção que forma outra palavra ou som feio: "boca dela", "por cada", "vez passada", "uma mão", "ela tinha", "nunca gaste", "como ela".
- Eco: rima acidental na mesma frase: "a solução da questão da gestão"; dois advérbios em -mente juntos ("realmente rapidamente").
- Sibilantes em fila: "os sócios sabem se saem". Troque uma palavra.
- Palavra difícil de dizer (encontro consonantal, estrangeirismo): troque ou marque a pronúncia.

## Marcações para locutor humano

| marca | uso |
|---|---|
| `/` | pausa curta (respiro) |
| `//` | pausa longa (antes da revelação, troca de bloco) |
| **negrito** | palavra de ênfase (uma por frase, no máximo) |
| `(mais lento)` `(sorrindo)` `(sério)` | intenção, antes da frase |
| `[respira]` | respiração audível desejada |
| `delivery [di-LÍ-ve-ri]` | pronúncia entre colchetes, tônica em caixa e acentuada (o `tempo.py --tts` troca a palavra por "dilíveri") |

Marcação vai só no texto do locutor (`*-locutor.md`). O roteiro-mestre fica limpo.

## Texto para TTS (voz sintética)

O script TTS é **gerado** do roteiro-mestre, nunca escrito à parte:
1. Números, datas, preços e siglas por extenso, como devem soar.
2. Pausa: pontuação primeiro (vírgula curta, ponto médio, reticências longa). Onde o motor aceita SSML (W3C SSML 1.1):
   - `<break time="500ms"/>` pausa; `<emphasis level="moderate">palavra</emphasis>` ênfase;
   - `<prosody rate="90%">trecho</prosody>` mais lento;
   - `<say-as interpret-as="cardinal">12</say-as>` número;
   - `<sub alias="cê ene pê jota">CNPJ</sub>` leitura de sigla.
3. Motores de nuvem grandes aceitam SSML completo; muitos motores de voz realista aceitam só `<break>` e ignoram o resto: confira no motor escolhido (skill `video-audio`) e, na dúvida, use só pontuação e texto por extenso.
4. Tire marcações de locutor (`/`, negrito, rubricas): o TTS leria ou ignoraria errado.

## Leitura em voz alta cronometrada (obrigatória)

1. Leia o áudio inteiro em voz alta, no ritmo real, com cronômetro. Sem voz humana à mão, gere uma prévia em TTS (skill `video-audio`) e ouça.
2. Marque onde a língua tropeçou, onde faltou ar e onde a atenção caiu. Reescreva esses pontos (não "leia melhor").
3. Anote o tempo de cada bloco ao lado do estimado. Passou do alvo: corte texto, não acelere a fala.
4. Melhor ainda: outra pessoa lê sem ter escrito. Onde ela errar a entonação, a frase está ambígua.
