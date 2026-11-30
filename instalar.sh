#!/usr/bin/env bash
# Atlas: instala as skills para o Claude Code (~/.claude/skills) e o Codex (~/.agents/skills).
# - Substitui a versão anterior de cada skill do Atlas (marcada com .atlas ou .pacote-estudio).
# - Skill de mesmo nome que NÃO veio do Atlas e a antiga "video-remotion" são MOVIDAS (nunca apagadas) para
#   ~/.config/estudio/backup-skills/<nome>-AAAAMMDD-HHMM, fora da pasta de skills (para não carregar duplicada).
# - NÃO toca nos clientes, marcas e preferências (~/.config/estudio).
# - Pergunta (s/N) se pode adicionar um bloco de 3 linhas, entre <!-- atlas:inicio --> e <!-- atlas:fim -->, em
#   ~/.claude/CLAUDE.md e ~/.codex/AGENTS.md (cria o arquivo; se o bloco existe, substitui; faz .bak antes; não toca no resto).
# Uso: bash instalar.sh [--sim] [--nao] [--desinstalar]
#   --sim          responde "sim" a tudo, sem perguntar.
#   --nao          instalar: não mexe no CLAUDE.md/AGENTS.md. Desinstalar: mantém o bloco.
#   --desinstalar  remove as skills do Atlas (marcador .atlas/.pacote-estudio) e o bloco (o desinstalar.sh chama isto).
set -euo pipefail

MODO=pergunta; DESINSTALAR=0
for arg in "$@"; do
  case "$arg" in
    --sim) MODO=sim ;;
    --nao) MODO=nao ;;
    --desinstalar) DESINSTALAR=1 ;;
    --help|-h)
      sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      echo "Variáveis: ESTUDIO_DIR (pasta de dados e backups; padrão ~/.config/estudio)."
      exit 0 ;;
    *) echo "Opção desconhecida: $arg (use --help)" >&2; exit 2 ;;
  esac
done

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ORIGEM="$AQUI/skills"
DESTINOS=("$HOME/.claude/skills" "$HOME/.agents/skills")
ANTIGAS=("video-remotion")
MARCADOR=".atlas"
MARCADOR_LEGADO=".pacote-estudio"
DADOS="${ESTUDIO_DIR:-$HOME/.config/estudio}"
BACKUPS="$DADOS/backup-skills"
CARIMBO="$(date +%Y%m%d-%H%M)"

BLOCO_INI='<!-- atlas:inicio -->'
BLOCO_FIM='<!-- atlas:fim -->'
export BLOCO_TXT='Atlas: para vídeo, site, app, logo/identidade visual, design, conteúdo/redes sociais, fotos de produto, documentos comerciais, migração ou aprender algo, use a skill `atlas` (ela encaminha para a skill certa). / For video, websites, apps, logo/brand identity, design, social content, product photos, business documents, migration or learning, use the `atlas` skill (it routes to the right one).'
ARQUIVOS_BLOCO=("$HOME/.claude/CLAUDE.md" "$HOME/.codex/AGENTS.md")

# Pergunta s/N. Sem terminal e sem --sim, a resposta é "não".
perguntar() {
  [ "$MODO" = sim ] && return 0
  [ "$MODO" = nao ] && return 1
  [ -t 0 ] || { echo "  (sem terminal: respondi \"não\" a: $1; use --sim para aceitar)"; return 1; }
  local r; printf '%s [s/N] ' "$1"; read -r r || return 1
  case "$r" in s|S|sim|Sim|SIM|y|Y|yes) return 0 ;; *) return 1 ;; esac
}

# Grava $2 em $1 (através do arquivo, sem trocar um link simbólico), com .bak antes se o arquivo já existia.
gravar_com_bak() {
  local f="$1" novo="$2"
  if [ -e "$f" ]; then
    cp -p "$f" "$f.atlas-$CARIMBO.bak"
    echo "  backup: $f.atlas-$CARIMBO.bak"
  fi
  cat "$novo" > "$f"
}

