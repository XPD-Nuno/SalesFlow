# Produção — primeiro cliente (PC local para VPS)

Checklist de corte para quando a Quickflow Dynamics tiver o primeiro cliente e o QuoteGround (repositório SalesFlow) sair do PC do Nuno. O modo local é Windows, sem direitos de administrador e sem Docker. A produção é o pacote em `docker-compose.yml`: API `salesflow`, n8n e Caddy.

Isto não é aconselhamento jurídico nem uma declaração de conformidade. Os packs `gdpr_documentation.md` e `eu_ai_act_compliance.md` dizem o mesmo. Um advogado revê o contrato antes do go-live.

Não escrever nesta lista, nem no git, identificadores reais: tenant, empresa do Business Central, caixa de correio, segredos, ou texto de RFQ de cliente.

## Como usar

- Cada caixa é uma acção. Quem a faz está no início: **Nuno** (pessoa) ou **agente** (agente de código neste repositório).
- **€0** significa sem compra nova. Qualquer euro é uma estimativa para confirmar no dia, não um preço fechado.
- **A implementar** significa que o repositório ainda não tem esse comportamento, ficheiro ou automatismo. O passo operacional ao lado descreve o que fazer entretanto.
- Guias que já existem e que esta lista não substitui: `n8n/VPS.md`, `n8n/CUSTOMER_ONBOARDING.md`, `n8n/GRAPH_PERMISSIONS.md`, `n8n/EXCHANGE_RBAC_RUNBOOK.md`, `n8n/BC_CONNECTION.md`, `n8n/MAILBOX.md`, `n8n/MAILBOX_POLL.md`, `.env.example`.

## O que o código faz hoje

Uma instalação lê um único conjunto de variáveis de ambiente. Não há encaminhamento por cliente em `POST /poll-once`. O primeiro cliente fica sozinho neste VPS. Um segundo cliente é outra instalação (outro VPS, outro `.env`, outros volumes, outro domínio). Meter vários clientes no mesmo processo é **a implementar**.

| Peça | Onde está | Comportamento útil para o corte |
|---|---|---|
| API | `mvp/api.py` | `GET /health` sem chave. Tudo o resto exige o cabeçalho `X-SalesFlow-Key` (`SALESFLOW_API_KEY`). `send_enabled` e `csv_enabled` vêm sempre falsos. |
| Sondagem | `POST /poll-once` | Uma sondagem de cada vez. Sobreposição devolve `poll_in_progress`. A resposta pública só traz `status` e `error_category`. |
| Agenda | `n8n/workflow_orchestrator.json` | Cron `*/5 8-18 * * 1-5`. Fuso `Europe/Lisbon` no Compose. Os dois workflows nascem `active: false`. |
| Alerta de falha do workflow | `n8n/workflow_orchestrator_errors.json` | Correio SMTP se a chamada ao poll falhar. Credencial no JSON é um placeholder. |
| Dedupe | `QUOTEGROUND_PROCESSED_STORE` | JSON `{"ids": [...], "attempts": {...}}`. No VPS o Compose aponta para `/var/lib/salesflow/processed_message_ids.json` no volume `salesflow-dedupe`. |
| Retentativas de envio interno | `QUOTEGROUND_SEND_RETRY_LIMIT` | Omissão 3, mínimo 1, máximo 20. Falha de envio Graph deixa a mensagem por ler e esquece o id até ao limite. O contador de tentativas mantém-se. Isto é independente das 3 tentativas HTTP do nó n8n (espera de 5 s, timeout 120 s). |
| Correio | `poc/graph_mail.py` | Só mensagens não lidas, no máximo 15 por sondagem, filtro `isRead eq false`. |
| Autorização de produção | `QUOTEGROUND_AUTH_MODE=entra_group` | Grupo Entra `QuoteGround-Senders`. A omissão do código, se a variável faltar ou for inválida, é `static` (lista de testes). |
| Destinatário | `poc/send_guard.py` | Um único Para: o comercial autenticado que reencaminhou. CC e BCC vazios. O cliente final não é destinatário. |
| Citações | `poc/agent.py`, `AGENTS.md` | Preço, stock e especificação só com linha viva do Business Central. Sem SKU inventado. RFQ-02, RFQ-05 e RFQ-06 têm de continuar a falhar fechados. |
| Classificador | `QUOTEGROUND_CLASSIFIER` | Não está no `.env.example`. A omissão é `rules`. O valor `llm` só pede modelo quando as regras devolvem `unclear`. |
| Rascunho | `OPENAI_MODEL` | Omissão `gpt-4o-mini`. O texto do RFQ segue para a API OpenAI quando há chave e há rascunho a redigir. Sem chave, o HTML interno ainda sai dos factos do Business Central. |
| LangSmith no contentor | `requirements.txt` | O pacote `langsmith` não está na imagem. O processo da API não liga `LANGCHAIN_TRACING_V2`. Os traces de cliente não saem do VPS enquanto ninguém puser essa variável no `.env`. |
| Auditoria | `poc/audit.py` | `data/audit.local.jsonl` dentro da aplicação. Sem corpos de correio. Este caminho não está no volume Docker: perde-se quando o contentor é recriado. |
| UI Streamlit | `mvp/app.py` | Não faz parte do Compose. Não a publicar no VPS. |

