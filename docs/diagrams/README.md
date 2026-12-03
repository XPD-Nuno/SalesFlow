# Diagramas

PNG gerados a partir dos ficheiros `.mmd` desta pasta, com `@mermaid-js/mermaid-cli` e o Chrome do ambiente. O mesmo Mermaid está em `docs/ARCHITECTURE.md`.

```bash
npx -y @mermaid-js/mermaid-cli \
  -i docs/diagrams/01-visao-geral.mmd \
  -o docs/diagrams/01-visao-geral.png \
  -b white -s 2
```

Repetir para `02-sequencia-rfq` e `03-estado-alvo`. Se o Chrome não estiver no caminho predefinido do Puppeteer, passar `-p` com `executablePath`.

| Ficheiro | O que mostra |
|---|---|
| `01-visao-geral.png` | Componentes integrados em `main` |
| `02-sequencia-rfq.png` | Um RFQ desde o correio até à revisão humana |
| `03-estado-alvo.png` | n8n como orquestrador; estado alvo, ainda não integrado |
