#!/usr/bin/env bash
# Verifica as ferramentas e logins para projetos web (e, opcionalmente, vídeo).
# Uso: bash verificar.sh [--help]   (sai com código 1 se faltar ferramenta obrigatória)
# Obrigatórias: git, node 22+, npm, gh, supabase, vercel, python3. Opcionais: ffmpeg (vídeo), claude, codex.
# Avisa (sem falhar) se o projeto atual não tem as skills oficiais da fase 4.
set -u
case "${1:-}" in
  -h|--help) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
esac

for p in /opt/homebrew/bin /usr/local/bin "$HOME/.local/bin"; do
  [ -d "$p" ] && case ":$PATH:" in *":$p:"*) ;; *) PATH="$p:$PATH" ;; esac
done
# nvm (Node instalado via nvm não entra no PATH de shell não interativo)
if [ -s "$HOME/.nvm/nvm.sh" ]; then set +u; . "$HOME/.nvm/nvm.sh" >/dev/null 2>&1; set -u; fi

faltando=0
ok()    { printf '  ✅ %-14s %s\n' "$1" "$2"; }
falta() { printf '  ❌ %-14s %s\n' "$1" "$2"; faltando=1; }
aviso() { printf '  ⚠️  %-13s %s\n' "$1" "$2"; }

echo "Ferramentas:"
if [ "$(uname)" = "Darwin" ]; then
  if xcode-select -p >/dev/null 2>&1; then ok "xcode-clt" "instalado"; else falta "xcode-clt" "rode: xcode-select --install"; fi
  if command -v brew >/dev/null 2>&1; then ok "homebrew" "$(brew --version | head -1)"; else falta "homebrew" "rode preparar-mac.sh"; fi
fi
if command -v git >/dev/null 2>&1 && git --version >/dev/null 2>&1; then ok "git" "$(git --version)"; else falta "git" "não instalado"; fi
if command -v node >/dev/null 2>&1; then
  v=$(node -v); maior=${v#v}; maior=${maior%%.*}
  if [ "$maior" -ge 22 ]; then ok "node" "$v"; else falta "node" "$v (precisa 22+; use o LTS atual)"; fi
else falta "node" "não instalado"; fi
if command -v npm >/dev/null 2>&1; then ok "npm" "$(npm -v)"; else falta "npm" "não instalado"; fi
if command -v gh >/dev/null 2>&1; then ok "gh" "$(gh --version | head -1)"; else falta "gh" "GitHub CLI não instalado"; fi
if command -v supabase >/dev/null 2>&1; then ok "supabase" "$(supabase --version 2>/dev/null | head -1)"; else falta "supabase" "Supabase CLI não instalado"; fi
if command -v vercel >/dev/null 2>&1; then ok "vercel" "$(vercel --version 2>/dev/null | tail -1)"; else falta "vercel" "Vercel CLI não instalado"; fi
if command -v python3 >/dev/null 2>&1 && python3 --version >/dev/null 2>&1; then ok "python3" "$(python3 --version)"; else falta "python3" "não instalado (usado pelo estúdio)"; fi
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then ok "ffmpeg" "$(ffmpeg -version | head -1 | cut -d' ' -f1-3)"; else aviso "ffmpeg" "não instalado (só para vídeo: preparar-mac.sh --video)"; fi

if [ -d "/Applications/Google Chrome.app" ] || command -v google-chrome >/dev/null 2>&1 || command -v google-chrome-stable >/dev/null 2>&1; then ok "chrome" "instalado (rolar.mjs: vídeo H.264 no teste)"; else aviso "chrome" "não instalado (só site imersivo: o rolar.mjs precisa do Chrome para pintar vídeo)"; fi

echo "Agentes (pelo menos um):"
if command -v claude >/dev/null 2>&1; then ok "claude" "$(claude --version 2>/dev/null | head -1)"; else aviso "claude" "CLI não instalado (opcional: preparar-mac.sh --claude)"; fi
if command -v codex >/dev/null 2>&1; then ok "codex" "$(codex --version 2>/dev/null | head -1)"; else aviso "codex" "CLI não instalado (opcional: preparar-mac.sh --codex)"; fi

echo "Configuração e logins (o usuário faz):"
if [ -n "$(git config --global user.name 2>/dev/null)" ] && [ -n "$(git config --global user.email 2>/dev/null)" ]; then
  ok "git config" "$(git config --global user.name) <$(git config --global user.email)>"
else aviso "git config" "falta nome/e-mail: git config --global user.name \"...\" / user.email \"...\""; fi
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then ok "github" "logado"; else aviso "github" "rode: gh auth login"; fi
fi
if command -v supabase >/dev/null 2>&1; then
  if supabase projects list >/dev/null 2>&1; then ok "supabase" "logado"; else aviso "supabase" "rode: supabase login"; fi
fi
if command -v vercel >/dev/null 2>&1; then
  if vercel whoami >/dev/null 2>&1; then ok "vercel" "logado"; else aviso "vercel" "rode: vercel login"; fi
fi

echo "Skills oficiais no projeto (aviso, não bloqueia):"
if [ -f package.json ] || [ -d .git ]; then
  sem=""
  for s in supabase supabase-postgres-best-practices shadcn web-design-guidelines vercel-react-best-practices web-quality-audit; do
    [ -e ".agents/skills/$s" ] || [ -e ".claude/skills/$s" ] || sem="$sem $s"
  done
  if [ -z "$sem" ]; then ok "skills" "instaladas"; else aviso "skills" "faltam:$sem (rode os 'npx skills add' da fase 4 do SKILL.md)"; fi
else aviso "skills" "fora de um projeto: instale na fase 4, dentro do repositório novo"; fi

echo
if [ $faltando -eq 0 ]; then echo "Tudo pronto."; else echo "Falta instalar algo: rode o script de preparar o computador."; fi
exit $faltando
