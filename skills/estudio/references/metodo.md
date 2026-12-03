# Método de trabalho do pacote

As skills apontam para a seção (ex.: `metodo.md` §Verificar). Regra de ouro de uma skill vale mais que esta página.

## Perguntar

- Fato se descobre (arquivo, código, estúdio, logs); decisão se pergunta.
- Até 4 perguntas por rodada, com opções e a recomendada marcada ("sim" aceita a recomendada). Claude Code: opções clicáveis; Codex: numeradas.
- Pergunta que depende de outra fica para a rodada seguinte.
- "Tanto faz" ou "não sei": siga a recomendada e avise em 1 linha.
- Plano grande, ou o usuário pede para testar a ideia ("me sabatina", "grill me"): skill `sabatina` (responde sozinho o que dá e só pergunta a dúvida real).

## Decidir

Pare e pergunte **só** em:
1. ação irreversível ou que apaga (dado, arquivo do usuário, versão anterior);
2. segurança: segredo, permissão, dado pessoal;
3. efeito fora da máquina: publicar, enviar mensagem ou e-mail, deploy, migration em produção, gasto acima de 1,5× o estimado;
4. portão de aprovação de uma skill (roteiro, design system, GO da migração);
5. duas leituras do pedido que levam a resultados opostos;
6. plano tão quebrado que todo caminho seria chute.

No resto, decida e registre no arquivo de estado (`projeto.md`, `docs/PLANO.md`, runbook): `Decisão: o quê — por quê — custo se errado`.

## Etapas

Trabalho maior que uma sessão: etapas verticais (cada uma de ponta a ponta, testável, com sua dependência); preparação (acesso, ambiente, dados) primeiro; estado no arquivo de estado, não na conversa.

## Frentes

Partes independentes e subagentes disponíveis: uma frente por agente, em paralelo (sem subagentes: em sequência). **Não divida** se tocam o mesmo arquivo de estado (`edl.json`, `shotlist.json`, migration), se a causa de um erro é desconhecida ou se a ordem importa.
- Cada frente com arquivos próprios (lista de permitidos; em repositório, branch/worktree própria ou arquivos disjuntos).
- Prompt autossuficiente: objetivo, arquivos permitidos, contexto (trecho, nunca o histórico), como validar, o que devolver. O agente só sabe o que o prompt diz: liste **todas** as skills da etapa dele (não só a principal) e cole as regras do cliente que valem ali (saída do `estudio.py mostrar`: marca, termos, preferências); a skill que ficou fora do prompt não será seguida.
- Ao juntar: confira cada entrega (§Verificar), procure conflito, rode a validação inteira uma vez e olhe uma amostra à mão.

## Papéis

Delegue por papel; os nomes de modelo são o mapeamento de hoje.

| papel | força e esforço | hoje no Claude | hoje no Codex |
|---|---|---|---|
| planejar, arquitetura, revisor final, e tudo que é crítico: segurança, dinheiro, banco, auth, migração | forte, raciocínio alto | Opus | modelo maior, raciocínio alto |
| implementar com plano claro | intermediário, raciocínio médio | Sonnet | modelo menor, raciocínio médio |
| busca, leitura, tarefa mecânica | leve | Haiku | modelo menor, raciocínio baixo |

Implementação do intermediário passa sempre por revisor forte (§Revisor). Na dúvida se é crítico, é crítico. Sem escolha de modelo: mesmo papel, mesmo rigor.

## Verificar

Antes de afirmar, rode a prova agora e leia a saída. "Deve funcionar" = não verificado: diga o que falta provar.

| afirmação | prova exigida | não basta |
|---|---|---|
| vídeo pronto | `entrega.py` ok no arquivo final e `ffprobe` conferido | prévia aprovada, render sem erro |
| site ou tela pronta | build com saída 0 e a tela aberta e vista (celular e desktop) | build passou |
| erro corrigido | o sinal que estava vermelho ficou verde | "o código parece certo" |
| migração ok | paridade verde com volume, 0 SKIP | 0×0, teste pulado, novo comparado consigo |
| design aprovado | OK do usuário olhando a amostra | contraste com 0 falhas |
| frente de agente feita | diff, arquivos e stills conferidos por você | relatório do agente |
| preferência gravada | aparece no `estudio.py mostrar` | "anotei" |

Prove o **resultado pedido**, não uma etapa intermediária. Sem como observar: registre a lacuna no resumo.

## Revisor

Depois de implementar: revisor de contexto limpo (papel forte), só leitura. Recebe o pedido aprovado e o diff, arquivos ou stills; nunca o histórico. Responde em **pedido** (faltou, sobrou, diferente do aprovado) e **qualidade**, o mais grave primeiro, com arquivo:linha ou still, e "Limites" (o que não avaliou). Sem subagente: revise você, no mesmo formato.
Achado é hipótese: confira antes de corrigir; se estiver errado, anote o motivo e não corrija.

## Corrigir erro

- Antes de mexer, um sinal passa/falha vermelho neste erro (comando, teste, still, consulta).
- Causa raiz, corrigida na fonte (script, JSON, componente), nunca remendo na saída. Uma mudança por vez; rode o sinal de novo.
- 3 tentativas sem sucesso: pare, repense e mostre ao usuário o que tentou.

## Resumo final

Três blocos curtos: **Feito** · **Validado** (comando e resultado, ou "não validado: motivo") · **Pendente** (deploy, chave, teste não rodado, decisão do usuário). Por último, a linha `Aprendi:` se algo foi gravado (skill `estudio`, seção Aprender).
