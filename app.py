from flask import Flask, jsonify, request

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


# ----------------------------
# Routes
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
            ]
        }
    ), 200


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

    # Only update fields provided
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
        # Merge product fields (partial update)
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
# Run
# ----------------------------
if __name__ == "__main__":
    app.run(debug=True)
