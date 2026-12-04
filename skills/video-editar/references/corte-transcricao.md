# Corte por transcrição e legenda

Leia ao editar fala. Tempos em ms **relativos ao início da fonte** (até B3); os da legenda, relativos à timeline. Comandos básicos: fase A do `SKILL.md`.

## 1. Transcrever (palavra a palavra, com cache)

- Um arquivo: `transcrever.py <arquivo> --projeto <projeto> --glossario <termos.txt>`. Chama `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> --modelo large-v3-turbo [--glossario <txt>]` (instalação e motor da `video-audio`; `--modelo small` para rascunho).
- Saída: `_organizacao/transcricoes/<arquivo>.json` = `Caption[]` do `@remotion/captions` (`text` com espaço antes, `startMs`, `endMs`, `confidence`). Cache: refaz só se mídia ou glossário forem mais novos que o JSON; `--forcar` ignora.
- O glossário ajuda, não garante: corrija à mão no JSON (mantenha o espaço antes da palavra).
- Música sem fala gera alucinação (poucas palavras, `confidence` baixíssima, tempos enormes): não corte por transcrição de clipe sem voz.
- Transcreva o **original** (o proxy tem os mesmos tempos); nunca um arquivo já cortado.
- **Fala engolida:** o modelo às vezes pula takes repetidos ou inventa frase quando recebe o contexto inicial (o glossário). `transcrever.py <arquivo> --trecho 12.3-15.8` (segundos da fonte) corta só esse trecho com ffmpeg e o transcreve **sem glossário**, pelo mesmo comando. O resultado cru fica em `_organizacao/transcricoes/<nome>.trecho-<ini_ms>-<fim_ms>.json`; as palavras (tempos deslocados) substituem as da fonte nessa faixa, com `<nome>.json.bak` ao lado. Nomes e marcas saem sem a ajuda do glossário: releia. Depois, rode `propor_cortes.py` de novo.

## 2. Silêncio adaptativo

Limiar medido no próprio arquivo (`loudnorm` → `silencedetect`), então serve em sala quieta ou barulhenta. Saída em `_organizacao/silencios/<arquivo>.json` (mínimo 150 ms; o corte só usa os de 400 ms ou mais).

## 3. Propor cortes (o que corta sozinho, o que fica marcado)

Leia a transcrição **por frase** (seção "Falas" da proposta), não palavra a palavra. `propor_cortes.py` grava candidatos `c01…` com risco, `marcadores[]` e `notas[]`:

| risco | o quê | no 1º corte |
|---|---|---|
| baixo | pausa longa (fica 150 ms), silêncio de ponta, vício **isolado** por silêncio nos dois lados, nota de edição, take escolhido por nota | aplica sozinho |
| médio | palavra ou trecho repetido em seguida ("vou vou") | marca |
| alto | refação (mesma frase dita de novo), dúvida de take | marca |

- **Vício** ("ahn", "hum", "é" com 350 ms ou mais): sai só se há silêncio dos dois lados. Colado na fala **fica** e vira marcador `hesitacao`: pelo texto não dá para saber se o corte soaria estranho. Quem julga é a pessoa.
- **Escolha do take**, nesta ordem: (1) nota de edição sobre o trecho; (2) o último take **completo** (frase abandonada não conta); (3) se o último tropeçou (vício, palavra repetida, recomeço dentro dele), o anterior limpo. Dois takes bons: escolhe um e marca o outro (`duvida-take`, com os dois tempos). Pelo texto, não pela entrega.
- **Nota de edição** ("nota de edição … fim da nota", frase combinada na gravação, `gravacao.md`): o trecho inteiro, expressões incluídas, é corte de risco baixo; a instrução vai para `notas[]` (texto, interpretação curta, etapa provável `cortes|motion|camera|som|outra`, tempo da fonte). Vale para o que acabou de ser dito, salvo se disser outra coisa. Nota que diz qual take usar vence a regra de refação (corte de risco baixo). Sem fechamento: termina na próxima pausa de 1 s ou mais, confiança baixa, vira marcador `nota`; nota não entendida (etapa `outra`) também.
- **Fala engolida:** som fora dos silêncios, 0,8 s ou mais, sem palavra nenhuma, vira marcador `alerta` com o comando de §1 (`--trecho`). Cortes que cobrem esse trecho avisam "retranscreva antes de aprovar": antes de descartar uma frase incompleta, procure o outro take dela.
- **Marcadores** (`marcadores[]`: id `k01…`, `ms` e `ate_ms` no tempo da **fonte**, tipo, texto curto, `candidato`, `comando`): `duvida-take`, `hesitacao`, `nota`, `sugestao` (repetição), `alerta`. Ancorados na fonte, sobrevivem a novas versões do corte; nenhum corta sozinho.
- **Na dúvida, não corta e marca.** Reordenar só como sugestão no resumo, e só se for forte.

**Lista curta em português simples** ("Tirei o 'ahn' aos 0:12"; "Marquei: frase repetida aos 0:05, fiquei com a de 0:12"), com quanto o vídeo encolhe. O usuário vê a prévia + essa lista; o que está marcado só sai com OK dele (§5).

## 4. Regras duras (para quem propõe e quem monta)

