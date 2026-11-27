# Odoo MCP Server

> 🇧🇷 [Versão em português abaixo](#-português)

Let AI assistants like Claude **query and operate Odoo in natural language**, safely.

This is a [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server for **Odoo 17 and 18**. Ask *"which quotations over $5,000 are still open?"* and the assistant finds the right models, builds the domain and answers with real data.

<!-- TODO: demo GIF -->

## Why this one

- **Read-only by default.** Writes need `ODOO_MCP_ALLOW_WRITE=true`. No delete tool at all.
- **Model policy.** Sensitive models (`res.users`, `ir.config_parameter`, API keys, mail servers...) are blocked. Optionally restrict to an allow-list.
- **Audit log.** Every tool call is appended to a JSON Lines file: time, tool, parameters, result.
- **Result cap.** `ODOO_MCP_MAX_RECORDS` keeps responses small for the model.
- **Uses Odoo's API keys**, never your password, and respects Odoo's own access rights for that user.

## Tools

| Tool | What it does |
|---|---|
| `list_models` | Find models by name, e.g. `sale`, `invoice` |
| `get_fields` | Describe a model's fields |
| `search_records` | Search with an Odoo domain |
| `count_records` | Count records matching a domain |
| `read_record` | Read one record by ID |
| `create_record` | Create a record *(write mode only)* |
| `update_record` | Update a record *(write mode only)* |

## Quick start

### 1. Demo Odoo (optional)

```bash
docker compose up -d
python scripts/setup_demo.py
```

This creates a `demo` database with fictitious data and installs Sales, CRM and Invoicing. Log in at http://127.0.0.1:8069 (`admin` / `admin`), then create an API key in *Preferences → Account Security → New API Key*.

### 2. Install

```bash
python -m venv .venv
.venv/bin/pip install -e .          # Windows: .venv\Scripts\pip install -e .
cp .env.example .env                # fill in your values
```

### 3. Connect to Claude

**Claude Code:**

```bash
claude mcp add odoo \
  -e ODOO_URL=http://127.0.0.1:8069 -e ODOO_DB=demo \
  -e ODOO_USERNAME=admin -e ODOO_API_KEY=your-key \
  -- /full/path/to/.venv/bin/odoo-mcp-server
```

**Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "odoo": {
      "command": "/full/path/to/.venv/bin/odoo-mcp-server",
      "env": {
        "ODOO_URL": "http://127.0.0.1:8069",
        "ODOO_DB": "demo",
        "ODOO_USERNAME": "admin",
        "ODOO_API_KEY": "your-key"
      }
    }
  }
}
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `ODOO_URL` | — | Odoo base URL |
| `ODOO_DB` | — | Database name |
| `ODOO_USERNAME` | — | Login |
| `ODOO_API_KEY` | — | API key |
| `ODOO_MCP_ALLOW_WRITE` | `false` | Enable `create_record` / `update_record` |
| `ODOO_MCP_ALLOWED_MODELS` | *(all)* | Comma-separated allow-list |
| `ODOO_MCP_BLOCKED_MODELS` | sensitive models | Comma-separated block-list (replaces the default) |
| `ODOO_MCP_MAX_RECORDS` | `100` | Max records per search |
| `ODOO_MCP_AUDIT_LOG` | `odoo-mcp-audit.jsonl` | Audit log path |

## Architecture

```
Claude ──MCP (stdio)──> server.py ──> service.py ──> client.py ──XML-RPC──> Odoo
                          tools      policy + audit    API calls
```

The policy and audit logic lives in `service.py`, separate from MCP, so it is fully unit-tested with a fake Odoo client.

## Example session

Real answers from Claude against the demo database:

> **"Which open CRM opportunities do we have, and what is the expected revenue?"**
> 14 open opportunities, 296,400.00 expected.
>
> **"List overdue unpaid customer invoices."**
> Two invoices for Acme Corporation, 31,750.00 each, same due date. *They may be duplicates, worth checking.*
>
> **"Show me the system users."**
> I can't: the MCP server blocks access to `res.users`.

## Development

```bash
pip install -e ".[dev]"
pytest                          # unit tests (fake Odoo client)
python scripts/smoke_test.py    # end-to-end over MCP stdio, needs the demo Odoo and ODOO_* vars
```

## Troubleshooting

- **Requests hang on Windows:** use `http://127.0.0.1:8069` instead of `localhost`. `localhost` may resolve to IPv6 (`::1`), which can hang on Docker's port mapping.
- **"Authentication failed":** check `ODOO_DB` and that the API key belongs to `ODOO_USERNAME`.

## Roadmap

- [ ] Odoo 19 JSON-2 API support
- [ ] MCP resources for common reports (open invoices, sales pipeline)
- [ ] Optional confirmation step before writes

---

## 🇧🇷 Português

Servidor MCP que permite a assistentes de IA, como o Claude, **consultar e operar o Odoo em linguagem natural**, com segurança. Suporta Odoo 17 e 18.

**Destaques:**

- Somente leitura por padrão. A escrita exige `ODOO_MCP_ALLOW_WRITE=true`. Não existe ferramenta de exclusão.
- Modelos sensíveis bloqueados (usuários, parâmetros do sistema, chaves de API), com lista de permissões opcional.
- Log de auditoria de cada chamada do agente.
- Usa chave de API do Odoo e respeita as permissões do usuário.

Para instalar e configurar, siga o [Quick start](#quick-start) acima. Os comandos são os mesmos.
