# Remove as skills do Atlas (marcador .atlas/.pacote-estudio) de ~\.claude\skills e ~\.agents\skills
# e o bloco <!-- atlas:inicio --> ... <!-- atlas:fim --> de ~\.claude\CLAUDE.md e ~\.codex\AGENTS.md.
# NAO toca em ~\.config\estudio (clientes, marcas, preferencias, backups). Pergunta antes; -Sim aceita tudo, -Nao mantem o bloco.
# Uso: powershell -ExecutionPolicy Bypass -File .\desinstalar.ps1 [-Sim] [-Nao]
param([switch]$Sim, [switch]$Nao)
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $aqui 'instalar.ps1') -Desinstalar -Sim:$Sim -Nao:$Nao
