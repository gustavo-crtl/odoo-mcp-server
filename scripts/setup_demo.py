"""Create the 'demo' database on the local Docker Odoo with fictitious data.

Usage (after `docker compose up -d`):
    python scripts/setup_demo.py

Creates database 'demo' (login admin / password admin, demo data loaded) and
installs Sales, CRM and Invoicing. Local testing only: never use these
credentials anywhere else.
"""

import time
import xmlrpc.client

# 127.0.0.1, not localhost: on Windows, localhost may resolve to IPv6 and hang on Docker's port.
URL = "http://127.0.0.1:8069"
DB = "demo"
APPS = ["sale_management", "crm", "account"]


def wait_for_odoo() -> None:
    for _ in range(60):
        try:
            xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common").version()
            return
        except Exception:
            time.sleep(3)
    raise SystemExit("Odoo did not respond. Is `docker compose up -d` running?")


def main() -> None:
    wait_for_odoo()
    db = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/db")
    if DB not in db.list():
        print("Creating database (takes a few minutes)...")
        # 'admin' is the default master password of the official image.
        db.create_database("admin", DB, True, "en_US", "admin", "admin", "BR")

    uid = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common").authenticate(DB, "admin", "admin", {})
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object", allow_none=True)

    def call(model, method, *args, **kwargs):
        return models.execute_kw(DB, uid, "admin", model, method, list(args), kwargs)

    to_install = call("ir.module.module", "search",
                      [("name", "in", APPS), ("state", "!=", "installed")])
    if to_install:
        print("Installing:", ", ".join(APPS))
        call("ir.module.module", "button_immediate_install", to_install)

    for model in ["res.partner", "sale.order", "crm.lead", "account.move"]:
        print(f"{model}: {call(model, 'search_count', [])} records")
    print(f"\nReady: {URL}  (login admin / admin)")


if __name__ == "__main__":
    main()