O horário real do serviço é o cron: segunda a sexta, 08:00–18:00, hora de Lisboa. Correio que chegue depois das 18:00 espera pelo próximo dia útil. Um SLA mais apertado do que isto exige alterar o cron em `n8n/build_orchestrator.py` e voltar a gerar os JSON.

## Fase 1 — Comercial e legal com o cliente

- [ ] **Nuno** · custo de advogado a confirmar (não há minuta no repositório) — Fechar proposta e contrato: âmbito (rascunho interno para o comercial), o que fica de fora (envio automático ao cliente, escrita de cotações no Business Central, CSV operacional), e quem é o responsável pelo tratamento (o cliente) e o subcontratante (Quickflow Dynamics).
- [ ] **Nuno** · €0 de software — Acordar por escrito a duração do piloto em sombra: ___ dias úteis. O software não tem um número fixo. O comercial continua a responder aos clientes pelo processo actual durante esses dias.
- [ ] **Nuno** · a confirmar — Acordo de tratamento de dados (RGPD, artigo 28.º): categorias (nomes e endereços em RFQ B2B, identificadores de mensagem), finalidade (rascunho interno), subcontratantes, e instruções do cliente. **A implementar:** minuta versionada no repositório. Até lá, o contrato vive fora do git. Ler `gdpr_documentation.md` como material de aula, não como política aprovada.
- [ ] **Nuno** · €0 se já estiver coberto pelo contrato de API; senão a confirmar — DPA com a OpenAI antes de ligar `OPENAI_API_KEY` de produção. O cliente Python usa `OpenAI()` sem `base_url`. Não há variável de endpoint europeu no `.env.example`. Tratar a API como transferência para fora do EEE salvo o contrato de residência de dados dizer o contrário. **A implementar:** suporte a endpoint da UE no código, se o DPA o exigir.
- [ ] **Nuno** · incluído no contrato Microsoft do cliente — Confirmar que o DPA da Microsoft cobre o tenant do cliente (Exchange, Graph, Business Central). A Quickflow não cria um tenant Microsoft seu para os dados do cliente.
- [ ] **Nuno** · €0 enquanto o tracing estiver desligado — Decisão sobre LangSmith. O endpoint europeu já está no exemplo: `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`. O projeto por omissão é `capstone`. Traces, se alguém ligar `LANGCHAIN_TRACING_V2=true` no `.env` do servidor, podem levar o texto do RFQ que segue para o modelo. Manter `LANGSMITH_TRACING=false` no VPS. DPA da LangSmith só se essa decisão mudar.
- [ ] **Nuno** · €0 — Lista de subcontratantes de infra para o registo de atividades: Hetzner (VPS na UE), Let's Encrypt (aviso de certificado para `ACME_EMAIL`), OpenAI (redacção), Microsoft (dados que permanecem no tenant do cliente). n8n corre na nossa máquina. `N8N_DIAGNOSTICS_ENABLED=false` já está no Compose; não o inverter. n8n Cloud não entra neste desenho.
- [ ] **Nuno** · €0 — Confirmar com o cliente a região dos dados Microsoft (caixa de correio e ambiente Business Central na UE). O VPS fica numa região UE da Hetzner. O disco do VPS guarda o ledger de dedupe (ids e contagens), o diário de estados, execuções n8n e, quando existir volume para isso, a auditoria.
- [ ] **Nuno** · €0 — Prazo de conservação e apagamento, aprovado pelo cliente (e pelo encarregado de proteção de dados, se existir). O pack RGPD diz que muitos pilotos usam 30–90 dias para diários de rascunho e que esse prazo não está aprovado. Não copiar 30–90 para o contrato sem essa aprovação. **A implementar:** tarefa que apague `audit.local.jsonl` e poda execuções n8n no fim do prazo. Até lá, apagamento manual na Fase 6.
- [ ] **Nuno** · €0 — SLA e suporte alinhados com o cron real (dias úteis, 08:00–18:00, Lisboa, sondagem de 5 em 5 minutos, máximo 15 mensagens não lidas por ciclo). Sem promessa de percentagem de disponibilidade: o software não a mede. Definir quem recebe `SALESFLOW_ALERT_TO` e em quanto tempo a Quickflow responde a um alerta.
- [ ] **Nuno** · €0 — Instruções de uso assinadas pelo responsável de vendas do cliente: o comercial revê o rascunho e é ele quem envia ao cliente. Referência de classificação: `eu_ai_act_compliance.md` (rascunho de aula; reclassificar se algum dia houver envio automático).

## Fase 2 — Acessos do cliente

