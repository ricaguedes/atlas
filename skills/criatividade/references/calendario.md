# Temporadas, datas próprias e banco de ideias

Leia quando a ideia é para uma data ou época, e ao fechar a sessão (registro). Calendário de posts, cadência e pilares são da skill `conteudo`: aqui só se decide **qual ideia** ocupa cada fase da temporada.

## Fases de uma temporada

A temporada vem do estúdio (`estudio.py temporada listar`; falta: `temporada criar "<nome>" --inicio AAAA-MM-DD --fim AAAA-MM-DD`, confirmando o ano). Distribua as peças do conceito escolhido em 3 fases, contadas a partir do dia da data:

| fase | quando | papel da ideia |
|---|---|---|
| aquecer | −21 a −8 dias | apresentar o conceito, provocar, abrir encomendas ou lista |
| pico | −7 a 0 | oferta, prova, urgência **verdadeira**, ação offline |
| pós | +1 a +7 | agradecer, bastidor, conteúdo dos clientes, ponte para a próxima data |

Datas movíveis (Páscoa, Carnaval, Dia das Mães = 2º domingo de maio, Dia dos Pais = 2º domingo de agosto): confira o ano antes de gravar.

## Datas próprias do cliente

Datas comerciais estão lotadas. Proponha 1–2 **datas próprias** por ano, tiradas dos fatos do cliente: fundação, primeiro produto, estação do produto, um ritual da casa ("Semana do Conserto", "Dia do Cliente Antigo"). São ativo de marca barato. Se o usuário aprovar, viram temporada no estúdio (`temporada criar`).

## Banco de ideias

- O banco é a pasta `<pasta do trabalho>/ideias/`: cada sessão guarda as 30–50 ideias, os clichês e os 3 conceitos (escolhido e não escolhidos) no `ideias.json`.
- Antes de gerar para uma data, leia as sessões anteriores do mesmo cliente: conceito não escolhido de outra temporada pode voltar (cite o arquivo de origem); `cliches` antigos continuam proibidos; o que já foi usado não repete.
- Ao fechar: `estudio.py entregue "criatividade <tema> <caminho do ideias.json>"`. Escolha do usuário com motivo ("prefere o ousado", "nunca humor com mãe"): `aprender cliente criatividade.<chave> "<valor>" --candidata` (regras de quando gravar: skill `estudio`).
- Resultado depois de publicado (números que o usuário colar): análise da skill `conteudo`; anote no `ideias.md` da sessão, em 1 linha, o que funcionou.
