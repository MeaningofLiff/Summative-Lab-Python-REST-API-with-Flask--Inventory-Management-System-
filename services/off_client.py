import requests

BASE_URL = "https://world.openfoodfacts.net/api/v2"


def fetch_product_by_barcode(barcode: str) -> dict:
    """
    Fetch product details from OpenFoodFacts using a barcode.
    """
    url = f"{BASE_URL}/product/{barcode}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def search_products(query: str, page: int = 1, page_size: int = 10) -> dict:
    """
    Search OpenFoodFacts products by product name.
    """
    url = "https://world.openfoodfacts.net/cgi/search.pl"
    params = {
        "search_terms": query,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page": page,
        "page_size": page_size,
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()
 