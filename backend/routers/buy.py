# buy.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import os, requests
from dotenv import load_dotenv

load_dotenv()

ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
PHONE_NUMBER = os.getenv("TEST_PHONE_NUMBER")  # Recipient WhatsApp number

router = APIRouter()

# ====== Pydantic models ======
class CartItem(BaseModel):
    id: int
    name: str
    list_price: float
    quantity: int

class BuyRequest(BaseModel):
    items: List[CartItem]

# ====== Endpoint ======
@router.post("/buy")
def buy_products(request: BuyRequest):
    """
    Sends WhatsApp messages for each product in the cart.
    """
    url = "https://graph.facebook.com/v22.0/703129166223867/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    if not request.items:
        raise HTTPException(status_code=400, detail="No items provided")

    # Option 1: Send a **single combined message** for all items
    message_text = "\n".join([f"{item.quantity} {item.name} sold on website" for item in request.items])

    payload = {
        "messaging_product": "whatsapp",
        "to": PHONE_NUMBER,
        "text": {
            "body": message_text
        }
    }

    resp = requests.post(url, headers=headers, json=payload)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    return {"status": "success", "message": f"Sent WhatsApp msg for {len(request.items)} item(s)"}
