# Emaan Travel Agency portal

An Urdu/English-ready flight desk starter for Emaan Travel Agency, owned by Umer Farooq.

## Current features

- Collects an origin, destination, travel dates, passenger count, and cabin class.
- Opens a Google Flights route search from the entered route details.
- Lets the agent manually compare supplier fares, baggage, and fare notes during the current browser session.
- Does not fabricate fares, issue tickets, collect passenger passport data, or charge customers.

## SerpApi live fare search

The portal can search Google Flights through SerpApi and sort returned flight offers by price. It uses SerpApi's Google Flights Autocomplete API to resolve city names and its Google Flights API for fares. These are comparison results, not guaranteed agency/wholesale fares, seat inventory, or ticket issuance.

Add the API key to Streamlit's private **Manage app → Settings → Secrets** as:

```toml
SERPAPI_API_KEY = "your_serpapi_key"
```

Never commit this key to GitHub or share it in chat. SerpApi's free plan has a monthly search limit; new uncached city lookups also consume API requests. Confirm the live price and availability with your booking supplier before quoting or purchasing.

Ticket issuance still requires an authorized airline, GDS, or consolidator account. Ask your current wholesaler whether it offers an agent API and production ticket issuance.

The app currently keeps saved route/quote data in Streamlit session state only. It resets when the session or app restarts; add private authentication and persistent storage before using it for ongoing agency records or multiple staff.

## Run

```bash
python -m venv .venv
pip install -r requirements.txt
streamlit run app.py
```

## Search links

After saving a route, the portal provides a Google Flights search link and links to official booking pages for PIA, Airblue, Emirates, Qatar Airways, and Etihad. Airline pages may require the agent to enter the route and travel dates again. The links are search shortcuts only; they do not connect this portal to airline inventory or enable agency ticket issuance.

