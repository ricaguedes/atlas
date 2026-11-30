# Método de trabalho do pacote

Sem gatilho próprio: as skills apontam para a seção (`<skills>/estudio/references/metodo.md` §Verificar). Regra de ouro de uma skill vale mais que esta página.

## Perguntar

- Fato se descobre (arquivo, código, estúdio, logs). Decisão se pergunta.
- Até 4 perguntas por rodada, cada uma com opções e a recomendada marcada, redigida para "sim" aceitar a recomendada. Claude Code: opções clicáveis; Codex: numeradas.
- A rodada leva só o que já dá para responder; a pergunta que depende de outra fica para a próxima.
- "Tanto faz" ou "não sei": siga a recomendada e avise em 1 linha.

## Decidir

Pare e pergunte **só** em:
1. ação irreversível ou que apaga (dado, arquivo do usuário, versão anterior);
2. segurança: segredo, permissão, dado pessoal;
3. efeito fora da máquina: publicar, enviar mensagem ou e-mail, deploy, migration em produção, gasto acima de 1,5× o estimado;
4. portão de aprovação de uma skill (roteiro, design system, GO da migração);
5. duas leituras do pedido que levam a resultados opostos;
6. plano tão quebrado que todo caminho seria chute.

No resto, decida e registre no arquivo de estado do trabalho (`projeto.md`, `docs/PLANO.md`, runbook): `Decisão: o quê — por quê — custo se errado`.

## Etapas

Trabalho que não cabe numa sessão vira etapas verticais: cada uma entrega algo de ponta a ponta e testável e diz de qual depende. Preparação (acesso, ambiente, dados) primeiro. O estado de cada etapa fica no arquivo de estado, não na conversa.

## Frentes

Partes independentes com subagentes disponíveis: uma frente por agente, em paralelo. **Não divida** quando as partes tocam o mesmo arquivo de estado (`edl.json`, `shotlist.json`, migration), quando a causa de um erro ainda é desconhecida ou quando a ordem importa.
- Cada frente com arquivos próprios (lista de permitidos; em repositório, branch/worktree própria ou arquivos disjuntos).
- Prompt autossuficiente (o agente não vê a conversa): objetivo, arquivos permitidos, contexto necessário (trecho, nunca o histórico), skill a seguir, como validar, o que devolver.
- Ao juntar: confira cada entrega (§Verificar), procure conflito, rode a validação inteira uma vez e olhe uma amostra à mão.
- Sem subagentes: a mesma divisão, em sequência.

## Papéis

Delegue por papel, não por nome de modelo. Os nomes da tabela são o mapeamento de hoje; troque-os quando os modelos mudarem.

| papel | força e esforço | hoje no Claude | hoje no Codex |
|---|---|---|---|
| planejar, arquitetura, revisor final, e tudo que é crítico: segurança, dinheiro, banco, auth, migração | forte, raciocínio alto | Opus | modelo maior, raciocínio alto |
| implementar com plano claro | intermediário, raciocínio médio | Sonnet | modelo menor, raciocínio médio |
| busca, leitura, tarefa mecânica | leve | Haiku | modelo menor, raciocínio baixo |

- Implementação feita pelo intermediário passa sempre por revisor forte (§Revisor).
- Na dúvida se é crítico, trate como crítico.
- Sem escolha de modelo no ambiente: mesmo papel, mesmo rigor.

## Verificar

Antes de afirmar, rode a prova agora e leia a saída. "Deve funcionar" e "parece certo" = não verificado: diga o que falta provar.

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

Depois de implementar, um revisor de contexto limpo (papel forte), só leitura. Recebe o pedido aprovado e o diff, os arquivos ou os stills; nunca o histórico. Responde em duas colunas: **pedido** (faltou, sobrou, diferente do aprovado) e **qualidade**; o mais grave primeiro, com arquivo:linha ou still; e "Limites" (o que não avaliou). Sem subagente: revise você, no mesmo formato.
Achado do revisor é hipótese: confira no arquivo ou no still antes de corrigir. Se estiver errado, anote o motivo e não corrija.

## Corrigir erro

- Antes de mexer, tenha um sinal passa/falha que fica vermelho neste erro (comando, teste, still, consulta).
- Ache a causa raiz e corrija na fonte (script, JSON, componente), nunca com remendo na saída.
- Uma mudança por vez; rode o sinal de novo.
- 3 tentativas sem sucesso: pare, repense o desenho e mostre ao usuário o que tentou.

## Resumo final

Três blocos curtos: **Feito** · **Validado** (comando e resultado, ou "não validado: motivo") · **Pendente** (deploy, chave, teste não rodado, decisão do usuário). Por último, a linha `Aprendi:` se algo foi gravado (skill `estudio`, seção Aprender).
