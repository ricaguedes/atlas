# Prepara um Windows para projetos web (React/Vite/Supabase/Vercel). Idempotente: só instala o que falta.
# Uso (PowerShell): powershell -ExecutionPolicy Bypass -File preparar-windows.ps1 [-Video] [-Claude] [-Codex] [-Ajuda]
#   -Video   instala também o ffmpeg (skills de vídeo)
param([switch]$Video, [switch]$Claude, [switch]$Codex, [switch]$Ajuda)
$ErrorActionPreference = "Stop"
if ($Ajuda) { Get-Content $PSCommandPath -TotalCount 3 | ForEach-Object { $_ -replace '^# ?', '' }; exit 0 }

function Passo($t) { Write-Host "`n> $t" -ForegroundColor Cyan }
function Tem($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function AtualizarPath {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
              [Environment]::GetEnvironmentVariable("Path", "User")
}

if (-not (Tem winget)) {
  Write-Host "winget não encontrado. Peça ao USUÁRIO para instalar o 'Instalador de Aplicativo' (App Installer) pela Microsoft Store e rodar de novo."
  exit 1
}

function InstalarWinget($cmd, $id) {
  Passo $cmd
  if (Tem $cmd) { Write-Host "ok"; return }
  winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements
  AtualizarPath
}

InstalarWinget git    "Git.Git"
InstalarWinget gh     "GitHub.cli"
if ($Video) { InstalarWinget ffmpeg "Gyan.FFmpeg" }
InstalarWinget python "Python.Python.3.12"

Passo "Node.js"
$precisaNode = $true
if (Tem node) {
  $maior = [int]((node -v).TrimStart('v').Split('.')[0])
  if ($maior -ge 22) { $precisaNode = $false; Write-Host "ok ($(node -v))" }
}
if ($precisaNode) {
  winget install --id OpenJS.NodeJS.LTS -e --silent --accept-package-agreements --accept-source-agreements
  AtualizarPath
}

Passo "Supabase CLI (via Scoop)"
if (Tem supabase) { Write-Host "ok" } else {
  if (-not (Tem scoop)) {
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    Invoke-RestMethod -Uri https://get.scoop.sh | Invoke-Expression
    AtualizarPath
  }
  scoop bucket add supabase https://github.com/supabase/scoop-bucket.git
  scoop install supabase
}

Passo "Vercel CLI"
if (Tem vercel) { Write-Host "ok" } else { npm install -g vercel }

if ($Claude) {
  Passo "Claude Code"
  if (Tem claude) { Write-Host "ok" } else { Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression }
}
if ($Codex) {
  Passo "Codex"
  if (Tem codex) { Write-Host "ok" } else { npm install -g @openai/codex }
}

Passo "Verificação"
$lista = @("git","node","npm","gh","supabase","vercel","python"); if ($Video) { $lista += @("ffmpeg","ffprobe") }
foreach ($c in $lista) {
  if (Tem $c) { Write-Host "  OK    $c" } else { Write-Host "  FALTA $c (feche e abra o terminal e rode de novo)" -ForegroundColor Yellow }
}

Write-Host @"

Falta o USUÁRIO fazer (o agente não consegue sozinho):
  git config --global user.name "Seu Nome"      (se ainda não estiver configurado)
  git config --global user.email "voce@email.com"
  gh auth login
  supabase login
  vercel login
"@
