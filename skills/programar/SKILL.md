---
name: programar
description: 'Método para qualquer tarefa de código num projeto que já existe ou está sendo construído: feature, correção de bug, tela, API, banco, integração. Resolve na fonte certa, sem remendo, com o menor código que resolve e prova antes de dizer pronto. Use em "corrige", "adiciona", "muda a tela", "implementa", "refatora", "fix this bug", "add a feature", "implement". Não use para dúvida conceitual nem para migrar o que já funciona (skill migrar).'
---

# Programar

Base do pacote Atlas. Chamada direta: rode `python3 <skills>/estudio/scripts/estudio.py mostrar` antes. `<skills>` = pasta-mãe desta skill. Perguntar, dividir em agentes (modelo por papel) e provar: `<skills>/estudio/references/metodo.md`.

Objetivo: resolver na **fonte certa**, vendo o fluxo inteiro, com o **menor código** que resolve. Tarefa pequena e isolada (texto, cor, um campo) pula os passos 1–2.

## 1. Mapear antes de mexer

- Leia o `AGENTS.md`/`CLAUDE.md` do projeto (regras, design system, comandos de validação).
- Saia sabendo o caminho inteiro: tela → dados → API/função → tabelas → gatilhos/jobs/avisos → **todos os consumidores** (outras telas, app, integrações). Como achar: `references/mapear.md`.
- Fato se descobre no código; pergunte só o que é decisão do usuário.

## 2. Desenhar: fonte única, sem remendo

- A mesma regra em 2+ lugares? A tarefa vira **consolidar**: uma fonte, as cópias passam a chamá-la.
- Corrija a **causa**, não o sintoma: nada de `if` especial para o caso que deu erro, `try/catch` que engole, valor fixo para passar no teste.
- **Reaproveite** componente, hook, função ou lib que já existe; procure antes de criar.
- Dinheiro, prazo e status no banco; gravação de vários passos numa transação; tela só pela camada de dados.
- Tarefa média/grande: mostre o desenho em 3–6 linhas (arquivos, banco, consumidores afetados, como medir) antes de codar. Grande demais para uma sessão: plano em documento e etapas (`references/plano.md`).
- Trocar algo que já funciona (cálculo, rota, tela, provedor): skill `migrar` (nova ao lado + chave + paridade).

## 3. Implementar conciso

- O menor diff que resolve; nada de abstração, opção ou camada "para o futuro".
- Escreva como o código em volta: mesmos nomes, padrões e densidade de comentário. Comentário só para o porquê não óbvio.
- Apague o que ficou morto (código, import, flag, arquivo); não deixe versão antiga comentada.
- Arquivo grande que você toca: extraia por assunto num passo que **só move** código, depois mude.
- UI só com componentes e tokens do design system, nunca cor crua. Banco: migration versionada e idempotente; nada em produção sem o usuário pedir. Segredo só em variável de ambiente.
- Partes independentes: frentes em agentes paralelos, cada um com seus arquivos (`metodo.md` §Frentes).

## 4. Validar com prova

- Build + lint/tipos + testes dos pacotes tocados (confira que **rodaram**, não pularam).
- Teste o fluxo de verdade: abra a tela, chame a API, rode o SQL; web: `node <skills>/planejamento-projeto-web/scripts/olhar.mjs` quando houver tela.
- Bug: um teste que falhava antes e passa depois. Mediu algo no passo 2? Meça de novo.
- Usou agentes: confira o diff e a prova de **cada um** antes de resumir.

## 5. Revisor cético

Releia o diff como quem quer achar o erro (`references/revisar.md`): algum consumidor do passo 1 quebrou? Sobrou cópia da regra? Ficou código morto, `console.log`, TODO? Caso de borda (vazio, nulo, fuso, limite de paginação, permissão) sem teste? Tarefa crítica (segurança, dinheiro, dados): revisor forte separado.

## 6. Fechar

- Mudou um fluxo e o projeto tem mapa/documentação dele: atualize no mesmo trabalho.
- Resumo: **feito** (arquivos), **validado** (como, com números), **pendente** (deploy, migration, teste manual). Aprenda pela `estudio` só o que o usuário disse ou corrigiu.

## Armadilhas

- "Funciona na minha tela" sem olhar os outros consumidores: o bug aparece no app ou na integração.
- Corrigir o mesmo erro 3 vezes sem achar a causa: pare, volte ao passo 1 (`metodo.md` §Corrigir erro).
- Commit que mistura mover arquivo com mudar lógica: ninguém consegue revisar.
