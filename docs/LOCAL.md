# QuoteGround no PC, sem administrador

O piloto corre no Windows 11 Enterprise do operador, sem privilégios de administrador. Não é possível instalar WSL2 nem Docker Desktop. A API e o n8n arrancam no próprio Windows, só em loopback.

Quando existir o primeiro cliente, o caminho passa a ser o VPS. Esse caminho não muda: `docker compose` com API, n8n e Caddy, descrito em `n8n/VPS.md`.

## Pré-requisitos

- Windows 11 Enterprise, conta sem administrador
- Python 3.14 já instalado (o `start.ps1` cria um venv em `.venv`)
- Node.js v24 já instalado (`npm` no PATH; o n8n fica em `scripts/local/node_modules`, sem instalação global)
- Rede no primeiro arranque, para `pip install` e `npm install`
- PowerShell 5.1 (`powershell.exe`). Não é preciso mudar a Execution Policy da máquina

Não uses WSL2 nem Docker Desktop neste PC.

## Python 3.14

Em 2026-10-29 o `requirements.txt` instalou sem alterações em CPython 3.14.10, incluindo as wheels Windows x64 (`x86_64-pc-windows-msvc`). A resolução trouxe, entre outros, fastapi 0.162.0, uvicorn 0.54.0 e pandas 3.1.0.

Se no PC o `pip` falhar na mesma:

