# Grafo de conhecimento (Graphify)

Grafo AST do código e da documentação já presentes em `main`, gerado antes deste documento de arquitetura. Não inclui as pull requests ainda abertas.

| Campo | Valor |
|---|---|
| Ferramenta | Graphify `0.9.97` (`graphifyy`, sem modelo de linguagem) |
| Comando | `graphify update .` |
| Commit | `b6d563d` |
| Resultado | 1071 nós, 2019 arestas, 85 comunidades |
| Extracção | 94% EXTRACTED, 6% INFERRED (123 arestas, confiança média 0,88), 0% AMBIGUOUS |

Ficheiros:

- `GRAPH_REPORT.md` — relatório em inglês, tal como o Graphify o escreve
- `graph.json` — grafo para consulta
- `graph.html` — visualização interactiva

O relatório confirma os núcleos do motor de orçamentação: `process_message()`, `BusinessCentralClient`, `compose_internal_email()`, `IncomingMessage` e `GraphMailAdapter`. Uma aresta entre `graph_mail.py` e `bc_client.py` existe porque o adaptador de correio reutiliza `sanitize_http_body`. A consulta de artigos segue outro caminho: `mailbox_service` → `process_message` → `lookup_live` → `BusinessCentralClient`. As arestas INFERRED não são, por si, factos confirmados no código.

Não foram copiados a cache nem ficheiros de estado da ferramenta. O grafo em `graphify-out/` continua fora do git.
