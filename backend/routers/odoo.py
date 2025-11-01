# backend/api/odoo.py
from fastapi import APIRouter, HTTPException
import os, requests
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL")  # e.g., https://karobaar.odoo.com
ODOO_DB = os.getenv("ODOO_DB")
ODOO_API_KEY = os.getenv("ODOO_API_KEY")

router = APIRouter()

@router.post("/update-stock")
def update_stock(items: list[dict]):
    """
    items = [
        {"id": 38, "name": "clock", "quantity": 2},
        ...
    ]
    """
    updated = []

    for item in items:
        payload = {
            "model": "stock.change.product.qty",
            "method": "create",
            "args": [{
                "product_id": item["id"],
                "new_quantity": item["quantity"]
            }],
            "kwargs": {}
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ODOO_API_KEY}"
        }

        try:
            resp = requests.post(f"{ODOO_URL}/json/2/stock.change.product.qty/create", json=payload, headers=headers)
            if resp.status_code != 200:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            updated.append({"id": item["id"], "status": "success"})
        except Exception as e:
            updated.append({"id": item["id"], "status": "failed", "error": str(e)})

    return {"updated": updated}
