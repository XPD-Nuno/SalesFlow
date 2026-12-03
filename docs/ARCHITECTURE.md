# Arquitetura do SalesFlow (QuoteGround)

O produto no repositório chama-se **QuoteGround**. As pull requests ainda abertas usam **SalesFlow** como nome do serviço HTTP: cabeçalho `X-SalesFlow-Key`, contentor `salesflow` e variável `SALESFLOW_API_KEY`. Este documento separa o que está integrado em `main` (commit `b6d563d`) do estado alvo dessas PRs. Não há identificadores de tenant, de empresa nem endereços reais de caixa de correio.

O motor de orçamentação é Python (`poc/`). O modelo só vê linhas já obtidas no ERP. Preço, stock, prazo e especificações que não venham dessa consulta não são inventados. Ninguém neste desenho envia a proposta ao cliente: o comercial revê e envia.

**Estado actual.** Depois de estes três desenhos terem sido feitos, as PRs #2 a #7 e a #11 foram fundidas em `main`: o n8n agenda `POST /poll-once`, o dedupe é persistente, a API exige `X-SalesFlow-Key`, existe o Compose com Caddy e o modo local sem administrador. Os desenhos 1 e 2 descrevem o poller de antes dessas PRs e o 3 descreve o que entretanto passou a ser o caminho agendado. A secção 4 acrescenta o modo por eventos, que é posterior. Os PNG não foram refeitos.

Os três primeiros desenhos abaixo estão também em PNG em `docs/diagrams/`. O grafo que os sustentou está em `docs/graph/`.

## 1. Visão geral — integrado em main

O caminho operacional é o poller Python. Lê a caixa dedicada pelo Microsoft Graph, corre `poc/pipeline.py` e devolve um correio interno ao comercial que reencaminhou o pedido. O FastAPI (`mvp/api.py`) expõe `POST /draft` e `POST /process-forward` sem chave de API e sem envio. O Streamlit (`mvp/app.py`) é um banco de trabalho: cola texto, mostra o rascunho e não envia correio.

O Business Central é a fonte de preço, stock e imagem. A imagem é contexto visual; não prova preço nem especificação. A OpenAI redige o rascunho citado. Se o modelo falhar ou for rejeitado pela validação, a tabela HTML sai na mesma a partir das linhas do ERP.

O n8n, em `main`, não agenda este poller. `n8n/workflow.json` é o harness histórico com CSV. `n8n/workflow_live.json` repete parte do pipeline em JavaScript e está documentado como não produtivo. O LangSmith (`evaluation/run_langsmith.py`) avalia os critérios C1–C4 fora do pedido; o alojamento remoto só entra se houver chave de API.

![Visão geral dos componentes integrados em main](diagrams/01-visao-geral.png)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "nodeSpacing": 36, "rankSpacing": 70, "htmlLabels": true}, "theme": "neutral"}}%%
flowchart LR
  Cliente["Cliente"] -->|RFQ| Comercial["Comercial"]
  Comercial -->|reencaminha| Caixa["Caixa dedicada"]
  Caixa --> Graph["Microsoft Graph"]
  Graph -->|mensagens novas| Poller["Poller Python"]
  Poller --> Pipeline["Pipeline Python"]
  API["FastAPI<br/>sem chave, sem envio"] --> Pipeline
  UI["Streamlit<br/>sem envio"] --> Pipeline
  Entra["Grupo Entra ID"] -->|autoriza ou recusa| Pipeline
  Pipeline -->|preço, stock, imagem| BC["Business Central"]
  Pipeline -->|rascunho citado| OAI["OpenAI"]
  Pipeline -->|compõe o interno| Poller
  Poller -->|só ao comercial| Graph
  Graph -->|proposta para revisão| Comercial
  Comercial -->|envio manual| Cliente
  N8N["n8n harness<br/>não operacional"] -.-> Pipeline
  LS["LangSmith<br/>avaliação"] -.-> Pipeline
