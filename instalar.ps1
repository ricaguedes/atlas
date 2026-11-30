# Atlas: instala as skills para o Claude Code (~\.claude\skills) e o Codex (~\.agents\skills).
# - Substitui a versao anterior de cada skill do Atlas (marcada com .atlas ou .pacote-estudio).
# - Skill de mesmo nome que NAO veio do Atlas e a antiga "video-remotion" sao MOVIDAS (nunca apagadas) para
#   ~\.config\estudio\backup-skills\<nome>-AAAAMMDD-HHMM, fora da pasta de skills.
# - NAO toca nos clientes, marcas e preferencias (~\.config\estudio).
# - Pergunta (s/N) se pode adicionar um bloco de 3 linhas, entre <!-- atlas:inicio --> e <!-- atlas:fim -->, em
#   ~\.claude\CLAUDE.md e ~\.codex\AGENTS.md (cria o arquivo; se o bloco existe, substitui; faz .bak antes; nao toca no resto).
# Uso: powershell -ExecutionPolicy Bypass -File .\instalar.ps1 [-Sim] [-Nao] [-Desinstalar]
#   -Sim          responde "sim" a tudo, sem perguntar.
#   -Nao          instalar: nao mexe no CLAUDE.md/AGENTS.md. Desinstalar: mantem o bloco.
#   -Desinstalar  remove as skills do Atlas (marcador .atlas/.pacote-estudio) e o bloco (o desinstalar.ps1 chama isto).
param([switch]$Sim, [switch]$Nao, [switch]$Desinstalar)
$ErrorActionPreference = 'Stop'

$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$origem = Join-Path $aqui 'skills'
$home_ = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
$destinos = @((Join-Path $home_ '.claude\skills'), (Join-Path $home_ '.agents\skills'))
$antigas = @('video-remotion')
$marcador = '.atlas'
$marcadorLegado = '.pacote-estudio'
$dados = if ($env:ESTUDIO_DIR) { $env:ESTUDIO_DIR } else { Join-Path $home_ '.config\estudio' }
$backups = Join-Path $dados 'backup-skills'
$carimbo = Get-Date -Format 'yyyyMMdd-HHmm'


$versao = ''
$arqVersao = Join-Path $aqui 'VERSION'
if (Test-Path $arqVersao) { $versao = ' v' + (Get-Content $arqVersao -Raw).Trim() }
else {
    $manifesto = Join-Path $aqui '.claude-plugin\plugin.json'
    if (Test-Path $manifesto) { try { $versao = ' v' + (Get-Content $manifesto -Raw | ConvertFrom-Json).version } catch { } }
}
if (-not $Desinstalar) { Write-Host "Instalando o Atlas$versao..." }

