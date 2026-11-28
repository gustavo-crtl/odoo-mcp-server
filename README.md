# Odoo MCP Server

**Ask Claude, or any MCP-compatible AI, about your Odoo data in plain language, safely.**

[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Odoo](https://img.shields.io/badge/Odoo-17%20%7C%2018-714B67?logo=odoo&logoColor=white)](https://www.odoo.com/)
[![MCP](https://img.shields.io/badge/MCP-SDK%202.x-000000)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> 🇧🇷 [Versão em português abaixo](#-português)

![Claude answering questions about Odoo data through the MCP server](docs/demo.gif)

## Why

Getting a quick answer out of an ERP usually means opening menus, building filters and exporting spreadsheets. Large language models can do that work for you, but only if they can reach your data **without being able to break it**.

This project is a [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server that connects AI assistants like Claude to **Odoo 17 and 18**. Ask *"which invoices are overdue?"* and the assistant finds the right models, builds the Odoo domain, reads the records and answers, inside guardrails you control.

## How it works

```mermaid
flowchart LR
    U["You"] -->|question in plain language| C["Claude<br/>(Claude Code / Desktop)"]
    C -->|MCP over stdio| S["Odoo MCP Server"]
    S -->|"1. policy check"| P{"Allowed?"}
    P -->|yes| O[("Odoo 17/18<br/>XML-RPC")]
    P -->|no| E["Clear error<br/>back to Claude"]
    S -->|"2. every call"| A["Audit log<br/>(JSON Lines)"]
```

1. Claude decides which tool to call (`search_records`, `count_records`...) and with which arguments.
2. The server checks the call against its **policy** before anything reaches Odoo.
3. Allowed calls go to Odoo's external API, authenticated with an **API key**.
4. Every call, allowed or blocked, is written to an **audit log**.

## Security first

An AI agent with ERP access needs limits. This server has five layers:

| Layer | What it does | Default |
|---|---|---|
| **Read-only mode** | `create_record` and `update_record` are refused unless you opt in | Writes **off** |
| **No delete** | There is no delete tool at all | Always |
| **Model policy** | Blocks models that expose credentials or system config (`res.users`, API keys, `ir.config_parameter`, mail servers...). Optional allow-list | Sensitive models blocked |
| **Result cap** | Limits records per search, keeping responses small and cheap | 100 |
| **Audit log** | Time, tool, parameters and result of every call | On |

On top of that, Odoo's own access rights still apply: the server can only see what the API key's user can see. When a call is blocked, Claude receives the reason and explains it to the user, as in the last answer of the demo above.

## Quick start

You need **Python 3.10+**, and **Docker** if you want the demo Odoo.

### 1. Start a demo Odoo (optional)

```bash
git clone https://github.com/gustavo-crtl/odoo-mcp-server.git
cd odoo-mcp-server
docker compose up -d
python scripts/setup_demo.py
```

This creates a `demo` database with fictitious data and installs Sales, CRM and Invoicing. Log in at http://127.0.0.1:8069 (`admin` / `admin`) and create an API key in *Preferences → Account Security → New API Key*.

> Already have an Odoo 17/18? Skip this step and use your own URL, database, user and API key.

### 2. Install the server

```bash
python -m venv .venv
# macOS / Linux
.venv/bin/pip install -e .
# Windows
.venv\Scripts\pip install -e .
```

### 3. Connect it to Claude

**Claude Code**

```bash
claude mcp add odoo --scope user \
  -e ODOO_URL=http://127.0.0.1:8069 \
  -e ODOO_DB=demo \
  -e ODOO_USERNAME=admin \
  -e ODOO_API_KEY=your-api-key \
  -- /full/path/to/.venv/bin/odoo-mcp-server
```

On Windows the command path is `C:\full\path\to\.venv\Scripts\odoo-mcp-server.exe`. Start a new conversation and run `/mcp`: `odoo` should show as connected.

**Claude Desktop**: add this to `claude_desktop_config.json` and restart the app:

```json
{
  "mcpServers": {
    "odoo": {
      "command": "/full/path/to/.venv/bin/odoo-mcp-server",
      "env": {
        "ODOO_URL": "http://127.0.0.1:8069",
        "ODOO_DB": "demo",
        "ODOO_USERNAME": "admin",
        "ODOO_API_KEY": "your-api-key"
      }
    }
  }
}
```

### Other AI clients (not only Claude)

MCP is an open standard, so the server is not tied to Claude. It runs locally over **stdio** and works with any MCP client that supports local servers, with whatever model that client uses:

| Client | Where to configure |
|---|---|
| Claude Code / Claude Desktop | See above (tested ✅) |
| Cursor | `.cursor/mcp.json` or Settings → MCP (same JSON as Claude Desktop) |
| VS Code (GitHub Copilot, agent mode) | `.vscode/mcp.json`, under `"servers"` with `"type": "stdio"` |
| Gemini CLI | `~/.gemini/settings.json`, under `"mcpServers"` |
| Windsurf, Cline, Zed and others | Each client's MCP settings |

The configuration is always the same: the **command** (path to `odoo-mcp-server`) plus the **`ODOO_*` environment variables**. Development and testing were done with Claude Code; other clients follow the same protocol.

> **Web apps that only accept remote MCP servers** (over HTTP) are not supported yet. That needs an HTTP mode with authentication, which is on the roadmap.

## What you can ask

Real answers from Claude against the demo database:

> **"Which open CRM opportunities do we have, and what is the total expected revenue?"**
> 14 open opportunities, 296,400 expected in total, with a table by stage and probability.
>
> **"List overdue unpaid customer invoices."**
> Two invoices for Acme Corporation, 31,750 each, same due date. *One may be a duplicate: check before you chase payment.*
>
> **"Show me the system users."**
> I couldn't get this: the server's policy blocks the `res.users` model.

More ideas:

- *"Who are our top 5 customers by confirmed sales?"*
- *"How many quotations are still in draft?"*
- *"Which products have never been sold?"*
- *"Summarize the pipeline by salesperson."*

## Tools

| Tool | What it does | Mode |
|---|---|---|
| `list_models` | Find models by name, e.g. `sale`, `invoice` | read |
| `get_fields` | Describe a model's fields (type, label, relation) | read |
| `search_records` | Search with an Odoo domain, choosing fields, order and limit | read |
| `count_records` | Count records matching a domain | read |
| `read_record` | Read one record by ID | read |
| `create_record` | Create a record | write (opt-in) |
| `update_record` | Update a record | write (opt-in) |

Read tools are annotated as read-only for MCP clients, so they can treat them differently from writes.

## Configuration

All settings come from environment variables (see [`.env.example`](.env.example)).

| Variable | Default | Description |
|---|---|---|
| `ODOO_URL` | required | Odoo base URL |
| `ODOO_DB` | required | Database name |
| `ODOO_USERNAME` | required | Login of the API key's user |
| `ODOO_API_KEY` | required | API key (preferred over a password) |
| `ODOO_MCP_ALLOW_WRITE` | `false` | Enable `create_record` / `update_record` |
| `ODOO_MCP_ALLOWED_MODELS` | all | Comma-separated allow-list, e.g. `res.partner,sale.order` |
| `ODOO_MCP_BLOCKED_MODELS` | sensitive models | Comma-separated block-list (replaces the default) |
| `ODOO_MCP_MAX_RECORDS` | `100` | Max records per search |
| `ODOO_MCP_AUDIT_LOG` | `odoo-mcp-audit.jsonl` | Audit log path |

## Project structure

```
src/odoo_mcp_server/
├── server.py    # MCP tools: thin layer, turns known errors into messages for the model
├── service.py   # policy + audit: the logic, independent of MCP
├── client.py    # Odoo XML-RPC client
├── config.py    # settings from environment variables
└── audit.py     # JSON Lines audit log
scripts/
├── setup_demo.py   # creates the demo database
└── smoke_test.py   # end-to-end test over MCP stdio
tests/              # unit tests with a fake Odoo client
```

Keeping the policy in `service.py`, separate from MCP, makes the safety rules fully testable without a running Odoo.

## Development

```bash
pip install -e ".[dev]"
pytest                          # unit tests, no Odoo needed
python scripts/smoke_test.py    # end-to-end, needs the demo Odoo and ODOO_* variables
```

## Troubleshooting

| Problem | Fix |
|---|---|
| Requests hang on Windows | Use `http://127.0.0.1:8069` instead of `localhost`. `localhost` may resolve to IPv6 (`::1`), which can hang on Docker's port mapping. |
| `Authentication failed` | Check `ODOO_DB`, and that the API key belongs to `ODOO_USERNAME`. |
| `odoo` missing in `/mcp` | Start a new conversation. With `--scope local`, the server only exists in the folder where you ran `claude mcp add`; `--scope user` works everywhere. |

## Roadmap

- [ ] Odoo 19 support (new JSON-2 external API)
- [ ] MCP resources for common reports (open invoices, sales pipeline)
- [ ] Confirmation step before writes
- [ ] Remote mode (streamable HTTP) with authentication, for web clients
- [ ] Publish to PyPI (`pip install odoo-mcp-server`)

## Disclaimer

Independent project, not affiliated with or endorsed by Odoo S.A. or Anthropic. Odoo is a trademark of Odoo S.A.; Claude is a trademark of Anthropic. The demo database uses fictitious data.

## License

[MIT](LICENSE)

---

## 🇧🇷 Português

**Pergunte ao Claude, ou a qualquer IA compatível com MCP, sobre os dados do seu Odoo em linguagem natural, com segurança.**

### Por quê

Tirar uma resposta rápida de um ERP costuma exigir menus, filtros e planilhas exportadas. Modelos de IA podem fazer isso por você, mas só se acessarem os dados **sem conseguir estragar nada**.

Este projeto é um servidor MCP (Model Context Protocol, o padrão que conecta assistentes de IA a sistemas externos). Ele liga o Claude ao **Odoo 17 e 18**. Você pergunta *"quais faturas estão vencidas?"*, e o assistente encontra os modelos certos, monta o domínio do Odoo, lê os registros e responde, dentro dos limites que você define.

### Segurança

| Camada | O que faz | Padrão |
|---|---|---|
| **Somente leitura** | Criação e alteração de registros são recusadas, a menos que você libere | Escrita **desligada** |
| **Sem exclusão** | Não existe ferramenta de exclusão | Sempre |
| **Política de modelos** | Bloqueia modelos com credenciais ou configurações do sistema (`res.users`, chaves de API, parâmetros, servidores de e-mail). Lista de permissões opcional | Modelos sensíveis bloqueados |
| **Limite de resultados** | Limita os registros por busca | 100 |
| **Log de auditoria** | Registra data, ferramenta, parâmetros e resultado de cada chamada | Ligado |

As permissões do próprio Odoo continuam valendo: o servidor só enxerga o que o usuário da chave de API enxerga. Quando uma chamada é bloqueada, o Claude recebe o motivo e explica ao usuário.

### Como usar

1. **Odoo de demonstração (opcional):** rode `docker compose up -d` e depois `python scripts/setup_demo.py`. Entre em http://127.0.0.1:8069 (`admin` / `admin`) e crie uma chave de API em *Preferências → Segurança da conta*.
2. **Instale:** crie um ambiente virtual e rode `pip install -e .`.
3. **Conecte ao Claude:** use o comando `claude mcp add` ou a configuração do Claude Desktop da seção [Quick start](#quick-start).

### Funciona com outras IAs?

Sim. O MCP é um padrão aberto, então o servidor não depende do Claude. Ele roda localmente e funciona em qualquer aplicativo com suporte a servidores MCP locais, com o modelo que o aplicativo usar: Claude Code, Claude Desktop, Cursor, VS Code (GitHub Copilot), Gemini CLI, Windsurf, Cline e outros. A configuração é sempre a mesma: o caminho do `odoo-mcp-server` e as variáveis `ODOO_*`. Os testes foram feitos com o Claude Code.

Aplicativos web que só aceitam servidores MCP remotos (via HTTP) ainda não são suportados. Para isso, o servidor precisa de um modo HTTP com autenticação, que está no roadmap.

### Exemplos de perguntas

- *"Quais oportunidades do CRM estão em aberto e qual o valor esperado?"*
- *"Liste as faturas de clientes vencidas e não pagas."*
- *"Quem são os 5 maiores clientes em vendas confirmadas?"*
- *"Quantos orçamentos ainda estão em rascunho?"*

### Aviso

Projeto independente, sem vínculo com a Odoo S.A. nem com a Anthropic. Odoo é marca da Odoo S.A.; Claude é marca da Anthropic. O banco de demonstração usa dados fictícios.

As tabelas de ferramentas, configuração e problemas comuns ficam na versão em inglês acima. Os nomes técnicos são os mesmos.
