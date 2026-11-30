# Corte por transcrição e legenda

Leia ao editar fala. Tempos em ms **relativos ao início da fonte** (até B3); os da legenda, relativos à timeline. Comandos básicos: fase A do `SKILL.md`.

## 1. Transcrever (palavra a palavra, com cache)

- Um arquivo: `transcrever.py <arquivo> --projeto <projeto> --glossario <termos.txt>`. Chama `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> --modelo large-v3-turbo [--glossario <txt>]` (instalação e motor da `video-audio`; `--modelo small` para rascunho).
- Saída: `_organizacao/transcricoes/<arquivo>.json` = `Caption[]` do `@remotion/captions` (`text` com espaço antes, `startMs`, `endMs`, `confidence`). Cache: refaz só se mídia ou glossário forem mais novos que o JSON; `--forcar` ignora.
- O glossário ajuda, não garante: corrija à mão no JSON (mantenha o espaço antes da palavra).
- Música sem fala gera alucinação (poucas palavras, `confidence` baixíssima, tempos enormes): não corte por transcrição de clipe sem voz.
- Transcreva o **original** (o proxy tem os mesmos tempos); nunca um arquivo já cortado.

## 2. Silêncio adaptativo

Limiar medido no próprio arquivo (`loudnorm` → `silencedetect`), então serve em sala quieta ou barulhenta. Saída em `_organizacao/silencios/<arquivo>.json` (mínimo 150 ms; o corte só usa os de 400 ms ou mais).

## 3. Propor cortes (o usuário decide)

Candidatos `c01…`: pausa longa (fica 150 ms), silêncio no começo/fim, vício de fala, palavra ou trecho repetido, **refação** (frase dita de novo; mantém a última). Duração: do arquivo de `brutos/` de mesmo nome.

**Lista curta em português simples** ("Tirar o 'ahn' aos 0:12"), na mesma mensagem de aprovação do roteiro, com quanto o vídeo encolhe. Recomende os de risco baixo; peça decisão nos de risco alto (refação). **Só corte o que ele aprovar.**

## 4. Regras duras (para quem propõe e quem monta)

1. Nunca cortar dentro de palavra (o ASR erra 50–100 ms; o script empurra a borda para fora).
2. Folga de **30 a 200 ms** em cada borda (padrão 100).
3. **Fade de áudio de 30 ms em toda emenda** (`fade_ms`, na `VozEditada`).
4. Corte preferido em silêncio **≥ 400 ms** (`emenda: ok`); 150–400 ms: `checar` (olhar o vídeo); menor ou meio de fala: `inseguro` (ouvir/olhar antes de entregar). A `video-revisao` olha `checar` e `inseguro`.
5. **Não destrutivo**: `trimBefore` + `durationInFrames`, nunca reencode da fonte.

## 5. Gravar a timeline (`plano/edl.json`)

Chamada básica: B2 do `SKILL.md`. Extras de `montar_edl.py`: `--cortar 12.3-14.1` (segundos da fonte), `--usar 4.0-9.5` (só esta faixa), `--aprovar todos`; 2ª fonte: `--fonte outro.mp4 --acrescentar`. `--validar` confere as regras e lista o frame de cada emenda (código 1 se houver erro). Reedite refazendo a chamada (sem `--acrescentar` recomeça); edição à mão no `edl.json` exige `--validar`.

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
    { "id": "c01", "fonte": "video_005", "inicio_ms": 1810, "fim_ms": 7913, "tipo": "silencio|vicio|repeticao|refacao|manual",
      "motivo": "…", "emenda": "ok|checar|inseguro" }
  ],
  "duracao_ms": 15500
}
```

- `fontes`: chave = nome do arquivo sem extensão. `proxy` é `null` se não houver; a composição usa `proxy ?? arquivo`.
- `trechos` é a timeline, em ordem; `inicio_ms/fim_ms` são tempos da **fonte**. Opcional por trecho: `focos` (reenquadro de fonte horizontal).
- `cortes` é só registro (o que saiu e por quê); `duracao_ms` = soma dos trechos.
- Frames: `trimBefore = round(inicio_ms·fps/1000)`; a duração sai da diferença entre posições acumuladas e arredondadas (sem deriva). `PlanoMaterial` e `VozEditada` usam a mesma conta (`assets/edl.ts`) e duram igual.

## 7. Legenda: `audio/palavras.json`

A legenda é da `video-motion`; aqui só a fonte dela. `palavras_json.py` leva as transcrições corrigidas das fontes (`_organizacao/transcricoes/<fonte>.json`) para a timeline: `t = palavra − início do trecho + posição do trecho` (conta de frames do `edl.ts`), uma fala por trecho do EDL; palavra cortada pela borda sai. Não se transcreve o áudio cortado.

Revisão antes de entregar:
1. Erros típicos: nomes, marcas, produtos, números e palavras curtas ("a", "e", "o"). Corrija na transcrição da fonte (espaço antes; `palavras.json` é regerado, nunca editado) ou amplie o glossário e refaça com `--forcar`; depois rode `palavras_json.py`.
2. Gíria ou "pra"/"para": mantenha como foi dito, salvo pedido.
3. Ouça os trechos das palavras de `confidence` baixa que o script lista.