# Remove pasta ou atalho sem seguir o atalho (Remove-Item -Recurse no PS 5.1 pode apagar o destino do atalho).
function Remover-Pasta($caminho) {
    if (-not (Test-Path $caminho)) { return }
    $item = Get-Item $caminho -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { cmd /c rmdir "`"$caminho`"" | Out-Null }
    else { Remove-Item $caminho -Recurse -Force }
}

# Move para backup-skills sem sobrescrever backup anterior. Devolve o caminho do backup.
function Mover-ParaBackup($alvo, $nome) {
    New-Item -ItemType Directory -Force -Path $backups | Out-Null
    $bak = Join-Path $backups "$nome-$carimbo"; $i = 1
    while (Test-Path $bak) { $bak = Join-Path $backups "$nome-$carimbo-$i"; $i++ }
    Move-Item $alvo $bak
    return $bak
}

$blocoIni = '<!-- atlas:inicio -->'
$blocoFim = '<!-- atlas:fim -->'
$blocoTxt = 'Atlas: para v' + [char]0x00ED + 'deo, site, app, logo/identidade visual, design, conte' + [char]0x00FA + 'do/redes sociais, fotos de produto, documentos comerciais, migra' + [char]0x00E7 + [char]0x00E3 + 'o ou aprender algo, use a skill `atlas` (ela encaminha para a skill certa). / For video, websites, apps, logo/brand identity, design, social content, product photos, business documents, migration or learning, use the `atlas` skill (it routes to the right one).'
$arquivosBloco = @((Join-Path $home_ '.claude\CLAUDE.md'), (Join-Path $home_ '.codex\AGENTS.md'))
$utf8 = New-Object System.Text.UTF8Encoding $false
$modo = if ($Sim) { 'sim' } elseif ($Nao) { 'nao' } else { 'pergunta' }

# Pergunta s/N. Sem terminal e sem -Sim, a resposta e "nao".
function Perguntar($texto) {
    if ($script:modo -eq 'sim') { return $true }
    if ($script:modo -eq 'nao') { return $false }
    $interativo = $true
    try { $interativo = -not [Console]::IsInputRedirected } catch { }
    if (-not $interativo) { Write-Host "  (sem terminal: respondi nao a: $texto; use -Sim para aceitar)"; return $false }
    $r = Read-Host "$texto [s/N]"
    return ($r -match '^(s|sim|y|yes)$')
}

function Gravar-ComBak($arq, $texto) {
    if (Test-Path $arq) {
        $bak = "$arq.atlas-$carimbo.bak"
        Copy-Item $arq $bak -Force
        Write-Host "  backup: $bak"
    }
    [IO.File]::WriteAllText($arq, $texto, $utf8)
}

function Aplicar-Bloco($arq) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $arq) | Out-Null
    $orig = if (Test-Path $arq) { [IO.File]::ReadAllText($arq) } else { '' }
    $nl = if ($orig.Contains("`r`n")) { "`r`n" } else { "`n" }
    $bloco = $blocoIni + $nl + $blocoTxt + $nl + $blocoFim
    $i = $orig.IndexOf($blocoIni, [StringComparison]::Ordinal)
    if ($orig.Trim().Length -eq 0) { $novo = $bloco + $nl }
    elseif ($i -ge 0) {
        $j = $orig.IndexOf($blocoFim, $i, [StringComparison]::Ordinal)
        if ($j -lt 0) { Write-Host "  AVISO: $arq tem o marcador de inicio sem o de fim; nao mexi nele."; return }
        $novo = $orig.Substring(0, $i) + $bloco + $orig.Substring($j + $blocoFim.Length)
        while ($true) {  # blocos repetidos depois do primeiro saem
            $k = $novo.IndexOf($blocoIni, $i + $bloco.Length, [StringComparison]::Ordinal)
            if ($k -lt 0) { break }
            $f = $novo.IndexOf($blocoFim, $k, [StringComparison]::Ordinal)
            if ($f -lt 0) { break }
            $novo = $novo.Substring(0, $k) + $novo.Substring($f + $blocoFim.Length)
        }
    } else {
        $sep = if ($orig.EndsWith("`n")) { $nl } else { $nl + $nl }
        $novo = $orig + $sep + $bloco + $nl
    }
    if ($novo -ceq $orig) { Write-Host "  ja atualizado: $arq" }
    else { Gravar-ComBak $arq $novo; Write-Host "  bloco gravado em: $arq" }
}

function Remover-Bloco($arq) {
    if (-not (Test-Path $arq)) { return }
    $orig = [IO.File]::ReadAllText($arq)
    $i = $orig.IndexOf($blocoIni, [StringComparison]::Ordinal)
    if ($i -lt 0) { return }
    $j = $orig.IndexOf($blocoFim, $i, [StringComparison]::Ordinal)
    if ($j -lt 0) { Write-Host "  AVISO: $arq tem o marcador de inicio sem o de fim; nao mexi nele."; return }
    $novo = $orig.Substring(0, $i) + $orig.Substring($j + $blocoFim.Length)
    if ($novo.Trim().Length -gt 0) { Gravar-ComBak $arq $novo; Write-Host "  bloco removido de: $arq" }
    else { Copy-Item $arq "$arq.atlas-$carimbo.bak" -Force; Remove-Item $arq -Force; Write-Host "  arquivo so tinha o bloco; removido (backup: $arq.atlas-$carimbo.bak)" }
}

if ($Desinstalar) {
    Write-Host 'Desinstalando o Atlas (as skills marcadas com .atlas ou .pacote-estudio)...'
    $achadas = @()
    foreach ($dest in $destinos) {
        if (-not (Test-Path $dest)) { continue }
        foreach ($d in Get-ChildItem $dest -Directory -Force) {
            if ($d.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }  # atalho: nao mexe
            if ((Test-Path (Join-Path $d.FullName $marcador)) -or (Test-Path (Join-Path $d.FullName $marcadorLegado))) { $achadas += $d.FullName }
        }
    }
    if ($achadas.Count -gt 0) {
        $achadas | ForEach-Object { Write-Host "  $_" }
        $conf = $modo; if ($modo -eq 'nao') { $modo = 'pergunta' }
        if (-not (Perguntar "Remover essas $($achadas.Count) pasta(s)?")) { Write-Host 'Nada removido.'; exit 0 }
        $modo = $conf
        foreach ($a in $achadas) { Remover-Pasta $a }
        Write-Host "  $($achadas.Count) pasta(s) removida(s)."
    } else { Write-Host '  nenhuma skill do Atlas encontrada.' }
    foreach ($f in $arquivosBloco) {
        if (-not ((Test-Path $f) -and ([IO.File]::ReadAllText($f).IndexOf($blocoIni, [StringComparison]::Ordinal) -ge 0))) { continue }
        if ($modo -ne 'nao' -and (Perguntar "Remover o bloco do Atlas de ${f}?")) { Remover-Bloco $f } else { Write-Host "  bloco mantido em $f" }
    }
    Write-Host ''
    Write-Host "Pronto. Clientes e preferencias ($dados) nao foram tocados."
    if (Test-Path $backups) { Write-Host "Backups de skills antigas continuam em $backups; para restaurar, mova a pasta de volta para ~\.claude\skills." }
    exit 0
}


if (-not (Test-Path $origem)) { Write-Error 'Pasta skills\ nao encontrada ao lado deste script.'; exit 1 }

foreach ($dest in $destinos) {
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    foreach ($pasta in Get-ChildItem $origem -Directory) {
        if (-not (Test-Path (Join-Path $pasta.FullName 'SKILL.md'))) { continue }
        $alvo = Join-Path $dest $pasta.Name
        $novo = Join-Path $dest ('.' + $pasta.Name + '.novo')
        Remover-Pasta $novo
        Copy-Item $pasta.FullName $novo -Recurse -Force
        Get-ChildItem $novo -Recurse -Force -Include '__pycache__', '.DS_Store', '*.pyc', '*.bak' |
            ForEach-Object { Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
        Set-Content -Path (Join-Path $novo $marcador) -Value ('atlas ' + $(if ($versao) { $versao.Trim() } else { 'sem-versao' })) -Encoding ASCII
        $acao = 'instalada'
        if (Test-Path $alvo) {
            if ((Test-Path (Join-Path $alvo $marcador)) -or (Test-Path (Join-Path $alvo $marcadorLegado))) {
                $acao = 'atualizada'
                Remover-Pasta $alvo
            } else {
                $bak = Mover-ParaBackup $alvo $pasta.Name
                $acao = "instalada (a anterior nao era do Atlas e foi movida para $bak)"
            }
        }
        Move-Item $novo $alvo
        Write-Host "  ${acao}: $alvo"
    }
    foreach ($velha in $antigas) {
        $p = Join-Path $dest $velha
        if (Test-Path $p) { $bak = Mover-ParaBackup $p $velha; Write-Host "  skill antiga substituida pelo conjunto video-*: $p (backup em $bak)" }
    }
}

Write-Host ''
Write-Host "Pronto. Suas preferencias e clientes ($dados) nao foram tocados."
$py = if (Get-Command python -ErrorAction SilentlyContinue) { 'python' } elseif (Get-Command py -ErrorAction SilentlyContinue) { 'py' } else { $null }
if (-not $py) {
    Write-Host 'AVISO: Python nao encontrado. O Atlas precisa do Python 3.9 ou mais novo (python.org). O comando e python (ou py).'
} else {
    & $py -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>$null
    if ($LASTEXITCODE -ne 0) { Write-Host 'AVISO: o Atlas precisa do Python 3.9 ou mais novo (python.org).' }
}
if (Get-Command node -ErrorAction SilentlyContinue) {
    $nodeMajor = [int]((node -p 'process.versions.node.split(".")[0]') 2>$null)
    if ($nodeMajor -lt 22) { Write-Host 'AVISO: para video, o Atlas precisa do Node 22 ou mais novo (nodejs.org).' }
} else {
    Write-Host 'AVISO: Node nao encontrado. So e necessario para video (Node 22+); a skill de video ensina a instalar.'
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Host 'AVISO: ffmpeg nao encontrado. So e necessario para video; a skill de video ensina a instalar.' }
Write-Host ''
if (Perguntar "Posso adicionar um bloco de 3 linhas em ~\.claude\CLAUDE.md e ~\.codex\AGENTS.md para o assistente usar a skill 'atlas' nos seus pedidos?") {
    foreach ($f in $arquivosBloco) { Aplicar-Bloco $f }
} else {
    Write-Host "Bloco nao adicionado (a skill 'atlas' ainda e encontrada pela descricao). Para adicionar depois: .\instalar.ps1 -Sim"
}
Write-Host 'Abra uma conversa nova no Claude Code ou no Codex para as skills aparecerem.'
Write-Host "Dica: use um so jeito de instalar (este script, 'npx skills add' ou o plugin). Misturar duplica as skills."