aplicar_bloco() {
  local f="$1" novo; novo="$(mktemp)"
  mkdir -p "$(dirname "$f")"
  if [ ! -s "$f" ]; then
    printf '%s\n%s\n%s\n' "$BLOCO_INI" "$BLOCO_TXT" "$BLOCO_FIM" > "$novo"
  elif grep -qF "$BLOCO_INI" "$f"; then
    if ! grep -qF "$BLOCO_FIM" "$f"; then
      echo "  AVISO: $f tem o marcador de início sem o de fim; não mexi nele."; rm -f "$novo"; return
    fi
    awk -v ini="$BLOCO_INI" -v fim="$BLOCO_FIM" '
      index($0, ini) && !dentro { dentro = 1; if (!feito) { print ini; print ENVIRON["BLOCO_TXT"]; print fim; feito = 1 } next }
      dentro { if (index($0, fim)) dentro = 0; next }
      { print }' "$f" > "$novo"
  else
    cat "$f" > "$novo"
    [ "$(tail -c1 "$f" | wc -l | tr -d ' ')" -eq 1 ] || echo >> "$novo"
    printf '\n%s\n%s\n%s\n' "$BLOCO_INI" "$BLOCO_TXT" "$BLOCO_FIM" >> "$novo"
  fi
  if [ -e "$f" ] && cmp -s "$f" "$novo"; then echo "  já atualizado: $f"
  else gravar_com_bak "$f" "$novo"; echo "  bloco gravado em: $f"; fi
  rm -f "$novo"
}

remover_bloco() {
  local f="$1" novo
  [ -f "$f" ] && grep -qF "$BLOCO_INI" "$f" || return 0
  if ! grep -qF "$BLOCO_FIM" "$f"; then echo "  AVISO: $f tem o marcador de início sem o de fim; não mexi nele."; return; fi
  novo="$(mktemp)"
  awk -v ini="$BLOCO_INI" -v fim="$BLOCO_FIM" '
    index($0, ini) && !dentro { dentro = 1; next }
    dentro { if (index($0, fim)) dentro = 0; next }
    { print }' "$f" > "$novo"
  if grep -q '[^[:space:]]' "$novo"; then
    gravar_com_bak "$f" "$novo"; echo "  bloco removido de: $f"
  else
    cp -p "$f" "$f.atlas-$CARIMBO.bak"; rm -f "$f"; echo "  arquivo só tinha o bloco; removido (backup: $f.atlas-$CARIMBO.bak)"
  fi
  rm -f "$novo"
}

if [ "$DESINSTALAR" = 1 ]; then
  echo "Desinstalando o Atlas (as skills marcadas com .atlas ou .pacote-estudio)..."
  ACHADAS=()
  for dest in "${DESTINOS[@]}"; do
    [ -d "$dest" ] || continue
    while IFS= read -r m; do ACHADAS+=("$(dirname "$m")"); done < <(find "$dest" -mindepth 2 -maxdepth 2 -type f \( -name "$MARCADOR" -o -name "$MARCADOR_LEGADO" \) 2>/dev/null | sort)
  done
  if [ "${#ACHADAS[@]}" -gt 0 ]; then
    printf '  %s\n' "${ACHADAS[@]}"
    CONF=$MODO; [ "$CONF" = nao ] && MODO=pergunta
    if ! perguntar "Remover essas ${#ACHADAS[@]} pasta(s)?"; then echo "Nada removido."; exit 0; fi
    MODO=$CONF
    for d in "${ACHADAS[@]}"; do rm -rf "$d"; done
    echo "  ${#ACHADAS[@]} pasta(s) removida(s)."
  else
    echo "  nenhuma skill do Atlas encontrada."
  fi
  for f in "${ARQUIVOS_BLOCO[@]}"; do
    [ -f "$f" ] && grep -qF "$BLOCO_INI" "$f" || continue
    if [ "$MODO" != nao ] && perguntar "Remover o bloco do Atlas de $f?"; then remover_bloco "$f"; else echo "  bloco mantido em $f"; fi
  done
  echo
  echo "Pronto. Clientes e preferências ($DADOS) não foram tocados."
  [ -d "$BACKUPS" ] && echo "Backups de skills antigas continuam em $BACKUPS; para restaurar, mova a pasta de volta para ~/.claude/skills."
  exit 0
fi

[ -d "$ORIGEM" ] || { echo "Pasta skills/ não encontrada ao lado deste script." >&2; exit 1; }