```

## 2. Sequência de um RFQ — integrado em main

Um cliente pede cotação. O comercial reencaminha para a caixa dedicada. `python -m poc.mailbox_service` fica em ciclo (`run_forever`, intervalo por omissão 60 segundos, ficheiro de paragem em `data/`). Em cada volta, a deduplicação é um conjunto em memória: um reinício esquece o que já viu. A classe `ProcessedStore` já sabe gravar um ficheiro, mas o ciclo contínuo não lhe passa caminho.

Antes de qualquer consulta ao ERP, `validate_intake` confirma a caixa, a pertença ao grupo autorizado (falha fechada se o Graph de membros não responder), o duplicado e o loop do próprio correio interno. Convidados ficam de fora. Seguem-se anexos, classificação e extracção de referências de artigo. Sem referência explícita não há pesquisa por descrição. Com referências, `lookup_live` lê o Business Central. O rascunho da OpenAI é validado contra essas linhas. `poc/send_guard.py` volta a verificar o destinatário imediatamente antes do envio interno. O comercial recebe a proposta ou a recusa e decide o que segue para o cliente.

O diagrama é o caminho em que a mensagem é aceite e o catálogo devolve linhas. Recusa, duplicado, referência em falta e falha do modelo não acrescentam setas: nesses casos o ERP ou o modelo ficam de fora e, quando há correio, ele continua a ser só interno.

![Sequência desde o correio até à revisão humana](diagrams/02-sequencia-rfq.png)

```mermaid
%%{init: {"theme": "neutral", "sequence": {"actorMargin": 28, "messageMargin": 28, "wrap": true, "width": 180}}}%%
sequenceDiagram
  autonumber
  actor Cliente
  actor Comercial
  participant Caixa as Caixa dedicada
  participant Graph as Microsoft Graph
  participant Poll as mailbox_service
  participant Pipe as pipeline
  participant BC as Business Central
  participant LLM as OpenAI

  Cliente->>Comercial: Pedido de cotação
  Comercial->>Caixa: Reencaminha o RFQ
  loop Ciclo contínuo, dedupe em memória
    Poll->>Graph: Lista mensagens novas
    Graph-->>Poll: Mensagem
    Poll->>Pipe: Valida caixa, grupo, duplicado e loop
    Pipe->>Pipe: Classifica e extrai referências
    Pipe->>BC: Consulta artigos, preço, stock e imagem
    BC-->>Pipe: Linhas verificadas
    Pipe->>LLM: Pede rascunho só com essas linhas
    LLM-->>Pipe: JSON citado
    Pipe->>Pipe: Valida o rascunho e compõe o HTML
    Poll->>Graph: Envia correio interno só ao comercial
    Poll->>Graph: Marca a mensagem como processada
  end
  Graph-->>Comercial: Proposta para revisão humana
  Comercial->>Cliente: Envio manual, se o comercial decidir
