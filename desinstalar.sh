#!/usr/bin/env bash
# Remove as skills do Atlas (pelo marcador .atlas/.pacote-estudio) de ~/.claude/skills e ~/.agents/skills
# e o bloco <!-- atlas:inicio --> ... <!-- atlas:fim --> de ~/.claude/CLAUDE.md e ~/.codex/AGENTS.md.
# NÃO toca em ~/.config/estudio (clientes, marcas, preferências, backups). Pergunta antes; --sim aceita tudo, --nao mantém o bloco.
# Uso: bash desinstalar.sh [--sim] [--nao]
exec bash "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/instalar.sh" --desinstalar "$@"
