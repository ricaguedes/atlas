---
name: criar-skill
description: 'Cria uma skill nova para o usuário ou adiciona uma skill existente (GitHub, zip, pasta) ao Atlas, com revisão de segurança, validação e registro no catálogo, para o Claude/Codex passar a usá-la sozinho. Use em "cria uma skill", "nova skill", "adiciona/instala essa skill", "automatiza isso que eu sempre faço", "remove a skill X", "skill creator", "add/install a skill". Não use para editar as skills do próprio Atlas.'
---

# Criar ou adicionar skill

Base do pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes. `<skills>` = pasta-mãe desta skill; script: `python3 <skills>/criar-skill/scripts/skill.py` (`--help`).

## Regras de ouro

1. Skill do usuário fica **fora** do pacote: instalada sem o marcador `.atlas` e registrada em `~/.config/estudio/skills.md`. Atualizar o Atlas não a toca; o `mostrar` lista e o portal `atlas` encaminha.
2. Nunca edite nem substitua skill do Atlas (o script recusa nome igual). Melhoria nelas: `estudio.py propor "…"` ou issue no GitHub.
3. Skill de terceiros roda código no computador: **leia todos os arquivos** antes de instalar e mostre ao usuário o que ela executa, acessa (rede, arquivos) e pede. Credencial só por variável de ambiente, nunca no chat.
4. Mesmo padrão das skills do pacote: concisa, sem remendo, `SKILL.md` ≤150 linhas, references ≤5 e ≤200, description ≤500 caracteres em 3ª pessoa com o quê + quando + gatilhos PT/EN, **sem resumir o fluxo**.
5. Instalada só depois de `validar` sem erro e com o OK do usuário.
6. **Concisa:** só o que o modelo não sabe sozinho (números, comandos, caminhos, decisões, armadilhas vividas). Sem exemplo óbvio, sem "por quê" longo, sem repetir regra em dois lugares. Meta de skill do usuário: `SKILL.md` ≤80 linhas.
7. **Sem remendo:** melhorar = reescrever a seção no lugar; regra nova que contradiz a antiga substitui a antiga. Nunca "Nota:", "Atualização:", "Além disso" no fim.

## Criar do zero

1. **Entrevista** (até 4 perguntas por vez, com opções e a recomendada marcada; método em `<skills>/estudio/references/metodo.md`): o que a skill faz e o resultado final; **frases reais** que o usuário diria para pedir; entradas e saídas (arquivos, onde gravar); passos; o que nunca fazer; um exemplo real recente. O que dá para descobrir sozinho (arquivos, ferramentas instaladas), descubra.
2. Já existe skill do Atlas que faz isso? Diga e encaminhe; não duplique.
3. `skill.py novo <nome>` cria o esqueleto (nome em minúsculas e hífens). Preencha o `SKILL.md` do modelo: regras, passos, armadilhas; detalhe pesado em `references/` com "leia quando"; passo mecânico vira script testado em `scripts/` (com `--help`).
4. Escreva 3 frases que **devem** disparar e 2 parecidas que **não devem**; confira que a description cobre as 3 e exclui as 2. Com a skill `skill-creator` da Anthropic disponível, use-a para medir disparo e comparar com/sem a skill.
5. Releia como quem corta: tire 30% (exemplos óbvios, frases de transição, o que o modelo já sabe). `skill.py validar <pasta>` (avisa remendo e tamanho) → mostre o resumo ao usuário → com OK, `skill.py instalar <pasta> --quando "<1 frase de quando usar>"`.
6. Teste de verdade: peça algo como o usuário pediria numa conversa nova, ou simule seguindo só o `SKILL.md`; corrija o que travar.

## Adicionar uma existente

1. `skill.py instalar <url-git|arquivo.zip|pasta> --simular` (repo com várias skills: `URL#caminho/da/skill`): baixa para área temporária, valida e lista trechos de risco (também `skill.py revisar <pasta>`).
2. **Leia** o `SKILL.md`, as references e todos os scripts. Resuma ao usuário: o que faz, o que executa, rede, arquivos fora da pasta, chaves pedidas, licença (sem licença = só uso pessoal; não redistribua).
3. Recuse e explique se houver: envio de dados ou variáveis de ambiente para fora, leitura de chaves/credenciais do computador, `curl | sh` de origem desconhecida, código ofuscado, pedido de senha no chat.
4. Nome colide com o Atlas ou com outra skill do usuário: `--nome <outro>` (o script ajusta o `name`).
5. Com o OK: `skill.py instalar <origem> [--nome N] --quando "…"`; se o script apontou riscos que o usuário aceitou depois de ler, acrescente `--aceito-riscos`.
6. Skill instalada por `npx skills add` ou plugin: registre só o catálogo (`skill.py instalar <pasta instalada>` aponta a mesma pasta) ou peça ao usuário um jeito só de instalar, para não duplicar.

## Melhorar, listar, remover

- Melhorar uma skill do usuário: na cópia de origem (não a instalada), **reescreva a seção** que muda, `validar`, `instalar` de novo (substitui).
- `skill.py listar`; `skill.py remover <nome>` move para `~/.config/estudio/backup-skills/` e tira do catálogo.

## Entrega

Caminho da skill, a frase de quando usar (como ficou no catálogo), as 3 frases de teste e: **"abra uma conversa nova para ela aparecer"**. Aprenda pela `estudio` só o que o usuário disse sobre o jeito de trabalhar.

## Armadilhas

- Description que resume os passos: o modelo segue o resumo e pula o corpo. Diga o quê e quando, não o como.
- Skill que tenta fazer tudo: uma tarefa por skill; o portal `atlas` encaminha entre elas.
- Instalar a mesma skill por dois caminhos (script + plugin/npx) duplica o disparo.