Seguir `n8n/CUSTOMER_ONBOARDING.md`. Valores reais só no `.env` do servidor.

- [ ] **Nuno** · licenças Microsoft já do cliente — Confirmar o tenant Entra do cliente. `GRAPH_TENANT_ID` é esse tenant. `BC_TENANT_ID` pode ser o mesmo diretório, mas é outra variável. Não reutilizar o tenant de demonstração do capstone.
- [ ] **Nuno** · €0 — Duas app registrations no tenant do cliente, com consentimento de administrador. Uma para Graph (caixa de correio). Outra para Business Central. Segredos distintos: `GRAPH_CLIENT_SECRET` e `BC_CLIENT_SECRET`.
- [ ] **Nuno** · €0 — Graph, permissões de aplicação mínimas para membros: `User.ReadBasic.All` e `GroupMember.Read.All`. Sem `Directory.Read.All`. Detalhe em `n8n/GRAPH_PERMISSIONS.md`.
- [ ] **Nuno** · €0 — Caixa partilhada dedicada. Nome de apresentação sugerido no guia: QuoteGround RFQ. Bloquear início de sessão directo. Sem reencaminhamento externo nem respostas automáticas. Endereço só em `QUOTEGROUND_MAILBOX_ADDRESS`.
- [ ] **Nuno** · €0 — Política de aplicação do Exchange limitada a essa caixa: funções `Application Mail.ReadWrite` e `Application Mail.Send`, âmbito `QuoteGroundMailbox`. Runbook: `n8n/EXCHANGE_RBAC_RUNBOOK.md` e modelo `n8n/exchange_app_rbac.ps1`. Prova positiva na caixa dedicada e prova negativa noutra caixa (`python poc/graph_scope_probe.py`, só o código HTTP).
- [ ] **Nuno** · €0 — Depois das provas RBAC, o administrador do cliente remove as permissões de aplicação Entra não abrangidas: `Mail.Read`, `Mail.ReadWrite`, `Mail.Send` e as variantes `.Shared` e `Mail.ReadBasic`. O Entra soma-se ao RBAC e alarga o âmbito se estas ficarem.
- [ ] **Nuno** · €0 — Produção: preferir certificado ou credencial federada na app Graph. O segredo de cliente chega para a aula; o guia da caixa marca-o como aceitável só em aula ou piloto. Se o piloto arrancar com segredo, calendarizar a troca.
- [ ] **Nuno** · €0 — Regra de fluxo de correio: se o destinatário é a caixa QuoteGround e o remetente é de fora da organização, rejeitar. No Exchange: `RequireSenderAuthenticationEnabled` verdadeiro nessa caixa. Não gravar o domínio do cliente no código.
- [ ] **Nuno** · €0 — Grupo de segurança Entra `QuoteGround-Senders` (associação atribuída). Só membros internos. Sem convidados. Grupos de vendas aninhados são aceites (`checkMemberGroups` é transitivo). Object id em `QUOTEGROUND_AUTHORISED_GROUP_ID`. O id não vai para o git.
- [ ] **Nuno** · licença Business Central do cliente — Ambiente e empresa do cliente. `BC_ENVIRONMENT` (muitas vezes `Production` num trial; confirmar o nome real do ambiente do cliente). `BC_COMPANY_ID` da empresa que se orçamenta. Não deixar `BC_COMPANY_NAME_CONTAINS=CRONUS` contra um tenant de cliente: o exemplo do repositório usa CRONUS para a demonstração. `BC_CURRENCY` fica vazio para a moeda sair de `generalLedgerSetup`.
- [ ] **Nuno** · €0 — Permissão Business Central. O guia de demonstração usa `API.ReadWrite.All` com consentimento de administrador e a app correspondente activa no Business Central. O cliente Python só faz GET (`companies`, `items`, `generalLedgerSetup`, fotografias de artigo) mais o POST do token OAuth para `login.microsoftonline.com`. Não cria cotações. Pedir ao administrador a permissão de aplicação mais pequena que ainda permita esses GET. **A implementar:** o repositório não nomeia uma permissão só de leitura.
- [ ] **Nuno** · €0 — Prova de leitura: `python poc/bc_probe.py` a partir de uma máquina que tenha o `.env` do cliente (não a partir de um portátil com o `.env` de demonstração). A saída não se cola no git.
- [ ] **Nuno** · €0 — Lista, fora do git, dos endereços internos que vão rever rascunhos: são os membros do grupo, porque o Para é o remetente autenticado do reencaminhamento. `QUOTEGROUND_DEMO_SALES_REP` fica no valor de exemplo; não é a lista de produção.
- [ ] **Nuno** · €0 — `QUOTEGROUND_INTERNAL_DOMAINS` vazio, salvo o cliente exigir um filtro extra de domínio. `QUOTEGROUND_AUTH_MODE=entra_group`. `QUOTEGROUND_MAILBOX_POLL=true` (a agenda já não é um ciclo Python; a flag continua a ser a que os guias de produção pedem e a que o CLI valida).
- [ ] **Nuno** · €0 — `QUOTEGROUND_RBAC_NEGATIVE_MAILBOX`: outra caixa do mesmo tenant, só para a sonda negativa. Não a documentar no git.

