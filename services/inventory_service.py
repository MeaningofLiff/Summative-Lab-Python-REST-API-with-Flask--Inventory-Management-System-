# services/inventory_service.py

INVENTORY = [
    {
        "id": 1,
        "barcode": "123456789",
        "price": 4.99,
        "stock": 10,
        "product": {
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "ingredients_text": "Filtered water, almonds, cane sugar"
        }
    }
]

def get_all_items():
    return INVENTORY

def get_item_by_id(item_id):
    return next((item for item in INVENTORY if item["id"] == item_id), None)

def create_item(data):
    new_id = max(item["id"] for item in INVENTORY) + 1 if INVENTORY else 1
    data["id"] = new_id
    INVENTORY.append(data)
    return data

def update_item(item_id, updates):
    item = get_item_by_id(item_id)
    if not item:
        return None
    item.update(updates)
    return item

def delete_item(item_id):
    global INVENTORY
    item = get_item_by_id(item_id)
    if not item:
        return None
    INVENTORY = [i for i in INVENTORY if i["id"] != item_id]
    return item
 