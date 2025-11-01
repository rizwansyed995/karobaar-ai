import requests
import json
import sys
import operator
import os
import base64
from typing import List, Optional, TypedDict, Annotated

# --- LangChain / LangGraph Imports ---
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, BaseMessage
# Import START
from langgraph.graph import StateGraph, END, START # Correctly using StateGraph
from langgraph.prebuilt import ToolNode, tools_condition # Correctly importing tools_condition

# =================================================================
#  AGENT CONFIGURATION
# =================================================================

# ====== ODOO CONFIGURE THESE ======
url = "https://karobaar11.odoo.com"  # No trailing slash
db = "karobaar11"
api_key = "407c6f66b4ccbeab6c6cfa3dfb3e07404c41217b"
# ==================================

# ====== LANGGRAPH CONFIGURE THESE ======
# Set your Google API Key
# You can get one from: https://aistudio.google.com/app/apikey
if "GOOGLE_API_KEY" not in os.environ:
    print("=" * 80)
    print("🚨 GOOGLE_API_KEY not found!")
    print("Please set it as an environment variable or paste it here.")
    # WARNING: It's a security risk to hardcode API keys.
    # Use environment variables in production.
    # <-- EDITED FOR SECURITY -->
    os.environ["GOOGLE_API_KEY"] = "AIzaSyDnsVp0h0VPnF90BYMyYC6F55qjWK3OF4M" 
    print("=" * 80)
# =====================================

base_url = f"{url}/json/2"
headers = {
    "Content-Type": "application/json",
    "Authorization": f"bearer {api_key}",
    "X-Odoo-Database": db,
    "User-Agent": "langgraph-odoo-agent"
}


# =================================================================
#  ODOO HELPER FUNCTION (Not a tool, but used by tools)
# =================================================================