VERSAO="$(tr -d '[:space:]' < "$AQUI/VERSION" 2>/dev/null || true)"
[ -n "$VERSAO" ] || VERSAO="$(sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$AQUI/.claude-plugin/plugin.json" 2>/dev/null | head -1 || true)"
echo "Instalando o Atlas${VERSAO:+ v$VERSAO}..."

# Move para backup-skills sem sobrescrever backup anterior. Imprime o caminho do backup.
mover_para_backup() {
  local alvo="$1" nome="$2" bak i=1
  mkdir -p "$BACKUPS"
  bak="$BACKUPS/$nome-$CARIMBO"
  while [ -e "$bak" ] || [ -L "$bak" ]; do bak="$BACKUPS/$nome-$CARIMBO-$i"; i=$((i + 1)); done
  mv "$alvo" "$bak"
  printf '%s' "$bak"
}

for dest in "${DESTINOS[@]}"; do
  mkdir -p "$dest"
  for pasta in "$ORIGEM"/*/; do
    nome="$(basename "$pasta")"
    [ -f "$pasta/SKILL.md" ] || continue
    novo="$dest/.$nome.novo"
    rm -rf "$novo"
    cp -R "$pasta" "$novo"
    find "$novo" \( -name '__pycache__' -o -name '.DS_Store' -o -name '*.pyc' -o -name '*.bak' \) -prune -exec rm -rf {} + 2>/dev/null || true
    printf 'atlas %s\n' "${VERSAO:-sem-versao}" > "$novo/$MARCADOR"
    acao="instalada"
    if [ -e "$dest/$nome" ] || [ -L "$dest/$nome" ]; then
      if [ -f "$dest/$nome/$MARCADOR" ] || [ -f "$dest/$nome/$MARCADOR_LEGADO" ]; then
        acao="atualizada"
        rm -rf "$dest/$nome"
      else
        bak="$(mover_para_backup "$dest/$nome" "$nome")"
        acao="instalada (a anterior não era do Atlas e foi movida para $bak)"
      fi
    fi
    mv "$novo" "$dest/$nome"
    echo "  $acao: $dest/$nome"
  done
  for velha in "${ANTIGAS[@]}"; do
    if [ -e "$dest/$velha" ] || [ -L "$dest/$velha" ]; then
      bak="$(mover_para_backup "$dest/$velha" "$velha")"
      echo "  skill antiga substituída pelo conjunto video-*: $dest/$velha (backup em $bak)"
    fi
  done
done

echo
echo "Pronto. Suas preferências e clientes ($DADOS) não foram tocados."
if command -v python3 >/dev/null 2>&1; then
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
    || echo "AVISO: Python $(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])') encontrado; o Atlas precisa do Python 3.9 ou mais novo (python.org)."
else
  echo "AVISO: python3 não encontrado. O Atlas precisa do Python 3.9 ou mais novo (python.org)."
fi
if command -v node >/dev/null 2>&1; then
  [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)" -ge 22 ] \
    || echo "AVISO: para vídeo, o Atlas precisa do Node 22 ou mais novo (nodejs.org). A skill de vídeo ensina a atualizar."
else
  echo "AVISO: Node não encontrado. Só é necessário para vídeo (Node 22+); a skill de vídeo ensina a instalar."
fi
command -v ffmpeg >/dev/null 2>&1 || echo "AVISO: ffmpeg não encontrado. Só é necessário para vídeo; a skill de vídeo ensina a instalar."
echo
if perguntar "Posso adicionar um bloco de 3 linhas em ~/.claude/CLAUDE.md e ~/.codex/AGENTS.md para o assistente usar a skill 'atlas' nos seus pedidos?"; then
  for f in "${ARQUIVOS_BLOCO[@]}"; do aplicar_bloco "$f"; done
else
  echo "Bloco não adicionado (a skill 'atlas' ainda é encontrada pela descrição). Para adicionar depois: bash instalar.sh --sim"
fi
echo "Abra uma conversa nova no Claude Code ou no Codex para as skills aparecerem."
echo "Dica: use um só jeito de instalar (este script, 'npx skills add' ou o plugin). Misturar duplica as skills."
