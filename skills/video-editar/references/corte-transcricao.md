# Corte por transcrição e legenda

Leia ao editar fala (entrevista, depoimento, tutorial, locução). Tempos em ms, **relativos ao início da fonte** (até B3); depois do corte, os da legenda são relativos à timeline.

## 1. Transcrever (palavra a palavra, com cache)

```bash
python3 <skills>/video-editar/scripts/transcrever.py <projeto>                  # todos os vídeos de brutos/video com áudio
python3 <skills>/video-editar/scripts/transcrever.py <arquivo> --projeto <projeto> --glossario <termos.txt>
```

- É uma chamada fina de `node <skills>/video-audio/scripts/whisper.mjs transcrever <arquivo> --saida <json> --modelo large-v3-turbo [--glossario <txt>]`: a instalação e o motor são da `video-audio` (`--modelo small` para rascunho).
- Saída: `_organizacao/transcricoes/<arquivo>.json` = `Caption[]` do `@remotion/captions` (`text` com espaço antes, `startMs`, `endMs`, `confidence`). Cache: refaz só se a mídia ou o glossário ficaram mais novos que o JSON; `--forcar` ignora.
- Glossário: `_organizacao/glossario.txt`, um termo por linha (marca, nomes, jargão do tema). Ajuda, não garante: corrija à mão no JSON (mantenha o espaço antes da palavra).
- Música sem fala gera alucinação (poucas palavras com `confidence` baixíssima e tempos enormes). Não corte por transcrição de clipe sem voz.
- Transcreva o **original** (o proxy tem os mesmos tempos); nunca um arquivo já cortado.

## 2. Silêncio adaptativo

```bash
python3 <skills>/video-editar/scripts/silencios.py brutos/video/<arquivo>
```

`ffmpeg loudnorm` (JSON) mede o limiar do próprio arquivo e `silencedetect` o usa: funciona em sala quieta e barulhenta. Saída em `_organizacao/silencios/<arquivo>.json` (mínimo 150 ms; o corte só usa os de 400 ms ou mais).

## 3. Propor cortes (o usuário decide)

```bash
python3 <skills>/video-editar/scripts/propor_cortes.py _organizacao/transcricoes/<arq>.json --silencios _organizacao/silencios/<arq>.json
```

Gera `plano/cortes-proposta-<arq>.md/.json` com candidatos `c01…`: pausa longa (fica 150 ms), silêncio no começo/fim, vício de fala, palavra ou trecho repetido, **refação** (frase dita de novo; mantém a última). A duração vem do arquivo de `brutos/` de mesmo nome.

**Apresente em português simples, uma lista curta**, na mesma mensagem de aprovação do roteiro. Exemplo: "Tirar o 'ahn' aos 0:12", "Encurtar a pausa de 1,6 s aos 0:06", "Você disse a frase de abertura duas vezes; fico com a segunda (0:02 a 0:08)". Diga quanto o vídeo encolhe. Marque como recomendados os de risco baixo e peça decisão sobre os de risco alto (refação). **Só corte o que ele aprovar.**

## 4. Regras duras (valem para quem propõe e para quem monta)

1. Nunca cortar dentro de palavra. O ASR erra 50–100 ms: o script empurra a borda para fora da palavra.
2. Folga de **30 a 200 ms** em cada borda (padrão 100).
3. **Fade de áudio de 30 ms em toda emenda** (`fade_ms`, aplicado na `VozEditada`; a 30 fps vira 1 frame com volume parcial).
4. Ponto de corte preferido: silêncio **≥ 400 ms** (`emenda: ok`); 150–400 ms: `checar` (olhar o vídeo); menor ou meio de fala: `inseguro` (ouvir/olhar antes de entregar). A `video-revisao` olha as emendas `checar` e `inseguro`.
5. Corte **não destrutivo**: o corte é `trimBefore` + `durationInFrames`, nunca um reencode da fonte.

## 5. Gravar a timeline (`plano/edl.json`)

```bash
python3 <skills>/video-editar/scripts/montar_edl.py . --fonte brutos/video/<arq> --proposta plano/cortes-proposta-<arq>.json --aprovar c01,c03
# extras: --cortar 12.3-14.1 (segundos da fonte) | --usar 4.0-9.5 (só esta faixa) | --aprovar todos
# 2ª fonte entra depois da 1ª: repita com --fonte outro.mp4 --acrescentar
python3 <skills>/video-editar/scripts/montar_edl.py . --validar     # confere as regras e lista o frame de cada emenda; código 1 se houver erro
```

Reedite refazendo a chamada (sem `--acrescentar` recomeça). Nunca edite o `edl.json` à mão sem rodar `--validar`.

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
- Frames: `trimBefore = round(inicio_ms·fps/1000)`; a duração sai da diferença entre posições acumuladas e arredondadas (sem deriva). A imagem (`PlanoMaterial`) e a voz (`VozEditada`) usam a mesma conta (`assets/edl.ts`), então duram igual.
- No shotlist, `midia: "plano/edl.json"` usa a timeline inteira.

## 7. Legenda: `audio/palavras.json`

A legenda é da `video-motion` (um componente só, `src/motion/`). Aqui só se prepara a fonte dela: `palavras_json.py` converte as transcrições já corrigidas das fontes (`Caption[]` em `_organizacao/transcricoes/<fonte>.json`) para a timeline: `t = palavra − início do trecho + posição do trecho` (conta de frames do `edl.ts`), uma fala por trecho do EDL; palavra cortada pela borda do trecho sai. Não se transcreve o áudio cortado.

Revisão antes de entregar:
1. Releia o JSON contra o que foi dito: nomes, marcas, produtos, números e palavras curtas ("a", "e", "o") são os erros típicos. Corrija na transcrição da fonte (mantenha o espaço antes; `palavras.json` é regerado, não se edita) ou amplie o glossário e refaça com `--forcar`; depois rode `palavras_json.py`.
2. Termos ditos de outro jeito que o correto (gíria, "pra"/"para"): mantenha como foi dito, salvo pedido.
3. O `palavras_json.py` lista as palavras com `confidence` baixa: ouça esses trechos.
