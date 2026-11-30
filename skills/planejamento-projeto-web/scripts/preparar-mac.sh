#!/usr/bin/env bash
# Prepara um Mac para projetos web (React/Vite/Supabase/Vercel). Idempotente: só instala o que falta.
# Uso: bash preparar-mac.sh [--video] [--claude] [--codex] [--help]
#   --video   instala também ffmpeg, cmake e espeak-ng (skills de vídeo)
#   --claude  instala também o Claude Code (CLI)
#   --codex   instala também o Codex (CLI)
set -euo pipefail

QUER_CLAUDE=0; QUER_CODEX=0; QUER_VIDEO=0
for a in "$@"; do
  case "$a" in
    -h|--help) sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --video)  QUER_VIDEO=1 ;;
    --claude) QUER_CLAUDE=1 ;;
    --codex)  QUER_CODEX=1 ;;
    *) echo "Opção desconhecida: $a"; exit 2 ;;
  esac
done

[ "$(uname)" = "Darwin" ] || { echo "Este script é para macOS. No Windows use preparar-windows.ps1."; exit 2; }
passo() { printf '\n▶ %s\n' "$1"; }
tem()   { command -v "$1" >/dev/null 2>&1; }

# 1. Xcode Command Line Tools (traz o git da Apple e compiladores)
passo "Xcode Command Line Tools"
if xcode-select -p >/dev/null 2>&1; then
  echo "ok"
else
  xcode-select --install || true
  echo "Abriu uma janela de instalação. O USUÁRIO precisa clicar em Instalar, esperar terminar e rodar este script de novo."
  exit 1
fi

# 2. Homebrew
passo "Homebrew"
for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
  [ -x "$b" ] && eval "$("$b" shellenv)"
done
if tem brew; then
  echo "ok"
else
  if sudo -n true 2>/dev/null; then
    NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  else
    echo "O Homebrew pede a senha de administrador. Peça ao USUÁRIO para rodar no Terminal:"
    echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    echo "e depois rodar este script de novo."
    exit 1
  fi
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    [ -x "$b" ] && eval "$("$b" shellenv)"
  done
  if ! grep -q 'brew shellenv' "$HOME/.zprofile" 2>/dev/null; then
    echo "eval \"\$($(command -v brew) shellenv)\"" >> "$HOME/.zprofile"
  fi
fi

# 3. Ferramentas via Homebrew
instalar_brew() { # $1 = comando, $2 = fórmula
  passo "$1"
  if tem "$1"; then echo "ok"; else brew install "$2"; fi
}
instalar_brew git git
instalar_brew gh gh                        # GitHub CLI
instalar_brew python3 python               # estúdio (estudio.py)
# Supabase CLI: fórmula oficial do Homebrew; o tap supabase/tap é só plano B (exige "brew trust" no Homebrew novo)
passo "supabase"
if tem supabase; then echo "ok"; else
  brew install supabase || { brew tap supabase/tap; brew trust --formula supabase/tap/supabase 2>/dev/null || true; brew install supabase/tap/supabase; }
fi
if [ $QUER_VIDEO -eq 1 ]; then instalar_brew ffmpeg ffmpeg; instalar_brew cmake cmake; instalar_brew espeak-ng espeak-ng; fi  # vídeo: ffmpeg, whisper.cpp (cmake), voz grátis pt-BR (espeak-ng)

# 4. Node (22+; o Vite atual pede 20.19+ ou 22.12+)
passo "Node.js"
if [ -s "$HOME/.nvm/nvm.sh" ]; then set +u; . "$HOME/.nvm/nvm.sh" >/dev/null 2>&1 || true; set -u; fi
precisa_node=1
if tem node; then
  maior=$(node -v | sed 's/^v//; s/\..*//')
  [ "$maior" -ge 22 ] && precisa_node=0
fi
if [ $precisa_node -eq 1 ]; then brew install node; else echo "ok ($(node -v))"; fi

# 5. CLIs via npm
passo "Vercel CLI"
if tem vercel; then echo "ok"; else npm install -g vercel; fi

# 6. Agentes (opcional)
if [ $QUER_CLAUDE -eq 1 ]; then
  passo "Claude Code"
  if tem claude; then echo "ok"; else curl -fsSL https://claude.ai/install.sh | bash; fi
fi
if [ $QUER_CODEX -eq 1 ]; then
  passo "Codex"
  if tem codex; then echo "ok"; else npm install -g @openai/codex; fi
fi

passo "Verificação final"
bash "$(dirname "$0")/verificar.sh" || true

cat <<'EOF'

Falta o USUÁRIO fazer (o agente não consegue sozinho — no Claude Code, rode com "!" na frente):
  git config --global user.name "Seu Nome"      (se ainda não estiver configurado)
  git config --global user.email "voce@email.com"
  gh auth login
  supabase login
  vercel login
EOF
