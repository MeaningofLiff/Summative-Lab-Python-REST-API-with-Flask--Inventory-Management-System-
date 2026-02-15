import argparse
import json
import sys
import requests

BASE_URL = "http://127.0.0.1:5000"


def pretty(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def request_json(method, path, json_body=None, params=None):
    url = f"{BASE_URL}{path}"
    try:
        resp = requests.request(method, url, json=json_body, params=params, timeout=10)
        # Try to decode JSON for nicer output
        try:
            data = resp.json()
        except Exception:
            data = {"raw": resp.text}

        return resp.status_code, data
    except requests.RequestException as e:
        return 0, {"error": "Failed to connect to API", "details": str(e)}


def cmd_list(_args):
    status, data = request_json("GET", "/inventory")
    print(f"Status: {status}")
    pretty(data)


def cmd_view(args):
    status, data = request_json("GET", f"/inventory/{args.id}")
    print(f"Status: {status}")
    pretty(data)


def cmd_add(args):
    payload = {
        "barcode": args.barcode,
        "price": args.price,
        "stock": args.stock,
        "product": {}
    }
    if args.name:
        payload["product"]["product_name"] = args.name
    if args.brand:
        payload["product"]["brands"] = args.brand

    status, data = request_json("POST", "/inventory", json_body=payload)
    print(f"Status: {status}")
    pretty(data)


def cmd_update(args):
    patch = {}
    if args.price is not None:
        patch["price"] = args.price
    if args.stock is not None:
        patch["stock"] = args.stock
    if args.barcode is not None:
        patch["barcode"] = args.barcode

    if not patch:
        print("Nothing to update. Provide --price and/or --stock and/or --barcode")
        sys.exit(1)

    status, data = request_json("PATCH", f"/inventory/{args.id}", json_body=patch)
    print(f"Status: {status}")
    pretty(data)


def cmd_delete(args):
    status, data = request_json("DELETE", f"/inventory/{args.id}")
    print(f"Status: {status}")
    pretty(data)


def cmd_find(args):
    status, data = request_json("GET", f"/openfoodfacts/product/{args.barcode}")
    print(f"Status: {status}")
    pretty(data)


def cmd_search(args):
    status, data = request_json("GET", "/openfoodfacts/search", params={"query": args.query})
    print(f"Status: {status}")
    pretty(data)


def cmd_enrich(args):
    status, data = request_json("POST", f"/inventory/{args.id}/enrich")
    print(f"Status: {status}")
    pretty(data)


def build_parser():
    parser = argparse.ArgumentParser(description="Inventory CLI (talks to Flask API)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List all inventory items")
    p_list.set_defaults(func=cmd_list)

    p_view = sub.add_parser("view", help="View one inventory item by id")
    p_view.add_argument("--id", type=int, required=True)
    p_view.set_defaults(func=cmd_view)

    p_add = sub.add_parser("add", help="Add an inventory item")
    p_add.add_argument("--barcode", type=str, required=True)
    p_add.add_argument("--price", type=float, default=0.0)
    p_add.add_argument("--stock", type=int, default=0)
    p_add.add_argument("--name", type=str, help="Optional product name")
    p_add.add_argument("--brand", type=str, help="Optional brand")
    p_add.set_defaults(func=cmd_add)

    p_update = sub.add_parser("update", help="Update fields for an inventory item")
    p_update.add_argument("--id", type=int, required=True)
    p_update.add_argument("--price", type=float)
    p_update.add_argument("--stock", type=int)
    p_update.add_argument("--barcode", type=str)
    p_update.set_defaults(func=cmd_update)

    p_delete = sub.add_parser("delete", help="Delete an inventory item")
    p_delete.add_argument("--id", type=int, required=True)
    p_delete.set_defaults(func=cmd_delete)

    p_find = sub.add_parser("find", help="Find a product on OpenFoodFacts by barcode")
    p_find.add_argument("--barcode", type=str, required=True)
    p_find.set_defaults(func=cmd_find)

    p_search = sub.add_parser("search", help="Search OpenFoodFacts by name")
    p_search.add_argument("--query", type=str, required=True)
    p_search.set_defaults(func=cmd_search)

    p_enrich = sub.add_parser("enrich", help="Enrich an inventory item from OpenFoodFacts")
    p_enrich.add_argument("--id", type=int, required=True)
    p_enrich.set_defaults(func=cmd_enrich)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
