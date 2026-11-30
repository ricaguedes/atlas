# Mapear o fluxo e os consumidores

Leia quando for mexer em algo que mais de uma parte do sistema usa (tabela, coluna, função, rota, componente, cálculo). Só leitura: não altera nada.

1. **Índice primeiro:** o projeto tem mapa ou índice ("quem usa o quê", `docs/mapa/`, ADRs)? Leia o do domínio. Não tem: `grep -rn "<nome>"` no código, migrations, funções do banco, apps e integrações do mesmo repositório.
2. **Siga as setas até acabar:**
   - entrada: telas, rotas, botões, app, cron, webhook;
   - dados: hook/camada de dados, chamada de API, query;
   - backend: função, rota, função do banco (corpo atual, não o da migration antiga);
   - tabelas e colunas lidas e gravadas;
   - efeitos: gatilhos (e a ordem em que disparam), jobs, avisos (e-mail, mensagem, push), tempo real;
   - **outros consumidores** das mesmas tabelas/colunas/funções (relatórios, views, app, outra tela);
   - **regra duplicada**: o mesmo cálculo, status ou prazo em mais de um lugar.
3. Fluxo grande: divida em partes e mande agentes só de leitura em paralelo (`<skills>/estudio/references/metodo.md` §Frentes).

Entregue:

```
Fluxo: <entrada> → <dados> → <backend> → <tabelas> → <efeitos>
Consumidores: <arquivo:linha, por camada>
Regra duplicada: <onde> (→ a tarefa consolida)
Riscos: <o que quebra se mudar>; paginação/limite de linhas, fuso e data, permissão
Lacunas: <o que não deu para confirmar>
```
