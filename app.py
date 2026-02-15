from flask import Flask, jsonify, request
from services.off_client import fetch_product_by_barcode, search_products

app = Flask(__name__)

# ----------------------------
# Mock "database" (in-memory)
# ----------------------------
INVENTORY = [
    {
        "id": 1,
        "barcode": "1234567890123",
        "price": 4.99,
        "stock": 10,
        "status": 1,
        "product": {
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "ingredients_text": "Filtered water, almonds, cane sugar, ..."
        }
    },
    {
        "id": 2,
        "barcode": "9876543210987",
        "price": 2.49,
        "stock": 25,
        "status": 1,
        "product": {
            "product_name": "Granola Bar",
            "brands": "Nature Valley",
            "ingredients_text": "Oats, sugar, honey, ..."
        }
    }
]


# ----------------------------
# Helpers
# ----------------------------
def error(code: str, message: str, status: int = 400, details=None):
    payload = {"error": {"code": code, "message": message}}
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status


def find_item(item_id: int):
    return next((item for item in INVENTORY if item["id"] == item_id), None)


def next_id():
    return max((item["id"] for item in INVENTORY), default=0) + 1


def merge_product_fields(existing: dict, off_product: dict):
    """
    Keep existing fields, but fill in missing ones from OpenFoodFacts.
    Store only a manageable subset.
    """
    fields_to_store = [
        "product_name",
        "brands",
        "ingredients_text",
        "quantity",
        "categories",
        "nutriscore_grade",
        "image_front_url",
    ]

    merged = dict(existing or {})
    for field in fields_to_store:
        if not merged.get(field) and off_product.get(field):
            merged[field] = off_product.get(field)

    # Always prefer OFF image if present
    if off_product.get("image_front_url"):
        merged["image_front_url"] = off_product["image_front_url"]

    return merged


# ----------------------------
# Routes - Home
# ----------------------------
@app.route("/", methods=["GET"])
def home():
    return jsonify(
        {
            "message": "Welcome!",
            "available_routes": [
                "GET /inventory",
                "GET /inventory/<id>",
                "POST /inventory",
                "PATCH /inventory/<id>",
                "DELETE /inventory/<id>",
                "GET /openfoodfacts/product/<barcode>",
                "GET /openfoodfacts/search?query=<name>",
                "POST /inventory/<id>/enrich",
            ]
        }
    ), 200


# ----------------------------
# Routes - CRUD Inventory
# ----------------------------
@app.route("/inventory", methods=["GET"])
def get_inventory():
    return jsonify({"count": len(INVENTORY), "items": INVENTORY}), 200


@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_inventory_item(item_id):
    item = find_item(item_id)
    if not item:
        return error("NOT_FOUND", f"Item {item_id} not found", 404)
    return jsonify(item), 200


@app.route("/inventory", methods=["POST"])
def add_inventory_item():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("BAD_REQUEST", "Request body must be a JSON object", 400)

    barcode = data.get("barcode")
    price = data.get("price", 0.0)
    stock = data.get("stock", 0)
    product = data.get("product", {})

    if not barcode or not isinstance(barcode, str):
        return error("BAD_REQUEST", "barcode (string) is required", 400)

    if not isinstance(product, dict):
        return error("BAD_REQUEST", "product must be a JSON object", 400)

    # validate numeric fields
    if not isinstance(price, (int, float)) or price < 0:
        return error("BAD_REQUEST", "price must be a number >= 0", 400)

    if not isinstance(stock, int) or stock < 0:
        return error("BAD_REQUEST", "stock must be an integer >= 0", 400)

    item = {
        "id": next_id(),
        "barcode": barcode,
        "price": float(price),
        "stock": stock,
        "status": 1,
        "product": product,
    }

    INVENTORY.append(item)
    return jsonify(item), 201


@app.route("/inventory/<int:item_id>", methods=["PATCH"])
def update_inventory_item(item_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("BAD_REQUEST", "Request body must be a JSON object", 400)

    item = find_item(item_id)
    if not item:
        return error("NOT_FOUND", f"Item {item_id} not found", 404)

    
    if "barcode" in data:
        if not isinstance(data["barcode"], str) or not data["barcode"]:
            return error("BAD_REQUEST", "barcode must be a non-empty string", 400)
        item["barcode"] = data["barcode"]

    if "price" in data:
        price = data["price"]
        if not isinstance(price, (int, float)) or price < 0:
            return error("BAD_REQUEST", "price must be a number >= 0", 400)
        item["price"] = float(price)

    if "stock" in data:
        stock = data["stock"]
        if not isinstance(stock, int) or stock < 0:
            return error("BAD_REQUEST", "stock must be an integer >= 0", 400)
        item["stock"] = stock

    if "product" in data:
        product = data["product"]
        if not isinstance(product, dict):
            return error("BAD_REQUEST", "product must be a JSON object", 400)
      
        item["product"].update(product)

    return jsonify(item), 200


@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_inventory_item(item_id):
    item = find_item(item_id)
    if not item:
        return error("NOT_FOUND", f"Item {item_id} not found", 404)

    INVENTORY.remove(item)
    return jsonify({"deleted": True, "id": item_id}), 200


# ----------------------------
# Routes - OpenFoodFacts
# ----------------------------
@app.route("/openfoodfacts/product/<barcode>", methods=["GET"])
def openfoodfacts_product(barcode):
    try:
        data = fetch_product_by_barcode(barcode)
    except Exception as e:
        return error("BAD_GATEWAY", "Failed to reach OpenFoodFacts", 502, str(e))

    if data.get("status") != 1:
        return error("NOT_FOUND", f"No product found for barcode {barcode}", 404)

    return jsonify(data), 200


@app.route("/openfoodfacts/search", methods=["GET"])
def openfoodfacts_search():
    query = request.args.get("query", "").strip()
    if not query:
        return error("BAD_REQUEST", "query is required: /openfoodfacts/search?query=almond%20milk", 400)

    try:
        data = search_products(query=query, page=1, page_size=10)
    except Exception as e:
        return error("BAD_GATEWAY", "Failed to reach OpenFoodFacts", 502, str(e))

    return jsonify(data), 200


@app.route("/inventory/<int:item_id>/enrich", methods=["POST"])
def enrich_inventory_item(item_id):
    item = find_item(item_id)
    if not item:
        return error("NOT_FOUND", f"Item {item_id} not found", 404)

    barcode = item.get("barcode")
    if not barcode:
        return error("BAD_REQUEST", "Item has no barcode to enrich with", 400)

    try:
        data = fetch_product_by_barcode(barcode)
    except Exception as e:
        return error("BAD_GATEWAY", "Failed to reach OpenFoodFacts", 502, str(e))

    if data.get("status") != 1 or "product" not in data:
        return error("NOT_FOUND", f"No OpenFoodFacts product found for barcode {barcode}", 404)

    # Merge rather than overwrite
    item["product"] = merge_product_fields(item.get("product", {}), data["product"])
    item["status"] = data.get("status", 1)

    return jsonify(item), 200


# ----------------------------
# Run
# ----------------------------
if __name__ == "__main__":
    app.run(debug=True)
 