## Fase 3 — Infraestrutura

O desenho de anfitrião está em `n8n/VPS.md`. O Compose publica 80 e 443. Não publica 8000 nem 5678. A API fica na rede `salesflow_private`. O n8n chama `http://salesflow:8000`.

- [ ] **Nuno** · cerca de €4–5/mês segundo `n8n/VPS.md`; confirmar no site da Hetzner — Encomendar um VPS Ubuntu LTS na UE. Tamanho de partida sugerido no guia: CX22 ou CAX11 (cerca de 2 vCPU e 4 GB). CAX11 é ARM: no primeiro pull, as imagens `python:3.12-slim`, `n8nio/n8n:1.123.89` e `caddy:2.10.2` têm de existir para essa arquitetura. Se uma falhar, usar CX22.
- [ ] **Nuno** · cerca de €10–15/ano; confirmar no registrador — Domínio ou subdomínio só para o n8n. Registo A para o IPv4 do VPS. `SALESFLOW_DOMAIN` é o hostname, sem `https://`. Sem AAAA, ou então a firewall também cobre IPv6.
- [ ] **Nuno** · €0 — Chave SSH criada antes do servidor. Entrar com essa chave. Criar um utilizador com sudo que não seja root. Esse utilizador fica no grupo `docker` depois da instalação. Desligar autenticação por palavra-passe e o login SSH de root.
- [ ] **Nuno** · €0 — Instalar Docker Engine e o plugin Compose pela documentação actual da Docker para Ubuntu LTS. Confirmar com `docker compose version`. Não tratar o PC do Nuno como este anfitrião.
- [ ] **Nuno** · €0 — Firewall do anfitrião (e a firewall cloud da Hetzner, que não tem preço de linha próprio): permitir só SSH (chave), 80 e 443. Sem 8000, sem 5678, sem Streamlit 8501. A partir de outra rede, uma tentativa à porta 8000 tem de falhar.
- [ ] **Nuno** · €0 — Actualizações de segurança automáticas do Ubuntu (`unattended-upgrades`). As imagens Docker estão pinadas de propósito (`test_deploy_bundle.py` fixa as tags). Não as actualizar sozinhas. Uma tag nova é uma alteração revista pelo agente, com a suite de testes.
- [ ] **Agente** · €0 — No servidor, clone limpo do git. Não enviar a pasta do PC (pode levar `config/bc.local.json`, que o `.dockerignore` ainda não exclui, ou um `.env` de demonstração). O `.env` está no `.dockerignore` e no `.gitignore`. **A implementar:** acrescentar `config/*.local.json` ao `.dockerignore` antes da primeira imagem de cliente.
- [ ] **Nuno** · €0 (Let's Encrypt via Caddy) — `ACME_EMAIL` é uma caixa da Quickflow para avisos de certificado. Caddy 2.10.2 termina TLS no hostname. Os certificados ficam no volume `caddy-data`.
- [ ] **Nuno** · €0 — Basic auth do n8n, à frente de toda a UI. `N8N_BASIC_AUTH_USER` é o nome. `N8N_BASIC_AUTH_HASH` é o hash bcrypt, não a palavra-passe:

  ```bash
  docker run --rm caddy:2.10.2 caddy hash-password
  ```

  No `.env` que o Compose interpola, duplicar cada `$` do hash (`$$`). Uma chave em hex (`openssl rand -hex 32`) não leva `$`. Confirmar com `docker compose config` que o hash chega inteiro ao serviço `caddy`, e não colar essa saída no git nem no chat.
- [ ] **Nuno** · €0 — Primeiro acesso a `https://SALESFLOW_DOMAIN`: o browser pede o basic auth do Caddy e, dentro, cria-se a conta de dono do n8n. Palavra-passe longa, guardada no gestor de palavras-passe. Sem utilizadores extra no n8n.

## Fase 4 — Segredos e configuração

- [ ] **Nuno** · €0 — Criar o `.env` só no servidor, copiado de `.env.example`. Não o fazer a partir do `.env` do PC de capstone. Não o submeter ao git. Confirmar `git status` limpo de segredos antes de cada commit.
- [ ] **Nuno** · €0 — Gerar `SALESFLOW_API_KEY` e `N8N_ENCRYPTION_KEY` com `openssl rand -hex 32`. São valores diferentes. A mesma `SALESFLOW_API_KEY` tem de estar visível para o contentor `salesflow` e para o contentor `n8n` (o `env_file: .env` do Compose faz isso).
- [ ] **Nuno** · €0 — Cópia de segurança da `N8N_ENCRYPTION_KEY` num gestor de palavras-passe, antes do primeiro arranque do n8n. Sem esta chave, as credenciais gravadas no volume `n8n-data` não se lêem. Não a pôr no git, nem no chat, nem no PC sem cifra.
- [ ] **Nuno** · €0 — Preencher no servidor as variáveis já listadas no `.env.example`: OpenAI, Business Central, Graph, caixa, grupo, `SALESFLOW_DOMAIN`, `ACME_EMAIL`, basic auth, `SALESFLOW_BASE_URL=http://salesflow:8000`, `SALESFLOW_ALERT_FROM`, `SALESFLOW_ALERT_TO`. Substituir os exemplos `quoteground@example.test` e `ops@example.test`. `QUOTEGROUND_PROCESSED_STORE` e `QUOTEGROUND_MAILBOX_LOG` são forçados pelo Compose para `/var/lib/salesflow/...`; não os apontar para `data/` no VPS.
- [ ] **Nuno** · €0 — `QUOTEGROUND_SEND_RETRY_LIMIT=3` salvo decisão em contrário (teto do código: 20). Não definir `QUOTEGROUND_MAILBOX_POLL_SECONDS`: o exemplo diz que já não é lida.
- [ ] **Agente** · €0 — **A implementar:** partir o `env_file` do serviço `n8n` para ele ver só `SALESFLOW_API_KEY`, `SALESFLOW_BASE_URL`, os endereços de alerta e as variáveis `N8N_*`. Hoje o contentor n8n recebe o `.env` inteiro, e `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` (necessário para o nó HTTP ler `$env.SALESFLOW_API_KEY`). Quem edita um workflow lê os segredos do Business Central, do Graph e da OpenAI. Até essa alteração: basic auth, conta de dono única, e ninguém mais dentro do n8n.
- [ ] **Nuno** · €0 — Rotação, manual: nova `SALESFLOW_API_KEY` no `.env`, `docker compose up -d` para recriar `salesflow` e `n8n`. Rodar `N8N_ENCRYPTION_KEY` invalida a credencial SMTP; volta a criar-se na UI. Rodar um segredo Entra faz-se no portal do cliente e depois no `.env`. **A implementar:** rotação automática.
- [ ] **Nuno + agente** · custo do segundo VPS igual ao da Fase 3, quando existir segundo cliente — Isolamento: uma instalação por cliente. Confirmado no código (um tenant Graph, uma caixa, um grupo, um tenant e uma empresa Business Central, um ficheiro de dedupe, uma chave de API). Multi-cliente no mesmo processo é **a implementar** (segredos, volumes, auditoria e agenda separados, e um contrato por responsável de tratamento). Não o fazer para o primeiro cliente.

## Fase 5 — Migração do modo local

O ramo actual não traz tarefa agendada do Windows nem ciclo infinito. `python -m poc.mailbox_service` faz uma passagem e sai. O que ainda pode estar a correr no PC é uma janela Python antiga ou uma tarefa que tenha ficado de um ramo anterior.

- [ ] **Nuno** · €0 — No PC: fechar qualquer `python` que esteja a sondar a caixa. No Agendador de Tarefas, desactivar uma tarefa antiga de mailbox se ainda existir. Não há script de paragem no ramo actual. **A implementar:** script de paragem, só se essa tarefa antiga ainda estiver no PC e valer a pena automatizar.
- [ ] **Nuno** · €0 — Confirmar que o PC deixa de chamar Graph sobre a caixa do cliente antes do primeiro poll do VPS. Dois sítios a marcar como lido geram corridas.
- [ ] **Nuno** · €0 — Se existir n8n local (aplicação ou npm, sem Docker): exportar os workflows para um disco cifrado, como arquivo. No VPS importar os ficheiros do git, `n8n/workflow_orchestrator.json` e `n8n/workflow_orchestrator_errors.json`, não um export desviado do PC.
- [ ] **Nuno** · €0 — Credenciais n8n: criar a credencial SMTP na UI do servidor e escolhê-la nos dois nós de correio (o JSON aponta para o placeholder `SalesFlow alert SMTP (attach in n8n)`). Um export cifrado de credenciais só abre com a mesma `N8N_ENCRYPTION_KEY`. Não copiar a chave do PC para o servidor para "aproveitar" credenciais. Chave nova, credencial nova.
- [ ] **Nuno** · €0 — Importar primeiro o workflow de erros (`id` no ficheiro: `quoteground-orchestrator-errors`), depois o orquestrador. Confirmar na UI que a definição de error workflow aponta para esse workflow. O n8n por vezes gera ids novos na importação. Os dois ficam inactivos até à Fase 8. Activar o de erros antes do orquestrador, quando chegar a hora.
- [ ] **Nuno** · €0 — Ledger local: o caminho por omissão é `data/processed_message_ids.local.json` (ou o valor de `QUOTEGROUND_PROCESSED_STORE` no `.env` do PC). Formato `ids` e `attempts`. O ficheiro está no `.gitignore`. Copiá-lo por `scp` para o servidor, para fora da pasta do git.
- [ ] **Nuno** · €0 — Com a stack já criada e antes de qualquer poll de produção, copiar o ficheiro para o volume:

  ```bash
  docker compose up -d salesflow
  docker compose cp processed_message_ids.json salesflow:/var/lib/salesflow/processed_message_ids.json
  docker compose exec -T salesflow python -c "import json,os; p=os.environ['QUOTEGROUND_PROCESSED_STORE']; d=json.load(open(p,encoding='utf-8')); print('ids', len(d.get('ids') or []), 'attempts', len(d.get('attempts') or {}))"
  ```

  A última linha imprime contagens, não os ids.
- [ ] **Nuno** · €0 — Se o PC não tiver ledger: o VPS começa com a lista vazia. O Graph só lê correio não lido, por isso o que já está lido não volta a ser redigido. Antes do primeiro poll, o administrador da caixa confirma que não há RFQ antigos por ler que não devam gerar rascunho. Mensagens por ler cujo envio interno falhou no PC precisam do ledger para conservar o contador de tentativas.
- [ ] **Nuno** · €0 — Não copiar `data/audit.local.jsonl` à espera que sobreviva: o código grava sempre em `data/audit.local.jsonl` dentro da árvore da aplicação, e esse caminho não está no volume. **A implementar:** variável e volume para a auditoria. Até lá, tratar a auditoria do VPS como efémera em cada recreação do contentor.

## Fase 6 — Fiabilidade e operação

- [ ] **Nuno** · €0 se a cópia ficar num disco cifrado do Nuno; cópia noutro centro de dados a confirmar (poucos euros/mês) — Parar os contentores e arquivar os volumes `salesflow-dedupe`, `n8n-data`, `caddy-data` e `caddy-config`, mais o `.env` do servidor à parte (já cifrado no gestor de palavras-passe). Nomes reais com `docker volume ls` a partir da pasta do compose (o Compose prefixa o nome do projecto). Não há script de backup no repositório. **A implementar:** temporizador no servidor.
- [ ] **Nuno** · €0 — Um restauro de ensaio numa janela combinada, antes do go-live: volumes novos, `.env` no sítio, `docker compose up -d`, health interno verde, n8n abre com a chave de cifra guardada, workflows presentes, contagem de `ids` igual à do backup. Sem este ensaio o backup não conta.
- [ ] **Nuno** · €0 no plano gratuito; confirmar o tecto do serviço — Monitorização de disponibilidade que funcione com o desenho actual. `GET /health` só responde dentro do contentor `salesflow`. O Caddy não o publica, por isso um monitor HTTP externo não o alcança. **A implementar:** rota Caddy para `GET /health` no `salesflow:8000`, sem basic auth e sem chave (o middleware já isenta `/health`), com corpo só de booleanos. Até lá: cron no VPS que corre a sonda abaixo e faz ping a um dead-man's switch gratuito (por exemplo Healthchecks.io). Se o cron morrer, o serviço externo avisa.
- [ ] **Nuno** · €0 — Sonda interna, a mesma de `n8n/VPS.md`:

  ```bash
  docker compose exec salesflow python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read().decode())"
  ```

  Esperado: `ok` verdadeiro, `send_enabled` falso, `csv_enabled` falso, `ready.bc`, `ready.graph` e `ready.openai` verdadeiros, e nenhum token no corpo.
- [ ] **Nuno** · custo do correio que já exista (SMTP do Microsoft 365 ou outro); confirmar — Alertas SMTP nos dois workflows. O texto do alerta de poll é `status` e `error_category`. O alerta de erro de workflow inclui a mensagem de excepção do n8n: não reencaminhar esse correio para fora da Quickflow sem o ler. SMTP do Microsoft 365 pode exigir autenticação moderna; se a caixa recusar SMTP básico, usar o método que o tenant permitir.
- [ ] **Agente** · €0 — **A implementar:** rotação de logs. O diário de mailbox é um `FileHandler` sem teto, em `/var/lib/salesflow/mailbox_poll.log` (estados, sem corpos). O Compose também não define `max-size` do driver de logs do Docker. Até lá, o Nuno vigia o tamanho do volume e trunca só com os contentores parados, guardando uma cópia se o diário for preciso para um incidente.
- [ ] **Nuno** · €0 para criar o tecto; o consumo em si a confirmar — Na conta OpenAI da Quickflow: limite mensal de gasto e alerta. O modelo por omissão é `gpt-4o-mini`. Não há tecto no código. O intervalo €80–400/mês em `cost_estimation/cost_analysis.md` é um esboço de consultoria para um piloto maior, não uma medição deste serviço. O número que conta é o do painel depois da primeira semana.
- [ ] **Nuno** · €0 com tracing desligado — LangSmith no VPS: deixar `LANGSMITH_TRACING=false` e não definir `LANGCHAIN_TRACING_V2`. A imagem não instala o pacote `langsmith`. Avaliações hospedadas correm fora do contentor, com `python evaluation/run_langsmith.py`, e o guia diz para não carregar correio real. Se no futuro os traces de produção forem ligados, o texto do RFQ do cliente passa a ir para a LangSmith: isso volta à decisão de DPA da Fase 1.
- [ ] **Nuno** · €0 — Guia de incidentes (operar com isto até haver página própria; **a implementar** como runbook executável):

  1. Health interno falha: `docker compose ps` e `docker compose logs --tail=100 salesflow`. Não colar logs com segredos. Os erros do Business Central passam por `sanitize_http_body` no cliente, mas a saída do contentor pode mesmo assim ser sensível.
  2. n8n ou Caddy em baixo: o workflow de erros não dispara, porque quem o corre é o n8n. Vale o ping externo da Fase 6. `docker compose logs --tail=100 n8n caddy`.
  3. `ready.bc`, `ready.graph` ou `ready.openai` falso: falta variável no `.env`. O health não diz qual o valor.
  4. `technical_failure` / `mailbox_not_configured`: caixa, Graph ou grupo em falta, ou `QUOTEGROUND_AUTH_MODE` errado.
  5. `poll_in_progress`: a sondagem anterior ainda corre (há um trinco). Não lançar um segundo poll manual por cima.
  6. `send_retries_exhausted`: o id fica no ledger e a mensagem permanece não lida até uma passagem seguinte a marcar como lida por duplicado. Avisar o comercial à mão. Não há reenvio automático depois do limite.
  7. Rascunho errado: o comercial não envia ao cliente. Registar o id do pedido, não o corpo, no ticket interno.
  8. Segredo exposto: rodar `SALESFLOW_API_KEY`, segredo Graph e segredo Business Central no Entra, actualizar o `.env`, recriar os contentores, invalidar a credencial SMTP se a chave de cifra rodou.
  9. Chave de cifra perdida: as credenciais n8n não se recuperam. Importar de novo os JSON do git e criar o SMTP outra vez. O ledger no outro volume não depende dessa chave.
  10. Disco cheio: parar, copiar volumes, só depois limpar logs. Não apagar `n8n-data` para "ganhar espaço": aí vão workflows e credenciais.

## Fase 7 — Qualidade antes de ligar

- [ ] **Agente** · €0 (GitHub Actions no plano actual do repositório privado; confirmar se os minutos grátis chegam) — **A implementar:** workflow em `.github/workflows` que em cada push e pull request corra `python -m pytest -q`. Hoje não há pasta `.github`. Até existir, o agente corre a mesma suite na máquina de desenvolvimento e cola o resultado no PR. Não activar o cron de produção com a suite vermelha.
- [ ] **Agente** · custo OpenAI da corrida de avaliação, a confirmar (deve ser cêntimos ou poucos euros num conjunto pequeno) — Conjunto de avaliação com o catálogo do cliente, guardado fora do git. Os casos do repositório são CRONUS (`data/cronus_rfqs.csv`, critérios C1–C4 em `evaluation/langsmith.md`). Não substituir esses casos de aula por RFQ reais. **A implementar:** conjunto privado do cliente, com análogos que falhem fechados: especificação que o artigo não tem (como RFQ-02), artigo inexistente sem preço de concorrente (como RFQ-05), e dois artigos que não formam um kit (como RFQ-06). Sem inventar SKU, IP ou preços.
- [ ] **Nuno** · €0 — Autorização do cliente para esses casos: ou dados sintéticos escritos pelo cliente, ou um extracto que o cliente aceite sair do tenant para a máquina onde a avaliação corre. Não os meter no LangSmith hospedado se o DPA não existir.
- [ ] **Nuno + agente** · €0 — Piloto em sombra durante os dias úteis acordados na Fase 1. O que já dá para fazer sem código novo: workflows inactivos; `POST /poll-once` manual a partir do VPS; o comercial recebe o correio interno e compara com o orçamento que faria à mão; o cliente final continua a ser respondido pelo comercial, nunca pela aplicação. **A implementar:** modo sombra que redija sem enviar sequer o correio interno. Não é preciso para o piloto se o comercial quiser ver os rascunhos.
- [ ] **Nuno** · €0 — Critérios de go-live, todos verdadeiros no mesmo dia:
  - [ ] Health interno como na Fase 6, sem segredos no corpo.
  - [ ] Da Internet, as portas 8000 e 5678 recusam ligação.
  - [ ] `QUOTEGROUND_AUTH_MODE=entra_group` no servidor (uma omissão cai para a lista estática de testes).
  - [ ] Um reencaminhamento de um membro do grupo produz um único correio interno para esse membro.
  - [ ] A sondagem seguinte sobre a mesma mensagem não envia segundo correio.
  - [ ] Um convidado (`#EXT#`) ou alguém fora do grupo fica em `sender_rejected`, sem chamada de orçamento útil e sem correio ao cliente.
  - [ ] A caixa do cliente final não recebe mensagem da aplicação.
  - [ ] Os análogos de RFQ-02, RFQ-05 e RFQ-06 no catálogo do cliente falham fechados.
  - [ ] Backup restaurado uma vez (Fase 6).
  - [ ] Basic auth e conta de dono do n8n activos; SMTP de alerta testado com um falhanço controlado.
  - [ ] Contrato e acordo de tratamento assinados.

## Fase 8 — Go-live e pós go-live

- [ ] **Nuno** · €0 — Activar primeiro `QuoteGround orchestrator errors`, depois `QuoteGround orchestrator`. Confirmar o fuso do n8n em `Europe/Lisbon` (o Compose define `GENERIC_TIMEZONE`).
- [ ] **Nuno** · €0 — Fumo no health (comando da Fase 6) e um `POST /poll-once` a partir do contentor, sem ecoar a chave:

  ```bash
  docker compose exec -T salesflow python -c "import os,urllib.request; req=urllib.request.Request('http://127.0.0.1:8000/poll-once', data=b'', method='POST', headers={'X-SalesFlow-Key': os.environ['SALESFLOW_API_KEY']}); print(urllib.request.urlopen(req, timeout=120).read().decode())"
  ```

  A saída é uma lista de `status` e `error_category`. Uma lista vazia significa que não havia correio por ler.
- [ ] **Nuno** · €0 — Repetir o fumo funcional da Fase 7 com uma mensagem real autorizada, já com o cron ligado: um interno, zero para o cliente, zero duplicado no ciclo seguinte.
- [ ] **Nuno** · €0 — Primeira semana: olhar todos os dias úteis para as execuções do orquestrador, para a caixa de alerta, e para a contagem do ledger (comando da Fase 5). Anotar falhas por categoria, não por corpo de RFQ.
- [ ] **Nuno** · €0 — Canal de feedback com o cliente (o comercial que revê). Perguntas úteis: o rascunho poupou tempo, a recusa foi correcta, houve facto em falta no Business Central. Não transformar isso em envio automático.
- [ ] **Agente** · €0 — Correcções dessa semana entram por PR para `main`, com a suite verde, sem force-push e sem deploy a partir do agente. O Nuno faz o `git pull` e o `docker compose up -d --build` no servidor quando aceitar o PR.

## Fase 9 — Segurança do repositório

Fazer isto em paralelo com as Fases 1 a 3, antes de existir um `.env` de cliente em qualquer máquina partilhada.

- [ ] **Nuno** · €0 — Confirmar que o repositório GitHub `XPD-Nuno/SalesFlow` continua privado. A visibilidade não se guarda num ficheiro do git.
- [ ] **Nuno** · €0 no GitHub atual; confirmar no ecrã — Branch protection em `main`: pull request obrigatório, suite verde quando a Fase 7 existir, sem push directo, sem force-push. O agente não configura isto daqui.
- [ ] **Agente** · €0 — **A implementar:** `.github/dependabot.yml` para Actions e pip. Os alertas do Dependabot activam-se nas definições do repositório (Nuno).
- [ ] **Nuno** · €0 quando o plano o incluir; GitHub Advanced Security a confirmar se o plano o exigir — Secret scanning e push protection. Não há configuração disso no repositório.
- [ ] **Nuno + agente** · €0 — Antes de cada commit: nenhum tenant id, company id, caixa real, nem chave. Os testes `tests/test_repo_hygiene.py` e `tests/test_deploy_bundle.py` cobrem uma parte (logs não versionados, `.env` fora da imagem, `n8n/VPS.md` sem chave `sk-`). Não cobrem uma procura geral de UUIDs. Revisão humana no PR continua a ser o filtro.
- [ ] **Agente** · €0 — Exemplos só com os placeholders do `.env.example` (`quoteground@example.test`, `sales.rep@example.test`, `ops@example.test`, `<entra-group-object-id>`). Dados de demonstração CRONUS que já estão no repositório mantêm-se como material de aula, separados do tenant do cliente.

## Índice do que falta implementar

| Lacuna | Fase |
|---|---|
| Minuta de contrato e de acordo de tratamento no repositório | 1 |
| Endpoint OpenAI na UE, se o DPA o exigir | 1 |
| Prazo de retenção com apagamento automático | 1 |
| Permissão Business Central só de leitura, se o administrador a tiver | 2 |
| `config/*.local.json` no `.dockerignore` | 3 |
| `env_file` do n8n reduzido aos segredos de que o agenda precisa | 4 |
| Rotação automática de chaves | 4 |
| Vários clientes no mesmo processo | 4 |
| Script para desligar uma tarefa Windows antiga, se ainda existir | 5 |
| Volume para `data/audit.local.jsonl` | 5 |
| Script de backup e temporizador | 6 |
| `GET /health` alcançável por um monitor externo, via Caddy | 6 |
| Rotação de logs da aplicação e do Docker | 6 |
| GitHub Actions com `python -m pytest -q` | 7 |
| Casos de avaliação do catálogo do cliente, fora do git | 7 |
| Modo sombra sem correio interno | 7 |
| Dependabot no repositório | 9 |