```

## 3. Estado alvo — n8n orquestrador, ainda não integrado

**Este desenho não está em `main`.** Descreve a pilha de pull requests abertas, lida nos ramos e não executada aqui. Não houve deploy, `docker compose up` nem activação no n8n. Os workflows novos nascem com `active: false`.

A ordem, da base até ao topo, é a das PRs:

| PR | Assenta em | O que entra no alvo |
|---|---|---|
| [#7](https://github.com/XPD-Nuno/SalesFlow/pull/7) | `main` | O log do poll deixa de ser versionado. O caminho segue `QUOTEGROUND_MAILBOX_LOG`. |
| [#5](https://github.com/XPD-Nuno/SalesFlow/pull/5) | #7 | Dedupe persistente em ficheiro JSON e novas tentativas de envio interno, com limite (omissão 3). Uma rejeição do send guard é terminal. O identificador fica gravado antes de marcar a mensagem como lida. Se o envio Graph falhar, a mensagem não é marcada como lida. |
| [#6](https://github.com/XPD-Nuno/SalesFlow/pull/6) | #5 | Todas as rotas excepto `GET /health` exigem `X-SalesFlow-Key` (`SALESFLOW_API_KEY`). Sem variável, a API responde 401. `POST /poll-once` corre um ciclo, com lock para não sobrepor polls, e devolve só `status` e `error_category`. |
| [#4](https://github.com/XPD-Nuno/SalesFlow/pull/4) | #6 | Docker Compose: `salesflow` (FastAPI na rede privada, volume de dedupe), `n8n` 1.123.89 e Caddy 2.10.2. Só as portas 80 e 443 ficam públicas. `GET /health` passa a incluir `ready.bc`, `ready.graph` e `ready.openai`, sem valores de credenciais. |
| [#2](https://github.com/XPD-Nuno/SalesFlow/pull/2) | #4 | O n8n deixa de reimplementar o pipeline. Agenda `POST /poll-once` de 5 em 5 minutos nos dias úteis, expressão `*/5 8-18 * * 1-5`, fuso `Europe/Lisbon`. Timeout de 120 segundos e 3 tentativas espaçadas de 5 segundos. Um nó IF alerta quando o estado é `internal_email_failed` ou `technical_failure`. Outro workflow trata a falha de execução. O correio de alerta usa um domínio de exemplo (`example.test`) e uma credencial SMTP placeholder. |
| [#3](https://github.com/XPD-Nuno/SalesFlow/pull/3) | #2 | O ciclo infinito do Python sai. `python -m poc.mailbox_service` faz um único poll e termina, para não haver dois agendadores. |

O Python continua a ser o único motor de orçamentação. O n8n só agenda e alerta. O Streamlit não entra no Compose: permanece um banco local. O contentor de API escuta em `0.0.0.0` e `$PORT`. O volume do dedupe é `salesflow-dedupe`, montado em `/var/lib/salesflow`.

![Estado alvo com n8n a orquestrar, ainda não integrado](diagrams/03-estado-alvo.png)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "nodeSpacing": 28, "rankSpacing": 48, "htmlLabels": true}, "theme": "neutral"}}%%
flowchart TB
  Aviso["Ainda não integrado em main"]
  style Aviso fill:#fff3cd,stroke:#b86e00,stroke-width:2px

  subgraph deploy ["Alvo das PRs 7, 5, 6, 4, 2 e 3"]
    Internet["Internet"] --> Caddy["Caddy: portas 80 e 443, TLS e auth básica"]
    Caddy --> N8N["n8n 1.123.89, único serviço público, workflows por activar"]
    Cron["Agenda: 5 em 5 min, dias úteis 08h-18h, Europe/Lisbon"] --> N8N
    N8N -->|"POST /poll-once, cabeçalho X-SalesFlow-Key, 120 s, 3 tentativas"| API["FastAPI salesflow na rede privada"]
    API --> Dedupe[("Dedupe JSON persistente")]
    N8N -->|estado internal_email_failed ou technical_failure| Alerta["Alerta de correio em example.test"]
    N8N -->|falha de execução| Erro["Workflow de erro"]
    Erro --> Alerta
  end

  Aviso -.-> Internet
  API --> Graph["Microsoft Graph: ler, enviar interno e marcar"]
  API --> BC["Business Central: preço e stock"]
  API --> OAI["OpenAI: rascunho citado"]
  Graph -->|proposta para revisão| Comercial["Comercial"]
  Comercial -->|envio manual| Cliente["Cliente"]
```

## Como o grafo foi usado

O Graphify 0.9.97 correu com `graphify update .` (só AST, sem modelo) sobre `b6d563d`: 1071 nós, 2019 arestas, 94% extraídas. Os nós mais ligados do motor são `process_message()`, `BusinessCentralClient` e `compose_internal_email()`. O caminho mais curto que a ferramenta desenha de `GraphReceiver` até `BusinessCentralClient` passa por um import de higienização HTTP, não pela consulta de artigos. A consulta foi confirmada no código: `run_once` chama `process_message`, que chama `lookup_live`.

## O que estes desenhos não dizem

- As PRs #7, #5, #6, #4, #2 e #3 não estão fundidas. O diagrama 3 é um alvo.
- Não foi feito deploy nem foi levantado o Compose.
- O n8n actual não substitui o poller Python.
- Não há envio autónomo ao cliente em nenhum dos dois desenhos.

## 4. Modo por eventos — uma mensagem de cada vez

O dono quer que, assim que chega um correio à caixa dedicada, o pedido de cotação seja tratado com o Business Central. O motor é o mesmo (`poc/pipeline.py`); muda só o que o dispara. Em vez de varrer a caixa, o disparador diz **qual** mensagem: o id do Graph.