1. Instalador per-user de [python.org](https://www.python.org/downloads/windows/): escolhe **Install for me only**. Não pede administrador. Inclui `venv` e `pip`, que o `start.ps1` usa. Volta a correr o script.
2. Pacote **embeddable** (zip portátil): extrai para `%LOCALAPPDATA%\Python314`, tira o comentário a `import site` no ficheiro `python314._pth` e instala o pip com `get-pip.py`. Esse zip não traz o módulo `venv`. O `start.ps1` precisa de `venv`, por isso o instalador per-user é o que encaixa nestes scripts. O embeddable serve como interpretador portátil se precisares de um Python à parte, sem escrever em `Program Files`.

## Variáveis

Na raiz do clone:

```powershell
copy .env.example .env
```

Preenche `.env` só neste PC. Nunca faças commit desse ficheiro. A lista do modo local, com placeholders, está em `.env.local.example`.

Obrigatórias para arrancar:

- `SALESFLOW_API_KEY` — string longa, a mesma que o n8n envia no cabeçalho `X-SalesFlow-Key`
- `N8N_ENCRYPTION_KEY` — string longa; o n8n cifra com ela as credenciais SMTP

Não são precisas neste PC: domínio público, email de certificados ACME, utilizador e hash de basic auth do proxy. Essas ficam para o VPS.

`SALESFLOW_BASE_URL` no `.env.example` aponta ao nome interno do compose. O `scripts/local/start.ps1` sobrepõe, no processo do n8n, `http://localhost:8000`. Os workflows importados usam `$env.SALESFLOW_BASE_URL` e, sem esta variável, cairiam em `http://salesflow:8000`, que só existe na rede do compose.

Pasta do n8n: por omissão `data/n8n` (no `.gitignore`). O n8n grava a base de dados em `data/n8n/.n8n`. Para a pôr no perfil, define em `.env` um caminho absoluto ou `%LOCALAPPDATA%\QuoteGround\n8n` (a pasta `.n8n` fica lá dentro).

Mantém os caminhos locais do exemplo para o dedupe e o log:

- `QUOTEGROUND_PROCESSED_STORE=data/processed_message_ids.local.json`
- `QUOTEGROUND_MAILBOX_LOG=data/mailbox_poll.log`

Não uses os caminhos `/var/lib/salesflow` do contentor.

Caixas de correio, tenant ids e company ids reais ficam só no `.env` deste PC.

## Arrancar, parar, ver, fumar

Abre PowerShell na raiz do clone. Substitui o caminho pelo teu clone.

```powershell
cd C:\caminho\para\SalesFlow
copy .env.example .env
notepad .env
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\start.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\status.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\smoke.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\stop.ps1
```

O `start.ps1`:

- cria `.venv` com Python 3.14 e instala `requirements.txt` se ainda não o fez
- corre `npm install` em `scripts/local` se o n8n 1.123.89 ainda não estiver lá (a mesma versão da imagem do VPS)
- arranca o uvicorn em `http://127.0.0.1:8000`
- arranca o n8n em `http://localhost:5678`, à escuta em `127.0.0.1`
- escreve logs em `data\salesflow-api.log`, `data\salesflow-api.err.log`, `data\n8n.log` e `data\n8n.err.log`
- grava os PIDs em `data\*.pid`

Se um processo já estiver vivo, o `start.ps1` não abre uma segunda cópia desse processo. O `stop.ps1` usa `taskkill /T` na árvore de processos do utilizador atual.

O `status.ps1` sai com código 0 quando os PIDs estão vivos, `GET /health` responde e `http://127.0.0.1:5678/healthz` responde.

## n8n: importar, SMTP, ativar

1. Abre `http://localhost:5678` e cria a conta de owner. É a autenticação do próprio n8n. Não há basic auth à frente. O processo escuta só em `127.0.0.1`. Se o browser não abrir `localhost`, usa `http://127.0.0.1:5678`.
2. Importa `n8n/workflow_orchestrator.json` e `n8n/workflow_orchestrator_errors.json` (menu de workflows, Import from File).
3. Confirma o nó HTTP `POST /poll-once`. O URL tem de ser `http://localhost:8000/poll-once`, vindo de `SALESFLOW_BASE_URL`. Não deixes `http://salesflow:8000` nem `http://api:8000` neste PC.
4. O cabeçalho `X-SalesFlow-Key` lê `SALESFLOW_API_KEY` do ambiente. O `start.ps1` carrega o `.env` para o processo do n8n e deixa `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` para o nó poder ler a variável.
5. Fuso horário: `Europe/Lisbon`. O cron do workflow é `*/5 8-18 * * 1-5` (dias úteis, 08:00–18:00).
6. SMTP dos alertas: nos nós **Email poll alert** e **Email service alert**, a credencial importada é um placeholder (`SalesFlow alert SMTP (attach in n8n)`). Cria uma credencial SMTP no n8n e associa-a aos dois nós. O From e o To usam `SALESFLOW_ALERT_FROM` e `SALESFLOW_ALERT_TO`. No exemplo são `quoteground@example.test` e `ops@example.test`. A caixa real fica na credencial do n8n e no `.env` local, nunca no git.
7. Deixa os dois workflows inativos até um `smoke.ps1` te parecer certo. Depois ativa os dois. O de erros é o `errorWorkflow` do orquestrador.

## Modo por eventos (alternativa ao poll de 5 em 5 minutos)

Em vez de varrer a caixa de 5 em 5 minutos, o n8n pergunta ao Microsoft Graph, **de minuto a minuto**, que mensagens por ler existem e chama `POST /process-mailbox-message` **uma vez por mensagem**. O Python vai buscar a mensagem ao Graph, orça com o Business Central e envia o correio interno de revisão. O contrato da API, os estados e as regras de repetição estão em `n8n/EVENT_MODE.md`.

Isto funciona neste PC sem Docker e sem URL público: é o n8n que sai para o Graph. Não é preciso abrir portas.

Processar duas vezes a mesma mensagem não gera duas propostas. O ficheiro de dedupe (`QUOTEGROUND_PROCESSED_STORE`) e um bloqueio no processo da API garantem-no, também quando o poll e o evento apanham a mesma mensagem. Por isso há uma só instância do uvicorn: o `start.ps1` já arranca uma.

Passos:

1. Credencial do Graph no n8n. Cria uma credencial **OAuth2 API** com Grant Type *Client Credentials*, Access Token URL `https://login.microsoftonline.com/<TENANT-ID>/oauth2/v2.0/token`, Scope `https://graph.microsoft.com/.default` e Authentication *Send as Body*. Usa de preferência um registo de app **só para o n8n**, com a função Exchange *Application Mail.Read* limitada à caixa QuoteGround (`n8n/EXCHANGE_RBAC_RUNBOOK.md`). Assim o segredo guardado no n8n não envia correio nem lê outra caixa. O tenant id e o segredo ficam só na credencial do n8n, nunca no git.
2. Importa `n8n/workflow_local_events.json` (e `n8n/workflow_orchestrator_errors.json`, se ainda não estiver). O workflow lê `QUOTEGROUND_MAILBOX_ADDRESS` do ambiente do n8n; o `start.ps1` carrega o `.env` para esse processo.
3. No nó **List unread messages (Graph)** associa a credencial OAuth2 do passo 1. No nó **Email event alert** associa a credencial SMTP dos alertas.
4. Desativa o workflow `QuoteGround orchestrator` (o do `/poll-once`). Só um dos dois deve ser o caminho principal. O `POST /poll-once` continua a existir e a funcionar, e o `smoke.ps1` continua a chamá-lo.
5. Prova com uma mensagem de teste reencaminhada por um comercial autorizado: executa o workflow à mão e confirma **um** correio interno; executa outra vez e confirma que não chega outro.
6. Ativa **QuoteGround local mailbox events**.

O cron é `* * * * *` (todas as horas). Para limitar, edita a expressão no nó, por exemplo `* 8-18 * * 1-5`, com o fuso `Europe/Lisbon`.

Se o PC estiver desligado ou a API parada, nada se perde: as mensagens ficam por ler e são apanhadas no primeiro minuto depois do arranque. Durante uma falha do Graph, o alerta de erro do n8n chega a cada execução falhada; desativa o workflow se for preciso calar.

O endpoint das notificações do Graph (`POST /graph-notifications`) é só para o VPS: precisa de HTTPS público e não se usa neste PC. Ver `n8n/VPS.md`.

## Smoke e email

Não existe dry-run em `POST /poll-once` nem em `POST /process-mailbox-message`. O `smoke.ps1` chama `GET /health` e depois `POST /poll-once` com `X-SalesFlow-Key`.

Essa chamada lê a caixa dedicada e pode enviar o email **interno** de revisão ao comercial que reencaminhou o pedido. Não envia email ao cliente. Se a caixa não estiver configurada, a resposta é `technical_failure` / `mailbox_not_configured` e não há envio. Não corras o smoke com mensagens reais por ler se ainda não quiseres esse email interno.

## Arranque no login

Corre o `start.ps1` uma vez antes, para o venv e o n8n já existirem. Depois:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\install-autostart.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\local\uninstall-autostart.ps1
```

O `scripts/local/install-autostart.ps1` regista a tarefa `QuoteGroundLocal` com `Register-ScheduledTask`, trigger de logon do utilizador atual e `RunLevel Limited`. Não pede administrador. Se o registo falhar, cria um atalho `QuoteGroundLocal.lnk` na pasta Startup do utilizador. O `uninstall-autostart.ps1` remove a tarefa e o atalho. O `-ExecutionPolicy Bypass` vale para esse processo e evita mudar a política da máquina. Se uma política da empresa bloquear todos os scripts, o Bypass não chega: isso fica fora deste repositório.

## Passar para VPS

Quando houver o primeiro cliente, para os processos (`stop.ps1`), remove o autostart (`uninstall-autostart.ps1`) e segue `n8n/VPS.md`.

O que muda:

- passas a usar o `docker-compose.yml` da raiz (API + n8n + Caddy), com TLS no domínio público
- `SALESFLOW_BASE_URL` volta a `http://salesflow:8000` dentro da rede do compose
- entram o domínio, o email ACME e o hash de basic auth do Caddy
- os mesmos ficheiros de workflow servem; no VPS o ambiente do compose alimenta a chave e o URL interno
- o modo por eventos no VPS não usa o workflow de minuto a minuto: o Graph chama `POST /graph-notifications` e o `n8n/workflow_graph_renew.json` renova a subscrição (`n8n/VPS.md`, secção do modo por eventos)

A imagem do serviço de quoting é a do `Dockerfile` da raiz. A versão do n8n mantém-se a 1.123.89.