1. Nunca cortar dentro de palavra (o ASR erra 50–100 ms; o script empurra a borda para fora).
2. Folga de **30 a 200 ms** em cada borda (padrão 100).
3. **Fade de áudio de 30 ms em toda emenda** (`fade_ms`, aplicado pelo `voz_editada.py`).
4. Corte preferido em silêncio **≥ 400 ms** (`emenda: ok`); 150–400 ms: `checar` (olhar o vídeo); menor ou meio de fala: `inseguro` (ouvir/olhar antes de entregar). A `video-revisao` olha `checar` e `inseguro`.
5. **Não destrutivo**: `trimBefore` + `durationInFrames`, nunca reencode da fonte.

## 5. Gravar a timeline (`plano/edl.json`)

Chamada básica: B2 do `SKILL.md`. Dois modos, nunca sobre o bruto:
- **`--auto`** (padrão): aplica os candidatos de risco baixo da proposta (`--proposta` opcional: usa `plano/cortes-proposta-<nome>.json`). `--auto --aprovar c05,c07` soma o que o usuário aceitou entre os marcados.
- **Modo lista** (preferência do estúdio "cortes: mostrar a lista antes"): mostre a proposta, espere o OK e rode `--aprovar c01,c03` (só o aprovado; `todos` aceita tudo).

Extras: `--cortar 12.3-14.1` (segundos da fonte), `--usar 4.0-9.5` (só esta faixa), 2ª fonte: `--fonte outro.mp4 --acrescentar`. O **relatório** impresso lista o que foi cortado, os marcadores e as notas, cada um com o tempo da fonte e o do vídeo final (ou "já cortado, emenda em vídeo …"); cortes que se tocam são juntos. `--validar` confere as regras e lista o frame de cada emenda (código 1 se houver erro). Refazer a chamada de uma fonte recomeça aquela fonte do bruto e troca só os trechos dela, no mesmo lugar (as outras fontes ficam; o anterior vai para `plano/edl.json.bak`): é assim que se reverte ou se aprova mais um marcado. Recomeçar o EDL inteiro: apague o `edl.json` e monte as fontes na ordem. Edição à mão no `edl.json` exige `--validar`.

**Prévia do corte** (depende de B3, `audio/voz_editada.wav`, que vira o som enquanto não há `mix.wav`): `python3 <skills>/video-motion/scripts/montar_hf.py <projeto> --render previa --escala 0.5` → `saidas/preview_vNN.mp4`. Motor Remotion: `npx remotion render PreviaEdicao` em `remotion/` e junte com a voz pelo ffmpeg.

## 6. Formato do `plano/edl.json`

```json
{
  "versao": 1, "fps": 30, "largura": 1080, "altura": 1920,
  "fontes": {
    "video_005": { "arquivo": "brutos/video/video_005_….mp4", "proxy": "proxies/video_005_….mp4",
                   "transcricao": "_organizacao/transcricoes/video_005_….json", "duracao_ms": 45133 }
  },
  "trechos": [
    { "id": "t01", "fonte": "video_005", "inicio_ms": 0, "fim_ms": 1810, "fade_ms": 30, "texto": "Bom dia, tudo bem?" }
  ],
  "cortes": [
    { "id": "c01", "fonte": "video_005", "inicio_ms": 1810, "fim_ms": 7913, "tipo": "silencio|vicio|repeticao|refacao|nota|manual",
      "motivo": "…", "emenda": "ok|checar|inseguro" }
  ],
  "duracao_ms": 15500
}
```

- `fontes`: chave = nome do arquivo sem extensão. `proxy` é `null` se não houver; a composição usa `proxy ?? arquivo`.
- `trechos` é a timeline, em ordem; `inicio_ms/fim_ms` são tempos da **fonte**. Opcional por trecho: `focos` (reenquadro de fonte horizontal).
- `layout` (opcional, `video-gameplay/scripts/layout.py`): `{"tipo": "cheio | dividido | desfocado", "proporcao", "cam": [x, y, w, h], "jogo": [x, y, w, h], "legenda": "emenda | baixo"}`, retângulos em frações da fonte; no `dividido` a câmera (`camera.json`) mexe só no painel do jogo.
- `cortes` é só registro (o que saiu e por quê; `nota` = nota de edição falada); `duracao_ms` = soma dos trechos.
- Frames: `trimBefore = round(inicio_ms·fps/1000)`; a duração sai da diferença entre posições acumuladas e arredondadas (sem deriva). `PlanoMaterial` e `VozEditada` usam a mesma conta (`assets/edl.ts`) e duram igual.

## 7. Legenda: `audio/palavras.json`

A legenda é da `video-motion`; aqui só a fonte dela. `palavras_json.py` leva as transcrições corrigidas das fontes (`_organizacao/transcricoes/<fonte>.json`) para a timeline: `t = palavra − início do trecho + posição do trecho` (conta de frames do `edl.ts`), uma fala por trecho do EDL; palavra cortada pela borda sai. Não se transcreve o áudio cortado.

Revisão antes de entregar:
1. Erros típicos: nomes, marcas, produtos, números e palavras curtas ("a", "e", "o"). Corrija na transcrição da fonte (espaço antes; `palavras.json` é regerado, nunca editado) ou amplie o glossário e refaça com `--forcar`; depois rode `palavras_json.py`.
2. Gíria ou "pra"/"para": mantenha como foi dito, salvo pedido.
3. Ouça os trechos das palavras de `confidence` baixa que o script lista.
