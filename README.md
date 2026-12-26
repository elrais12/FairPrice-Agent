---
title: FairPrice-Agent
emoji: 🧾
colorFrom: blue
colorTo: green
sdk: gradio
app_file: hf_app.py
pinned: false
---


# FairPrice-Agent

Multi-agent AI system that analyzes product, box, price-tag, and invoice images, benchmarks prices against live market data, and provides transparent buying advice with store-by-store breakdowns.

## Features
- **Pre-Purchase & Post-Purchase Modes:** Check a single product/box/price tag before paying, or audit a full invoice/receipt after buying.
- **Extra Specs Input:** Add optional details (storage, size, horsepower, battery health, etc.) to refine market searches.
- **Price Check Mode:** Fetches average market prices and store listings even when no price is provided.
- **Detected Items Preview:** Shows what was extracted from the image so you can verify accuracy.
- **Store-by-Store Breakdown:** Displays prices across multiple stores with direct links and cheapest-store recommendations.
- **Quantity-Adjusted Arithmetic & Verdicts:** Computes exact totals and assigns verdicts (`GREAT DEAL`, `FAIR`, `OVERPRICED`, `PRICE CHECK`, `UNKNOWN`).

## Tech Stack
- **Backend:** Python, FastAPI, Pydantic, Uvicorn
- **AI & Search:** Google Gemini API (`gemini-3.5-flash-lite`), Tavily Search API
- **Frontend:** HTML, Tailwind CSS, JavaScript

## Setup & Run Locally
1. Clone the repository:
   ```bash
   git clone [https://github.com/elrais12/FairPrice-Agent.git](https://github.com/elrais12/FairPrice-Agent.git)
   cd FairPrice-Agent