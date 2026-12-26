import os
import time
from tavily import TavilyClient
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from dotenv import load_dotenv

from app.schemas import InvoiceData, MarketSearchResult

load_dotenv()

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

CURRENCY_TO_COUNTRY = {
    "EGP": "Egypt",
    "SAR": "Saudi Arabia",
    "AED": "UAE",
    "KWD": "Kuwait",
    "QAR": "Qatar",
    "USD": "USA",
    "EUR": "Europe",
    "GBP": "UK",
}


def get_country_from_currency(currency: str) -> str:
    """Return the target country name based on the invoice currency code."""
    return CURRENCY_TO_COUNTRY.get(currency.upper().strip(), "Egypt")


def search_product_price(product_name: str, country: str = "Egypt") -> str:
    """Search the web for the current market price of a specific product."""
    query = f"price of {product_name} in {country}"
    response = tavily_client.search(query=query, max_results=3)

    results_text = []
    for res in response.get("results", []):
        title = res.get("title", "No title")
        url = res.get("url", "")
        content = res.get("content", "")
        results_text.append(f"Title: {title}\nURL: {url}\nContent: {content}")

    return "\n---\n".join(results_text)


def get_market_prices(invoice_data: InvoiceData, country: str | None = None) -> MarketSearchResult:
    """
    Filter valid invoice items (keeping a single product even if no price was provided),
    detect target country from currency if not provided,
    search the web for single-unit market prices, and return structured results.
    """
    target_country = country or get_country_from_currency(invoice_data.currency)
    search_context = []

    valid_items = [item for item in invoice_data.items if item.price and item.price > 0]
    # If it's a single product with no price provided yet, keep it so we can fetch its market price
    if not valid_items and len(invoice_data.items) == 1:
        valid_items = invoice_data.items

    for item in valid_items:
        qty = item.quantity if item.quantity and item.quantity > 0 else 1.0
        unit_price = (
            item.unit_price
            if item.unit_price and item.unit_price > 0
            else round(item.price / qty, 2)
        )
        raw_results = search_product_price(item.name, country=target_country)

        search_context.append(
            f"Item: {item.name}\n"
            f"Quantity: {qty}\n"
            f"Unit Price (Rate): {unit_price} {invoice_data.currency}\n"
            f"Line Total: {item.price} {invoice_data.currency}\n"
            f"Web Search Results:\n{raw_results}\n"
        )

    combined_context = "\n====================\n".join(search_context)

    prompt = (
        f"You are a pricing research assistant targeting the {target_country} market ({invoice_data.currency}). "
        "Based ONLY on the web search results provided below, determine the average market price "
        "for a SINGLE unit (or single hour/service) of each item, pick the most relevant source URL, and write a brief note. "
        "Also populate `store_prices` with every store/website name, its exact price, and URL found in the search results. "
        "Also pay attention to condition details in the item name (such as battery health % or defects): "
        "if a used device has very low/0% battery health, mention in `notes` that a battery replacement cost should be deducted from the market price. "
        "Also extract ONLY the store or website name (e.g., Amazon Egypt, Noon, B.TECH) offering the lowest reliable price into `best_place_name` (name only, no URLs or extra description; set to null if unclear). "
        "Keep quantity, unit_price, and invoice_price matching the input values exactly. "
        "If no exact price is found in the search results, set market_price_avg to 0.0 and explain why in notes. "
        "Do NOT invent prices or URLs.\n\n"
        f"{combined_context}"
    )

    for attempt in range(3):
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MarketSearchResult,
                    temperature=0.0,
                ),
            )
            return MarketSearchResult.model_validate_json(response.text)
        except ServerError as e:
            if attempt < 2:
                print(f"Server busy (503). Retrying in 2 seconds... (Attempt {attempt + 1}/3)")
                time.sleep(2)
            else:
                raise e