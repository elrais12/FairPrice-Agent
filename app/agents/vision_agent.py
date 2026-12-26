from pathlib import Path
from google import genai
from google.genai import types
from app.config import settings
from app.schemas import InvoiceData


def extract_invoice_data(image_path: str) -> InvoiceData:
    """
    Reads an invoice image and extracts structured items using Gemini Vision.
    """
    # 1. Initialize the Gemini client with our API key from .env
    client = genai.Client(api_key=settings.gemini_api_key)

    # 2. Read the image file as raw bytes
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    image_bytes = path.read_bytes()

    # Determine the correct MIME type based on file extension
    mime_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"

    # 3. Clear prompt instructing Gemini what to extract
    prompt = (
        "Extract all items, prices, quantities, and the invoice category from this image. "
        "Be accurate and keep the item names as written on the invoice."
    )

    # 4. Call Gemini with Structured Outputs (forcing it to match InvoiceData)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=InvoiceData,
            temperature=0.0,
        ),
    )

    # 5. Parse the JSON string into a verified Pydantic InvoiceData object
    return InvoiceData.model_validate_json(response.text)


def extract_product_data(
    image_path: str,
    user_price: float | None = None,
    currency: str = "EGP",
    extra_details: str | None = None,
) -> InvoiceData:
    """
    Reads a product, box, or price-tag image and extracts a single structured item
    into InvoiceData so it plugs directly into the existing pricing and advisor agents.
    """
    client = genai.Client(api_key=settings.gemini_api_key)

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    image_bytes = path.read_bytes()
    mime_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"

    details_hint = (
        f" Additional details from the user to include in the item name: {extra_details.strip()}."
        if extra_details and extra_details.strip()
        else ""
    )

    prompt = (
        "This is a photo of a single product, its box/packaging, or a shelf price tag. "
        "Extract exactly ONE item with its full brand, product name, and model number if visible. "
        "If a price tag is clearly visible in the image, extract the price and currency; "
        "otherwise set price to 0.0 and quantity to 1.0."
        f"{details_hint}"
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=InvoiceData,
            temperature=0.0,
        ),
    )

    product_data = InvoiceData.model_validate_json(response.text)

    # Use user-selected currency if provided
    if currency:
        product_data.currency = currency.upper().strip()

    # Override extracted price if the user manually entered an offered price
    if user_price is not None and user_price > 0 and product_data.items:
        product_data.items[0].price = user_price
        product_data.items[0].unit_price = user_price
        product_data.items[0].quantity = 1.0

    # Ensure extra_details are included in the item name for accurate Tavily search
    if extra_details and extra_details.strip() and product_data.items:
        clean_details = extra_details.strip()
        if clean_details.lower() not in product_data.items[0].name.lower():
            product_data.items[0].name = f"{product_data.items[0].name} {clean_details}"

    return product_data