import os
import uuid
import shutil
import requests
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from agent import app as langgraph_agent  # Your compiled LangGraph agent
from routers import products  # Your website API router
from routers import buy



# === Load environment variables ===
load_dotenv()

# === WhatsApp API credentials ===
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

# === Temporary directory for WhatsApp images ===
TEMP_IMAGE_DIR = "./temp_images"
os.makedirs(TEMP_IMAGE_DIR, exist_ok=True)

# === FastAPI app setup ===
app = FastAPI()
app.include_router(products.router, prefix="/api")  # Website API
app.include_router(buy.router, prefix="/api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev only; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === System prompt for LangGraph Agent ===
ODOO_SYSTEM_PROMPT = """
You are a helpful and precise Odoo assistant.
You help the user manage products in their Odoo database.

Tools:
- 'find_products': to search for products by name, id, or SKU.
- 'add_product': to create a new product.
- 'update_product_image': to add or update an image for a product.

Rules:
- Use 'ilike' for name-based searches (case-insensitive).
- If the user provides an image, it will include a local file path for updating.
- Respond in clean, human-readable text — no raw JSON.
- Confirm every successful action clearly.
- If something fails, mention the reason politely.
"""

# ===============================================================
# 🔹 VERIFY WHATSAPP WEBHOOK
# ===============================================================
@app.get("/webhook")
def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("✅ Webhook verified successfully.")
        return PlainTextResponse(content=challenge)
    else:
        print("❌ Webhook verification failed.")
        return PlainTextResponse(content="Verification failed", status_code=403)


# ===============================================================
# 🔹 RECEIVE WHATSAPP MESSAGES
# ===============================================================
@app.post("/webhook")
async def receive_message(request: Request):
    data = await request.json()
    local_image_path = None

    try:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for msg in value.get("messages", []):
                    sender = msg.get("from")
                    text = msg.get("text", {}).get("body", "").strip()
                    image_data = msg.get("image", {})

                    if text:
                        user_prompt = text
                    elif image_data:
                        media_id = image_data.get("id")
                        caption = image_data.get("caption", "").strip()

                        if not caption:
                            send_whatsapp_message(
                                to=sender,
                                text="I received your image, but I need instructions in the caption."
                            )
                            continue

                        local_image_path = download_whatsapp_image(media_id)
                        if not local_image_path:
                            send_whatsapp_message(
                                to=sender,
                                text="Failed to download the image. Please try again."
                            )
                            continue

                        user_prompt = f"Please use the image at the path '{local_image_path}' to {caption}"
                    else:
                        continue

                    # Run LangGraph agent
                    state_input = {
                        "system_message": ODOO_SYSTEM_PROMPT,
                        "messages": [HumanMessage(content=user_prompt)]
                    }
                    result_state = langgraph_agent.invoke(state_input)

                    # Extract AI response
                    ai_msg = result_state["messages"][-1]
                    if isinstance(ai_msg.content, list):
                        reply_text = next(
                            (block.get("text") for block in ai_msg.content
                             if isinstance(block, dict) and block.get("type") == "text"),
                            str(ai_msg.content)
                        )
                    else:
                        reply_text = ai_msg.content

                    send_whatsapp_message(to=sender, text=reply_text)

    except Exception as e:
        print(f"Error processing webhook: {e}")
        if 'sender' in locals():
            send_whatsapp_message(to=sender, text="Unexpected error. Please try again.")
    finally:
        # Clean up temp image
        if local_image_path and os.path.exists(local_image_path):
            os.remove(local_image_path)
            print(f"🗑️ Cleaned up temp file: {local_image_path}")

    return {"status": "received"}


# ===============================================================
# 🔹 SEND MESSAGE VIA WHATSAPP
# ===============================================================
def send_whatsapp_message(to: str, text: str):
    url = f"https://graph.facebook.com/v16.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    resp = requests.post(url, headers=headers, json=payload)
    print("📤 Sent message response:", resp.status_code, resp.text)


# ===============================================================
# 🔹 DOWNLOAD WHATSAPP IMAGE
# ===============================================================
def download_whatsapp_image(media_id: str) -> str | None:
    auth_header = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
    url_get_media = f"https://graph.facebook.com/v16.0/{media_id}"

    try:
        resp = requests.get(url_get_media, headers=auth_header)
        resp.raise_for_status()
        media_url = resp.json().get("url")
        mime_type = resp.json().get("mime_type")
        if not media_url:
            print(f"❌ Could not get media URL for ID: {media_id}")
            return None

        resp_img = requests.get(media_url, headers=auth_header, stream=True)
        resp_img.raise_for_status()

        extension_map = {"image/jpeg": ".jpg", "image/png": ".png"}
        extension = extension_map.get(mime_type, ".jpg")
        local_path = os.path.join(TEMP_IMAGE_DIR, f"{uuid.uuid4()}{extension}")

        with open(local_path, 'wb') as f:
            shutil.copyfileobj(resp_img.raw, f)

        print(f"✅ Image downloaded: {local_path}")
        return local_path
    except requests.exceptions.RequestException as e:
        print(f"❌ Error downloading WhatsApp image: {e}")
        return None
