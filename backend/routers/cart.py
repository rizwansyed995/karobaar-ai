from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os, requests

ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
WHATSAPP_PHONE = os.getenv("WHATSAPP_PHONE")  # number to send messages to
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")  # your WhatsApp number ID

router = APIRouter()

class BuyItem(BaseModel):
    id: int
    name: str
    list_price: float
    quantity: int
    image_url: str | None = None

class BuyRequest(BaseModel):
    items: list[BuyItem]

@router.post("/buy")
def buy_items(req: BuyRequest):
    for item in req.items:
        message_body = f"{item.quantity} {item.name} sold on website"

        payload = {
            "messaging_product": "whatsapp",
            "to": WHATSAPP_PHONE,
            "type": "template",
            "template": {
                "name": "hello_world",  # you can customize template
                "language": {"code": "en_US"},
            },
        }

        # Optionally, replace template text dynamically if your WhatsApp template supports variables
        # For simplicity, we are just using the hello_world template as per your cURL

        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json",
        }

        resp = requests.post(
            f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages",
            headers=headers,
            json=payload,
        )

        if resp.status_code != 200:
            raise HTTPException(status_code=400, detail=f"Failed to send WhatsApp for {item.name}")

    return {"status": "success", "message": "WhatsApp messages sent"}
