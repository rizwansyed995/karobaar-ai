from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import os, json, requests
from dotenv import load_dotenv

load_dotenv()

# ====== Odoo Config ======
ODOO_URL = os.getenv("ODOO_URL")
ODOO_DB = os.getenv("ODOO_DB")
ODOO_API_KEY = os.getenv("ODOO_API_KEY")

base_url = f"{ODOO_URL}/json/2"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"bearer {ODOO_API_KEY}",
    "X-Odoo-Database": ODOO_DB,
    "User-Agent": "fastapi-odoo-agent"
}

# ====== Router ======
router = APIRouter()

# ====== Helper Function ======
def call_odoo(model, method, params={}):
    call_url = f"{base_url}/{model}/{method}"
    base_payload = {"ids": [], "context": {}}
    base_payload.update(params)
    try:
        response = requests.post(call_url, data=json.dumps(base_payload), headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as err:
        try:
            return {"error": err.response.json()}
        except:
            return {"error": err.response.text}

# ====== Pydantic Models ======
class ProductSearch(BaseModel):
    field_name: str
    operator: str
    value: str

class ProductCreate(BaseModel):
    name: str
    list_price: float
    standard_price: float
    default_code: Optional[str] = None
    product_type: str = "consu"
    quantity: Optional[float] = None

# ====== Logic Functions ======
def find_products_logic(field_name: str, operator: str, value: str) -> List[dict] | dict:
    # If no search value is provided, return all products
    if value.strip() == "":
        domain = []
    else:
        domain = [[field_name, operator, value]]

    fields = ["id", "name", "default_code", "qty_available", "list_price", "standard_price", "type"]
    products = call_odoo("product.product", "search_read", {"domain": domain, "fields": fields})

    if not products or (isinstance(products, dict) and "error" in products):
        return {"status": "not_found", "message": "No products found."}
    return products


# ====== Endpoints ======
@router.get("/products")
def list_products(field_name: str = "name", operator: str = "ilike", value: str = ""):
    """
    GET /api/products
    Example:
    - Get all products: /api/products
    - Search by name: /api/products?value=chair
    """
    return find_products_logic(field_name, operator, value)


@router.post("/products")
def create_product(product: ProductCreate):
    # Step 1: Check if product with SKU exists
    if product.default_code:
        existing = find_products_logic("default_code", "=", product.default_code)
        if isinstance(existing, list) and existing:
            return {"status": "exists", "product": existing[0]}
    # Step 2: Create product template
    product_details = {
        "name": product.name,
        "list_price": product.list_price,
        "standard_price": product.standard_price,
        "type": product.product_type,
        "uom_id": 1
    }
    if product.default_code:
        product_details["default_code"] = product.default_code
    new_tmpl_ids = call_odoo("product.template", "create", {"vals_list": [product_details]})
    if "error" in new_tmpl_ids or not new_tmpl_ids:
        raise HTTPException(status_code=400, detail="Failed to create product")
    new_tmpl_id = new_tmpl_ids[0]
    # Step 3: Retrieve variant
    variant_domain = [["product_tmpl_id", "=", new_tmpl_id]]
    variant_fields = ["id", "name", "default_code", "qty_available", "list_price", "type"]
    product_variants = call_odoo("product.product", "search_read", {"domain": variant_domain, "fields": variant_fields})
    if not product_variants:
        raise HTTPException(status_code=400, detail="Variant not found after creation")
    new_variant = product_variants[0]
    result = {"status": "created", "product": new_variant}
    # Step 4: Update quantity if provided
    if product.quantity is not None:
        wizard_vals = {"product_id": new_variant["id"], "new_quantity": product.quantity, "location_id": 1}
        wizard_create_result = call_odoo("stock.change.product.qty", "create", {"vals_list": [wizard_vals]})
        if "error" in wizard_create_result:
            result["quantity_status"] = f"Error: {wizard_create_result['error']}"
        else:
            wizard_id = wizard_create_result[0]
            action_result = call_odoo("stock.change.product.qty", "change_product_qty", {"ids": [wizard_id]})
            result["quantity_status"] = "updated" if "error" not in action_result else f"Error: {action_result['error']}"
    return result