def call_odoo(model, method, params={}):
    """Send a JSON-2 API request to Odoo."""
    call_url = f"{base_url}/{model}/{method}"
    base_payload = {"ids": [], "context": {}}
    base_payload.update(params)

    try:
        response = requests.post(call_url, data=json.dumps(base_payload), headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as err:
        print(f"❌ HTTP Error calling Odoo: {err}")
        try:
            error_details = err.response.json()
            error_message = f"Error Name: {error_details.get('name')}, Message: {error_details.get('message')}"
            print(error_message)
            return {"error": error_message}  # Return error as JSON
        except json.JSONDecodeError:
            print(f"Raw response: {err.response.text}")
            return {"error": err.response.text}
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")
        return {"error": str(e)}


# =================================================================
#  AGENT TOOLS (Your functions, decorated with @tool)
# =================================================================

# --- FIX: This is the raw logic, callable by other Python functions ---
def _find_products_logic(field_name: str, operator: str, value: str) -> List[dict] | dict:
    """Internal logic to search for products."""
    print(f"--- 🔍 Odoo Search Logic: {field_name} {operator} '{value}' ---")
    domain = [[field_name, operator, value]]
    fields = ["id", "name", "default_code", "qty_available", "list_price", "standard_price", "type"]
    search_params = {"domain": domain, "fields": fields}

    products = call_odoo("product.product", "search_read", search_params)

    # Handle errors or empty lists from call_odoo
    if not products or (isinstance(products, dict) and "error" in products):
        print(f"⚠️ No products found matching that criteria.")
        return {"status": "not_found", "message": "No products found."}

    print(f"✅ Found {len(products)} product(s).")
    return products
# --- END FIX ---


@tool
def find_products(field_name: str, operator: str, value: str) -> List[dict] | dict:
    """
    Searches for Odoo products using a flexible domain (filter).

    Use this to find any product by its name, sku, id, etc.

    Args:
        field_name: The field to search on (e.g., "name", "default_code", "id").
        operator: The comparison operator (e.g., "=", "ilike", ">", "<").
                  Use "ilike" for case-insensitive 'contains' search on names.
        value: The value to search for.
    """
    print(f"--- 🛠️ Calling Tool: find_products({field_name}, {operator}, {value}) ---")
    # --- FIX: Call the raw logic function ---
    return _find_products_logic(field_name, operator, value)
    # --- END FIX ---


# <-- START: MODIFIED TOOL -->
@tool
def add_product(name: str, list_price: float, standard_price: float,
                product_type: str = "consu") -> dict:
    """
    Creates a new product in Odoo.

    Use this to add new items to the product catalog.

    Args:
        name: The display name of the new product (e.g., "Wooden Table").
        list_price: The price you sell the product for (e.g., 150.0).
        standard_price: The cost of the product for you (e.g., 75.0).
        product_type: The type of product. Must be one of ['consu', 'service', 'product'].
                      Defaults to 'consu' (Consumable) if not specified.
    """
    print(f"--- 🛠️ Calling Tool: add_product(name={name}) ---")

    # Step 1: Check if product already exists by exact name
    existing = _find_products_logic("name", "=", name)

    # Check if 'existing' is a list and has items
    if isinstance(existing, list) and len(existing) > 0:
        print(f"✅ Product with name '{name}' already exists.")
        return {"status": "exists", "product": existing[0]}

    # Step 2: Create product if it wasn't found
    print(f"⚠️ Product not found. Creating it...")

    # Build the dictionary that Odoo's 'create' method expects
    product_details = {
        "name": name,
        "list_price": list_price,
        "standard_price": standard_price,
        "type": product_type,
        "uom_id": 1,  # Assuming 1 = "Units"
    }

    create_params = {"vals_list": [product_details]}
    new_tmpl_ids = call_odoo("product.template", "create", create_params)

    if "error" in new_tmpl_ids:
        print(f"❌ Error creating product template: {new_tmpl_ids['error']}")
        return new_tmpl_ids  # Return the error dictionary

    if not new_tmpl_ids:
        print("❌ Error: Product template creation failed to return an ID.")
        return {"error": "Product template creation failed to return an ID."}

    new_tmpl_id = new_tmpl_ids[0]
    print(f"✅ Product Template created (ID: {new_tmpl_id})")

    # Step 3: Retrieve the generated variant
    variant_domain = [["product_tmpl_id", "=", new_tmpl_id]]
    variant_fields = ["id", "name", "default_code", "qty_available", "list_price", "type"]

    product_variants = call_odoo("product.product", "search_read", {
        "domain": variant_domain,
        "fields": variant_fields
    })

    if isinstance(product_variants, list) and len(product_variants) > 0:
        new_variant = product_variants[0]
        print(f"🔍 Variant created and retrieved: {new_variant}")
        return {"status": "created", "product": new_variant}
    else:
        print(f"❌ Error: Could not find the variant for new template ID {new_tmpl_id}")
        return {"error": "Could not find the variant after creation."}
# <-- END: MODIFIED TOOL -->


@tool
def update_product_image(product_id: int, image_path: str) -> dict:
    """
    Updates the image of a specific product using a local file path.

    Args:
        product_id: The unique ID of the 'product.product' to update.
        image_path: The full local file path to the image (e.g., "C:\\images\\product.png" or "/home/user/img.jpg").
    """
    print(f"--- 🛠️ Calling Tool: update_product_image(id={product_id}, path={image_path}) ---")

    # Check if the file exists before trying to open it
    if not os.path.exists(image_path):
        print(f"❌ Error: File not found at path: {image_path}")
        return {"error": "file_not_found", "message": f"The image file was not found at {image_path}"}

    try:
        # Read the image file in binary mode
        with open(image_path, "rb") as image_file:
            image_data = image_file.read()
        
        # Encode the binary data to a Base64 string
        # .decode('utf-8') is crucial to send a JSON-compatible string
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Prepare the parameters for the Odoo 'write' method
        write_params = {
            "ids": [product_id],
            "vals": {
                "image_1920": base64_image
            }
        }
        
        # Call the Odoo API to update the product
        result = call_odoo("product.product", "write", write_params)

        if isinstance(result, dict) and "error" in result:
            print(f"❌ Error updating image in Odoo: {result['error']}")
            return result
        
        if result == True:
            print(f"✅ Successfully updated image for product ID: {product_id}")
            return {"status": "success", "product_id": product_id}
        else:
            print(f"⚠️ Unknown response from Odoo: {result}")
            return {"status": "unknown_response", "response": str(result)}

    except FileNotFoundError:
        print(f"❌ Error: File not found (should have been caught, but handling again): {image_path}")
        return {"error": "file_not_found", "message": f"The image file was not found at {image_path}"}
    except Exception as e:
        print(f"❌ An unexpected error occurred during image processing: {e}")
        return {"error": "processing_error", "message": str(e)}
# <-- END: NEW TOOL FOR IMAGE UPLOAD -->


# =================================================================
#  LANGGRAPH AGENT DEFINITION
# =================================================================

# 1. Define the tools and the model
# <-- EDITED: Added the new tool -->
tools = [find_products, add_product, update_product_image]
# <-- EDITED: Changed model to 1.5-flash to match your comment -->
model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
model_with_tools = model.bind_tools(tools)


# 2. Define the Agent's State
# This is correct
class AgentState(TypedDict):
    messages: Annotated[list, operator.add]


# 3. Define the Nodes
def call_model(state: AgentState):
    """The node that calls the LLM."""
    print("--- 🧠 Calling Model ---")
    messages = state["messages"]
    response = model_with_tools.invoke(messages)
    return {"messages": [response]}


# This is correct
tool_node = ToolNode(tools)


# 5. Build the Graph
workflow = StateGraph(AgentState)

# Add the nodes
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

# Set the entry point using START
workflow.add_edge(START, "agent")

# Add the conditional edge
# This is the correct, modern way to do it
workflow.add_conditional_edges(
    "agent",  # Start from the 'agent' node
    tools_condition,
    # This dictionary is not needed when using the prebuilt tools_condition
    # It automatically routes to 'tools' or END
)

# Add the edge from the tools back to the agent
workflow.add_edge("tools", "agent")

# Compile the graph into a runnable app
app = workflow.compile()

# =================================================================
#  EXAMPLE USAGE
# =================================================================

# =================================================================
#  EXAMPLE USAGE
# =================================================================

if __name__ == "__main__":

    print("\n" + "=" * 40)
    print("🤖 Odoo LangGraph Agent is running...")
    print("   Type 'exit' or 'quit' to end the chat.")
    print("=" * 40 + "\n")

    # This list will store our full conversation history
    messages = []

    while True:
        # 1. Get user input
        user_input = input("👤 You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("\n👋 Goodbye!")
            break

        # 2. Add the user's message to the history
        messages.append(HumanMessage(content=user_input))

        # 3. Invoke the agent
        print("\n🤖 Agent is thinking...")
        result_state = app.invoke({"messages": messages})

        # 4. Get the agent's final response
        ai_response = result_state["messages"][-1]

        # --- START FIX: Handle complex model output ---
        response_text = ""
        if isinstance(ai_response.content, list):
            # Find the first 'text' block in the list
            for block in ai_response.content:
                if isinstance(block, dict) and block.get("type") == "text":
                    response_text = block.get("text", "")
                    break
            if not response_text:
                # Fallback if no text block is found
                response_text = str(ai_response.content)
        else:
            # It's a simple string, so use it directly
            response_text = ai_response.content
        # --- END FIX ---

        # 5. Print the *clean* response and add the *original* message to history
        print(f"🤖 Agent: {response_text}\n")
        messages.append(ai_response) # Append the full AIMessage object for context