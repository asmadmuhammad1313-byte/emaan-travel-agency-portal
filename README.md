# Emaan Travel Agency portal

An Urdu/English-ready flight desk starter for Emaan Travel Agency, owned by Umer Farooq.

## Current features

- Collects an origin, destination, travel dates, passenger count, and cabin class.
- Opens a Google Flights route search from the entered route details.
- Lets the agent manually compare supplier fares, baggage, and fare notes during the current browser session.
- Does not fabricate fares, issue tickets, collect passenger passport data, or charge customers.

## Important setup needed for real fare search and ticketing

Real-time fare results and issuing a ticket require an approved airline/GDS/consolidator API and credentials. Ask the current ticket wholesaler whether it offers an agent API and production ticket issuance. Keep API secrets in the hosting provider's private secrets settings, never in this public source code.

The app currently keeps saved route/quote data in Streamlit session state only. It resets when the session or app restarts; add private authentication and persistent storage before using it for ongoing agency records or multiple staff.

## Run

```bash
python -m venv .venv
pip install -r requirements.txt
streamlit run app.py
```

## Search links

After saving a route, the portal provides a Google Flights search link and links to official booking pages for PIA, Airblue, Emirates, Qatar Airways, and Etihad. Airline pages may require the agent to enter the route and travel dates again. The links are search shortcuts only; they do not connect this portal to airline inventory or enable agency ticket issuance.
