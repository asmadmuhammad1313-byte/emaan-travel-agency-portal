from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import quote_plus

import streamlit as st


st.set_page_config(
    page_title="Emaan Travel Agency | Flight Desk",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600;700&family=Inter:wght@400;500;600;700;800&display=swap');
    :root { --navy:#101d35; --teal:#117c78; --gold:#e4b459; --ink:#182335; --muted:#637087; }
    .stApp { background:linear-gradient(180deg,#f5f7fb 0%,#edf2f8 100%); }
    .block-container { max-width:1180px; padding-top:1.4rem; padding-bottom:3rem; }
    .hero { padding:1.6rem 1.8rem; border-radius:24px; color:#fff; background:linear-gradient(118deg,#101d35 0%,#17375c 58%,#117c78 100%); box-shadow:0 16px 36px #13294924; }
    .hero-top { display:flex; align-items:center; justify-content:space-between; gap:1rem; }
    .hero h1 { margin:0; font-family:Inter,system-ui,sans-serif; font-size:2.1rem; font-weight:800; letter-spacing:-.04em; }
    .hero .urdu { margin:.18rem 0 0; font-family:'Noto Nastaliq Urdu',serif; font-size:1.45rem; }
    .hero p { margin:.55rem 0 0; color:#d7e2f0; font-size:.98rem; }
    .owner { padding:.5rem .8rem; background:#ffffff18; border:1px solid #ffffff30; border-radius:999px; white-space:nowrap; color:#f9f5e9; }
    .trust-note { border-right:4px solid var(--gold); border-radius:12px; padding:.85rem 1rem; background:#fff9ea; color:#5d4a25; margin:1rem 0; }
    .metric-card { padding:1rem 1.1rem; border-radius:16px; background:#fff; border:1px solid #e3e9f1; box-shadow:0 4px 14px #182c4710; }
    .metric-card small { color:#637087; display:block; }
    .metric-card strong { color:#101d35; font-size:1.25rem; }
    .fare-card { border:1px solid #dfe7ee; border-radius:16px; background:white; padding:1rem; margin:.6rem 0; }
    .fare-title { color:#101d35; font-size:1.1rem; font-weight:700; }
    .fare-price { color:#117c78; font-size:1.25rem; font-weight:800; }
    [data-testid="stMetric"] { background:white; border:1px solid #e3e9f1; border-radius:14px; padding:.8rem; }
    @media(max-width:700px) { .hero {padding:1.2rem}.hero h1{font-size:1.55rem}.hero-top{align-items:flex-start;flex-direction:column}.owner{white-space:normal} }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_state() -> None:
    st.session_state.setdefault("search", None)
    st.session_state.setdefault("quotes", [])


init_state()

st.markdown(
    """
    <div class="hero">
      <div class="hero-top">
        <div>
          <h1>✈️ Emaan Travel Agency</h1>
          <div class="urdu" dir="rtl">ایمان ٹریول ایجنسی</div>
        </div>
        <div class="owner">Owner · Umer Farooq</div>
      </div>
      <p>Flight search desk · Compare supplier fares · Prepare customer quotes</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="trust-note"><b>Fare accuracy:</b> Live airline prices are not connected yet. This portal will not invent ticket prices. Confirm availability, baggage, taxes, fare rules, and ticketing terms with your supplier before quoting or buying.</div>',
    unsafe_allow_html=True,
)

summary = st.columns(3)
for col, label, value in zip(
    summary,
    ["Latest route", "Supplier quotes", "Lowest saved fare"],
    [
        (st.session_state.search or {}).get("route", "Not searched"),
        str(len(st.session_state.quotes)),
        (
            f"PKR {min(q['price'] for q in st.session_state.quotes):,.0f}"
            if st.session_state.quotes
            else "—"
        ),
    ],
):
    col.markdown(
        f'<div class="metric-card"><small>{label}</small><strong>{value}</strong></div>',
        unsafe_allow_html=True,
    )

search_tab, quotes_tab, setup_tab = st.tabs(
    ["🔎 Search a route", "💼 Compare supplier quotes", "🔌 Live fare connection"]
)

with search_tab:
    st.subheader("Search flight options")
    st.caption("Enter the route and dates your customer requested. For now, search opens a flight comparison site; fares must be checked with the issuing supplier.")
    with st.form("flight_search", clear_on_submit=False):
        a, b = st.columns(2)
        origin = a.text_input("From city / airport", placeholder="Islamabad or ISB")
        destination = b.text_input("To city / country", placeholder="Dubai or DXB")
        c, d, e = st.columns(3)
        depart = c.date_input("Departure date", value=date.today() + timedelta(days=7), min_value=date.today())
        return_trip = d.checkbox("Return flight", value=False)
        return_date = e.date_input("Return date", value=date.today() + timedelta(days=14), min_value=date.today())
        f, g, h = st.columns(3)
        adults = f.number_input("Adults", min_value=1, max_value=9, value=1, step=1)
        children = g.number_input("Children", min_value=0, max_value=8, value=0, step=1)
        cabin = h.selectbox("Cabin", ["Economy", "Premium economy", "Business", "First"])
        submitted = st.form_submit_button("Save search details", type="primary", use_container_width=True)

    if submitted:
        if not origin.strip() or not destination.strip():
            st.error("Please enter both origin and destination.")
        elif origin.strip().casefold() == destination.strip().casefold():
            st.error("Origin and destination must be different.")
        elif return_trip and return_date <= depart:
            st.error("Return date must be after departure date.")
        else:
            st.session_state.search = {
                "origin": origin.strip(),
                "destination": destination.strip(),
                "depart": depart,
                "return": return_date if return_trip else None,
                "adults": int(adults),
                "children": int(children),
                "cabin": cabin,
                "route": f"{origin.strip()} → {destination.strip()}",
            }
            st.success("Route saved. Open a fare search below, then record actual supplier offers in Compare supplier quotes.")

    current = st.session_state.search
    if current:
        return_text = f" returning {current['return'].strftime('%d %b %Y')}" if current["return"] else " one-way"
        search_query = (
            f"Flights from {current['origin']} to {current['destination']} on "
            f"{current['depart'].strftime('%d %b %Y')}{return_text}; "
            f"{current['adults']} adults, {current['children']} children, {current['cabin']}"
        )
        st.markdown(f"**Current request:** {current['route']} · {current['depart'].strftime('%d %b %Y')}{return_text}")
        st.link_button(
            "Open Google Flights search",
            "https://www.google.com/travel/flights?q=" + quote_plus(search_query),
            use_container_width=True,
        )
        st.markdown("#### Check directly with an airline")
        st.caption("These links open official airline booking pages. Re-enter the route and dates there to confirm live availability and the final fare.")
        airline_sites = [
            ("PIA", "https://www.piac.com.pk/"),
            ("Airblue", "https://www.airblue.com/"),
            ("Emirates", "https://www.emirates.com/english/book/"),
            ("Qatar Airways", "https://www.qatarairways.com/en/book.html"),
            ("Etihad Airways", "https://www.etihad.com/en/book"),
        ]
        airline_columns = st.columns(len(airline_sites))
        for column, (airline, url) in zip(airline_columns, airline_sites):
            column.link_button(airline, url, use_container_width=True)
        st.info("External search prices are estimates. They are not ticket inventory or a booking. Verify the final price and book through your authorized supplier.")

with quotes_tab:
    st.subheader("Compare actual supplier offers")
    st.caption("After checking an itinerary with your airline, wholesaler, or consolidator, record the quote here. Lowest PKR fare is highlighted for this browser session.")
    with st.form("add_quote", clear_on_submit=True):
        q1, q2, q3 = st.columns([1.2, 1, 1])
        supplier = q1.text_input("Supplier / airline", placeholder="Your consolidator")
        price = q2.number_input("Total fare (PKR)", min_value=0, value=0, step=1000)
        seats = q3.number_input("Seats available", min_value=1, value=1, step=1)
        q4, q5 = st.columns(2)
        baggage = q4.text_input("Baggage included", placeholder="e.g. 20 kg")
        fare_note = q5.text_input("Fare / change note", placeholder="Refundable? Change fee?")
        quote_submitted = st.form_submit_button("Add supplier quote", type="primary")
    if quote_submitted:
        if not supplier.strip() or price <= 0:
            st.error("Enter a supplier and a positive PKR fare.")
        else:
            st.session_state.quotes.append(
                {
                    "supplier": supplier.strip(),
                    "price": int(price),
                    "seats": int(seats),
                    "baggage": baggage.strip() or "Not confirmed",
                    "note": fare_note.strip() or "Confirm rules with supplier",
                    "route": (st.session_state.search or {}).get("route", "Route not set"),
                    "date": (st.session_state.search or {}).get("depart", date.today()).isoformat(),
                }
            )
            st.rerun()

    if st.session_state.quotes:
        quotes = sorted(st.session_state.quotes, key=lambda q: q["price"])
        st.markdown("#### Lowest recorded first")
        for idx, q in enumerate(quotes):
            badge = " · LOWEST RECORDED" if idx == 0 else ""
            with st.container(border=True):
                left, right = st.columns([3, 1])
                left.markdown(f"**{q['supplier']}**{badge}  \n{q['route']} · {q['date']} · {q['seats']} seat(s)")
                left.caption(f"Baggage: {q['baggage']} · {q['note']}")
                right.metric("Total fare", f"PKR {q['price']:,}")
        if st.button("Clear quotes from this session"):
            st.session_state.quotes = []
            st.rerun()
    else:
        st.info("No supplier quotes recorded in this session yet.")

with setup_tab:
    st.subheader("Connect live fare and ticketing supplier")
    st.markdown(
        """
        To show real ticket options in this portal, Emaan Travel Agency needs a supplier that permits agency API access. Examples include an airline consolidator, GDS, or approved fare-search partner.

        **Ask your ticket wholesaler:**

        - Do you provide an agent booking portal or a flight-search API?
        - Can you provide API documentation and a test account?
        - Does your agreement allow ticket issuance, cancellations, changes, and refunds through the API?
        - Which markets, airlines, payment method, and currency are supported?

        Never put API keys in a public GitHub repository or send passwords in chat. Once the supplier is known, its credentials should be stored in the hosting provider's private secrets settings.
        """
    )
    st.warning("Amadeus Self-Service production booking requires an eligible market and a consolidator contract for ticket issuance. Skyscanner API access requires partnership approval and is intended to send travellers to booking partners. Neither creates guaranteed 'very low' negotiated fares by itself.")

st.divider()
st.caption("Emaan Travel Agency · Umer Farooq · Search and quotes only until an approved supplier is connected.")
