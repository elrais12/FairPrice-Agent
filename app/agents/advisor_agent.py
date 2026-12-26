import os
import time
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from dotenv import load_dotenv

from app.schemas import MarketSearchResult, FinalInvoiceReport

load_dotenv()
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def generate_final_report(market_results: MarketSearchResult) -> FinalInvoiceReport:
    """
    Analyze market search results using Gemini for advice and summary,
    then enforce exact quantity-adjusted arithmetic and verdict rules in Python.
    """
    data_json = market_results.model_dump_json(indent=2)

    prompt = (
        "You are an expert procurement and pricing advisor. "
        "Analyze the following comparison between invoice line items and single-unit market average prices. "
        "For each item, compare the unit_price against market_price_avg (or invoice_price vs market_price_avg * quantity). "
        "If invoice_price is 0 (no price provided), tell the buyer the fair average market price and where to buy it. "
        "If the item name mentions poor condition or very low battery health (e.g., 0% or below 80%), warn the buyer in `advice` that the price should be significantly lower than a normal market unit due to repair/battery replacement costs. "
        "If an item is overpriced and `best_place_name` is provided, mention that store name only in the advice. "
        "Give short practical advice for each item and write a clear overall summary.\n\n"
        f"{data_json}"
    )

    for attempt in range(3):
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=FinalInvoiceReport,
                    temperature=0.0,
                ),
            )
            report = FinalInvoiceReport.model_validate_json(response.text)

            # Map quantities, single-unit market prices, cheapest store names, and store breakdowns
            qty_map = {r.item_name: (r.quantity or 1.0) for r in market_results.results}
            mkt_unit_map = {r.item_name: r.market_price_avg for r in market_results.results}
            place_map = {r.item_name: r.best_place_name for r in market_results.results}
            sources_map = {r.item_name: r.store_prices for r in market_results.results}

            # Enforce exact quantity-adjusted arithmetic and verdict rules in Python
            valid_analysis = [item for item in report.items_analysis if item.invoice_price > 0]
            # Keep single product even if no price was entered (market price check mode)
            if not valid_analysis and len(report.items_analysis) == 1:
                valid_analysis = report.items_analysis

            for item in valid_analysis:
                qty = qty_map.get(item.item_name, item.quantity or 1.0)
                unit_mkt = mkt_unit_map.get(item.item_name, item.market_price_avg)
                line_mkt = round(unit_mkt * qty, 2)

                item.quantity = qty
                item.market_price_avg = line_mkt
                item.price_difference = round(item.invoice_price - line_mkt, 2)
                item.store_prices = sources_map.get(item.item_name, [])

                if item.invoice_price <= 0:
                    item.percentage_diff = 0.0
                    item.verdict = "PRICE CHECK"
                    item.best_place_name = place_map.get(item.item_name)
                elif line_mkt > 0:
                    item.percentage_diff = round((item.price_difference / line_mkt) * 100, 2)
                    if item.percentage_diff <= 0:
                        item.verdict = "GREAT DEAL"
                    elif item.percentage_diff > 10:
                        item.verdict = "OVERPRICED"
                    else:
                        item.verdict = "FAIR"
                    item.best_place_name = (
                        place_map.get(item.item_name) if item.verdict == "OVERPRICED" else None
                    )
                else:
                    item.percentage_diff = 0.0
                    item.verdict = "UNKNOWN"
                    item.best_place_name = None

            report.items_analysis = valid_analysis

            # Exclude UNKNOWN items (market_price_avg == 0) from savings comparison
            comparable = [i for i in valid_analysis if i.market_price_avg > 0]
            report.total_invoice_cost = round(sum(i.invoice_price for i in valid_analysis), 2)
            report.total_market_avg = round(sum(i.market_price_avg for i in comparable), 2)
            comparable_invoice = round(sum(i.invoice_price for i in comparable), 2)
            report.total_savings_or_loss = (
                round(report.total_market_avg - comparable_invoice, 2)
                if comparable_invoice > 0
                else 0.0
            )

            total_diff_pct = (
                ((comparable_invoice - report.total_market_avg) / report.total_market_avg) * 100
                if report.total_market_avg > 0
                else 0.0
            )

            if not comparable or comparable_invoice <= 0:
                report.overall_verdict = "PRICE CHECK"
            elif total_diff_pct <= 0:
                report.overall_verdict = "GREAT DEAL"
            elif total_diff_pct > 10:
                report.overall_verdict = "OVERPRICED"
            else:
                report.overall_verdict = "FAIR"

            return report
        except ServerError as e:
            if attempt < 2:
                print(f"Server busy (503). Retrying in 2 seconds... (Attempt {attempt + 1}/3)")
                time.sleep(2)
            else:
                raise e