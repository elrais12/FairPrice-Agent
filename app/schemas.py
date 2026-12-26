from typing import List, Optional
from pydantic import BaseModel, Field


class InvoiceItem(BaseModel):
    name: str = Field(..., description="Name of the part or service as shown on the invoice")
    quantity: float = Field(default=1.0, description="Quantity or hours billed; defaults to 1.0")
    unit_price: Optional[float] = Field(
        default=None,
        description="Price per single unit/rate, NOT the line total"
    )
    price: float = Field(..., description="Total line price listed on the invoice (quantity * unit_price)")


class InvoiceData(BaseModel):
    category: Optional[str] = Field(
        default=None,
        description="Invoice category, e.g., car maintenance, home appliances, renovation"
    )
    items: List[InvoiceItem] = Field(..., description="List of extracted items from the invoice")
    currency: str = Field(default="EGP", description="Currency code; defaults to Egyptian Pound (EGP)")


class StorePrice(BaseModel):
    store_name: str = Field(..., description="Store or website name, e.g., B.TECH, Noon, Amazon Egypt")
    price: float = Field(..., description="Price found at this store")
    url: Optional[str] = Field(default=None, description="Direct link to the store listing")


class ItemPriceInfo(BaseModel):
    item_name: str = Field(..., description="The name of the item as it appeared on the invoice")
    quantity: float = Field(default=1.0, description="Quantity or hours billed")
    unit_price: float = Field(..., description="Invoice price for a single unit/rate")
    invoice_price: float = Field(..., description="Total invoice line price (quantity * unit_price)")
    market_price_avg: float = Field(..., description="Average market price found for a SINGLE unit")
    source_url: str = Field(..., description="The URL of the source where the price was found")
    best_place_name: Optional[str] = Field(
        default=None,
        description="Store or website name only (e.g., Amazon Egypt, Noon, B.TECH) offering the lowest reliable price"
    )
    store_prices: List[StorePrice] = Field(
        default_factory=list,
        description="List of actual prices found across different stores/websites"
    )
    notes: str = Field(..., description="A brief note on any major price difference or item details")


class MarketSearchResult(BaseModel):
    results: List[ItemPriceInfo]


class ItemAnalysis(BaseModel):
    item_name: str = Field(..., description="The name of the item")
    quantity: float = Field(default=1.0, description="Quantity or hours billed")
    invoice_price: float = Field(..., description="Total line price from the invoice")
    market_price_avg: float = Field(..., description="Total market average price (unit market avg * quantity)")
    price_difference: float = Field(..., description="Difference: invoice_price - market_price_avg")
    percentage_diff: float = Field(..., description="Percentage difference from market price")
    verdict: str = Field(..., description="One of: 'GREAT DEAL', 'FAIR', 'OVERPRICED', 'PRICE CHECK', or 'UNKNOWN'")
    best_place_name: Optional[str] = Field(
        default=None,
        description="Store or website name only offering a cheaper price when available"
    )
    store_prices: List[StorePrice] = Field(
        default_factory=list,
        description="List of actual prices found across different stores/websites"
    )
    advice: str = Field(..., description="Short practical advice for the buyer")


class FinalInvoiceReport(BaseModel):
    overall_verdict: str = Field(..., description="Overall evaluation of the invoice")
    total_invoice_cost: float = Field(..., description="Sum of all invoice line prices")
    total_market_avg: float = Field(..., description="Sum of all quantity-adjusted market average prices")
    total_savings_or_loss: float = Field(..., description="total_market_avg - total_invoice_cost")
    summary: str = Field(..., description="A clear summary paragraph for the buyer")
    items_analysis: List[ItemAnalysis]