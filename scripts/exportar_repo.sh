#!/usr/bin/env bash
# Monta dist/repo/ com EXATAMENTE o que vai para o repositório público (lista PUBLICO do checar_pacote.py),
# roda `checar_pacote.py --repo` nela e falha se achar dado pessoal, segredo, termo proibido ou lixo.
# Publique sempre a partir de dist/repo/, nunca da pasta de trabalho (docs/ e _testes/ trazem caminhos e nomes).
# Termos proibidos: ~/.config/estudio/proibidos.txt ou ATLAS_PROIBIDOS=<arquivo>. ATLAS_SEM_PROIBIDOS=1 dispensa a lista.
# CHECAR_ARGS=--parcial relaxa as exigências de release (só para teste; a publicação exige o check completo).
# Uso: bash scripts/exportar_repo.sh [--help]
set -euo pipefail

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  sed -n '2,7p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 0
fi

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"
DEST="$RAIZ/dist/repo"
PY="$(command -v python3 || command -v python || true)"
[ -n "$PY" ] || { echo "python3 não encontrado." >&2; exit 1; }

# 1. A pasta de trabalho precisa passar antes (orçamentos, release, evals, varredura da lista PUBLICO).
"$PY" scripts/checar_pacote.py ${CHECAR_ARGS:-}

# 2. Copia só o que a lista manda (origem<TAB>destino).
rm -rf "$DEST"
mkdir -p "$DEST"
while IFS=$'\t' read -r origem destino; do
  [ -e "$origem" ] || { echo "ERRO: item publicado ausente: $origem" >&2; exit 1; }
  mkdir -p "$DEST/$(dirname "$destino")"
  cp -R "$origem" "$DEST/$destino"
done < <("$PY" scripts/checar_pacote.py --listar-publico)

# 3. Tira lixo de dentro da cópia.
find "$DEST" \( -name '__pycache__' -o -name '.DS_Store' -o -name '*.pyc' -o -name '*.bak' -o -name '*.tmp' \
  -o -name '.pacote-estudio' -o -name '.atlas' -o -name 'node_modules' -o -name '.venv' \) -prune -exec rm -rf {} + 2>/dev/null || true
chmod +x "$DEST/instalar.sh" "$DEST/desinstalar.sh" "$DEST"/scripts/*.sh

# 4. Varre a cópia inteira (tudo o que está nela vai para o GitHub).
EXIGIR="--exigir-proibidos"
[ "${ATLAS_SEM_PROIBIDOS:-}" = "1" ] && EXIGIR=""
if ! "$PY" "$DEST/scripts/checar_pacote.py" --raiz "$DEST" --repo $EXIGIR ${CHECAR_ARGS:-}; then
  echo >&2
  echo "FALHOU: a cópia limpa tem problema (veja os ERRO acima). Nada foi publicado." >&2
  exit 1
fi

echo
echo "Repositório limpo em: $DEST ($(find "$DEST" -type f | wc -l | tr -d ' ') arquivos, $(du -sh "$DEST" | cut -f1))"
echo "Para publicar: cd dist/repo && git init -b main && git config user.name \"<usuario-github>\" && git config user.email \"<id>+<usuario-github>@users.noreply.github.com\" && git add . && git commit && git push"
echo "Nunca use o nome/e-mail do git global: eles iriam para todos os commits públicos."
