import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from app.agents.vision_agent import extract_invoice_data, extract_product_data
from app.agents.pricing_agent import get_market_prices
from app.agents.advisor_agent import generate_final_report
from app.schemas import FinalInvoiceReport
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="FairPrice-Agent API",
    description="Multi-agent AI system that extracts invoice items, benchmarks market prices, and provides buying advice.",
    version="1.0.0",
)

UPLOAD_DIR = Path("temp_uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def serve_home():
    return FileResponse("static/index.html")

@app.get("/")
def serve_home():
    return FileResponse("static/index.html")


@app.get("/analyzer")
def serve_analyzer():
    return FileResponse("static/analyzer.html")


@app.post("/analyze-invoice", response_model=FinalInvoiceReport)
async def analyze_invoice(file: UploadFile = File(...)):
    """
    Upload an invoice image (PNG/JPG) to run the 3-agent pipeline:
1. Vision Agent: Extracts items and currency from the invoice.
2. Pricing Agent: Searches live market prices using Tavily.
3. Advisor Agent: Analyzes savings/losses and returns a structured report.
    """
    allowed_types = {"image/png", "image/jpeg", "image/jpg"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PNG or JPG image.",
        )

    temp_path = UPLOAD_DIR / file.filename
    try:
        # Save uploaded file temporarily
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Agent 1: Extract invoice data
        invoice_data = extract_invoice_data(str(temp_path))

        # Agent 2: Search market prices based on invoice currency
        market_results = get_market_prices(invoice_data)

        # Agent 3: Generate final analysis report
        final_report = generate_final_report(market_results)

        return final_report

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")

    finally:
        # Clean up temporary file after processing
        if temp_path.exists():
            os.remove(temp_path)


@app.post("/analyze-product", response_model=FinalInvoiceReport)
async def analyze_product(
    file: UploadFile = File(...),
    user_price: float | None = Form(None),
    currency: str = Form("EGP"),
    extra_details: str | None = Form(None),
):
    """
    Upload a product / box / price-tag image (PNG/JPG) before buying:
1. Vision Agent: Extracts product name (and price if visible on tag).
2. Pricing Agent: Searches live market prices using Tavily and finds best_place_name.
3. Advisor Agent: Returns deal verdict and cheapest place recommendation.
    """
    allowed_types = {"image/png", "image/jpeg", "image/jpg"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PNG or JPG image.",
        )

    temp_path = UPLOAD_DIR / f"product_{file.filename}"
    try:
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Agent 1: Extract product data from image (with optional user_price & extra_details)
        product_data = extract_product_data(
            str(temp_path),
            user_price=user_price,
            currency=currency,
            extra_details=extra_details,
        )

        # Agent 2: Search market prices based on currency
        market_results = get_market_prices(product_data)

        # Agent 3: Generate final analysis report
        final_report = generate_final_report(market_results)

        return final_report

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")

    finally:
        if temp_path.exists():
            os.remove(temp_path)