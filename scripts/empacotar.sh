#!/usr/bin/env bash
# Gera dist/atlas-v<VERSION>.zip a partir de dist/repo (a cópia limpa, já varrida), com a pasta atlas-v<VERSION>/ dentro.
# Antes, roda exportar_repo.sh: se a varredura falhar, não gera o zip.
# O marcador .atlas é gravado pelos instaladores em cada skill instalada; nunca vai dentro do zip.
# Uso: bash scripts/empacotar.sh [--help]
set -euo pipefail

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  sed -n '2,5p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 0
fi

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"

bash scripts/exportar_repo.sh

VERSAO="$(tr -d '[:space:]' < VERSION)"
PASTA="atlas-v$VERSAO"
SAIDA="$RAIZ/dist/$PASTA.zip"
command -v zip >/dev/null 2>&1 || { echo "Comando 'zip' não encontrado." >&2; exit 1; }

PREP="$(mktemp -d)"
trap 'rm -rf "$PREP"' EXIT
mkdir -p "$PREP/$PASTA"
cp -R "$RAIZ/dist/repo/." "$PREP/$PASTA/"

rm -f "$SAIDA"
(cd "$PREP" && zip -r -X -q "$SAIDA" "$PASTA")
if unzip -Z1 "$SAIDA" | grep -Eq '(^|/)(\.atlas|\.pacote-estudio)$'; then
  echo "ERRO: o marcador entrou no zip (só os instaladores devem gravá-lo)." >&2
  rm -f "$SAIDA"; exit 1
fi

echo
echo "Zip gerado: $SAIDA ($(du -h "$SAIDA" | cut -f1))"
unzip -Z1 "$SAIDA" | awk -F/ 'NF>=2 && $2!="" {print "  " $1 "/" $2}' | sort -u