Há três disparadores e um só caminho de processamento:

| Disparador | Onde corre | O que chama |
|---|---|---|
| n8n pergunta ao Graph, de minuto a minuto, que mensagens estão por ler (`n8n/workflow_local_events.json`) | PC Windows, sem Docker, sem URL público | `POST /process-mailbox-message`, uma vez por mensagem |
| O Graph envia uma change notification quando a mensagem é criada | VPS, atrás do Caddy | `POST /graph-notifications` |
| n8n agenda a varredura de 5 em 5 minutos (`n8n/workflow_orchestrator.json`) | qualquer um; mantém-se como alternativa e rede de segurança | `POST /poll-once` |

`poc/mailbox_process.py` vai buscar a mensagem ao Graph pelo id, constrói a `IncomingMessage` e entrega-a ao mesmo `process_message` do poller. O envio do correio interno, a marca de lido e as novas tentativas limitadas são a mesma função (`deliver_outcome` em `poc/mailbox_service.py`) que o poller usa.

**Idempotência.** A chave de dedupe é a do `ProcessedStore` (`iid:<internetMessageId>`). O pipeline grava-a antes de enviar, por isso uma segunda chamada para a mesma mensagem devolve `duplicate_skipped` e não chega ao Business Central nem ao envio. Um bloqueio no processo da API (`pipeline_lock`) serializa os poll e os eventos, para que duas chamadas simultâneas não passem as duas pela verificação do dedupe. Uma falha de envio esquece a chave mas conta a tentativa, com o mesmo limite que o poller (`QUOTEGROUND_SEND_RETRY_LIMIT`). O bloqueio vale por processo: a API corre com um só worker do uvicorn.

**Notificações do Graph (VPS).** `POST /graph-notifications` responde ao `validationToken`, verifica o `clientState` de cada notificação em tempo constante e responde `202` de imediato. A cotação corre depois, em segundo plano, porque o Graph espera uma resposta em poucos segundos. Esta rota é a única exposta ao exterior que dispensa `X-SalesFlow-Key`: o Graph não a consegue enviar. O Caddy só encaminha `POST /graph-notifications`; tudo o resto no domínio público continua atrás do login do n8n. A subscrição da caixa expira em menos de três dias; `n8n/workflow_graph_renew.json` chama `POST /graph-subscription/renew` todos os dias. Eventos de ciclo de vida (`reauthorizationRequired`, `subscriptionRemoved`, `missed`) renovam a subscrição ou fazem uma varredura.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "nodeSpacing": 30, "rankSpacing": 50, "htmlLabels": true}, "theme": "neutral"}}%%
flowchart TB
  Mail["Correio chega à caixa dedicada"] --> Graph["Microsoft Graph"]

  subgraph local ["PC Windows, sem Docker"]
    N8Nl["n8n: de minuto a minuto lista não lidas"] -->|"POST /process-mailbox-message, um id"| API
  end
  subgraph vps ["VPS"]
    Caddy["Caddy: só POST /graph-notifications"] -->|"202 e segundo plano"| API
    Renew["n8n: renova a subscrição todos os dias"] -->|"POST /graph-subscription/renew"| API
  end
  Sweep["n8n: /poll-once de 5 em 5 min, alternativa"] --> API

  Graph -->|"mensagens não lidas"| N8Nl
  Graph -->|"change notification, clientState"| Caddy

  API["FastAPI salesflow"] --> Lock["Bloqueio do pipeline e dedupe persistente"]
  Lock --> Pipeline["process_message, o mesmo pipeline"]
  Pipeline -->|preço, stock, imagem| BC["Business Central"]
  Pipeline -->|rascunho citado| OAI["OpenAI"]
  Pipeline -->|"correio interno, só ao comercial"| Graph
  Graph -->|proposta para revisão| Comercial["Comercial"]
  Comercial -->|envio manual| Cliente["Cliente"]
```

Limites deste desenho:

- Ainda não correu contra uma caixa real. Os testes usam adaptadores de Graph, Business Central e OpenAI simulados.
- A subscrição só funciona com HTTPS público e um certificado válido. No PC local não se usa.
- O envio ao cliente continua a ser manual em todos os modos.
