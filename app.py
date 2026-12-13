from __future__ import annotations

from datetime import date, timedelta
from html import escape
import os
from urllib.parse import quote_plus, urlparse

import requests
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
    st.session_state.setdefault("live_results", None)
    st.session_state.setdefault("live_request_key", None)
    st.session_state.setdefault("booking_links", {})


init_state()


def get_serpapi_key() -> str:
    try:
        secret = st.secrets.get("SERPAPI_API_KEY", "")
    except Exception:
        secret = ""
    return str(secret or os.getenv("SERPAPI_API_KEY", "")).strip()


def serpapi_get(params: dict[str, object], api_key: str) -> dict:
    request_params = {**params, "api_key": api_key}
    try:
        response = requests.get(
            "https://serpapi.com/search.json", params=request_params, timeout=30
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        raise ValueError("The flight search took too long. Please try again.") from exc
    except requests.HTTPError as exc:
        if response.status_code == 429:
            raise ValueError("The SerpApi monthly search limit may have been reached.") from exc
        if response.status_code == 401:
            raise ValueError("SerpApi rejected the API key. Check that Streamlit Secrets contains the correct key from your SerpApi account.") from exc
        if response.status_code == 403:
            raise ValueError("SerpApi returned 403 Forbidden: this account or API key is not allowed to run this request. Check that the key belongs to your upgraded account and that the account is active.") from exc
        raise ValueError("SerpApi could not complete the request. Please try again later.") from exc
    except requests.RequestException as exc:
        raise ValueError("Could not connect to SerpApi. Please try again later.") from exc
    except ValueError as exc:
        raise ValueError("SerpApi returned an unreadable response.") from exc

    if payload.get("error"):
        raise ValueError(str(payload["error"]))
    return payload


@st.cache_data(ttl=3600, show_spinner=False)
def get_location_suggestions(query: str, api_key: str) -> list[dict]:
    payload = serpapi_get(
        {"engine": "google_flights_autocomplete", "q": query, "gl": "pk", "hl": "en"},
        api_key,
    )
    return payload.get("suggestions", [])


def location_label(location: dict) -> str:
    airport_ids = ", ".join(
        airport.get("id", "") for airport in location.get("airports", []) if airport.get("id")
    )
    suffix = f" · Airports: {airport_ids}" if airport_ids else ""
    description = location.get("description", "")
    return f"{location.get('name', 'Location')} — {description}{suffix}"


def search_live_flights(
    search: dict, origin_id: str, destination_id: str, api_key: str
) -> dict:
    cabin_codes = {"Economy": 1, "Premium economy": 2, "Business": 3, "First": 4}
    params: dict[str, object] = {
        "engine": "google_flights",
        "departure_id": origin_id,
        "arrival_id": destination_id,
        "outbound_date": search["depart"].isoformat(),
        "type": 1 if search["return"] else 2,
        "adults": search["adults"],
        "children": search["children"],
        "travel_class": cabin_codes.get(search["cabin"], 1),
        "currency": "PKR",
        "gl": "pk",
        "hl": "en",
        "sort_by": 2,
    }
    if search["return"]:
        params["return_date"] = search["return"].isoformat()
    return serpapi_get(params, api_key)


def find_booking_options(booking_token: str, api_key: str) -> list[dict]:
    payload = serpapi_get(
        {
            "engine": "google_flights",
            "booking_token": booking_token,
            "currency": "PKR",
            "gl": "pk",
            "hl": "en",
        },
        api_key,
    )
    return payload.get("booking_options", [])


def resolve_booking_url(booking_request: dict) -> str:
    """Resolve Google's booking redirect without accepting arbitrary target URLs."""
    url = str(booking_request.get("url", ""))
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"google.com", "www.google.com"}:
        return ""
    post_data = booking_request.get("post_data")
    try:
        if post_data:
            response = requests.post(
                url,
                data=str(post_data),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=20,
                allow_redirects=True,
            )
        else:
            response = requests.get(url, timeout=20, allow_redirects=True)
        final_url = urlparse(response.url)
        if response.ok and final_url.scheme == "https":
            return response.url
    except requests.RequestException:
        pass
    return ""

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

if get_serpapi_key():
    fare_note = '<div class="trust-note"><b>Fare accuracy:</b> Live search is enabled through SerpApi / Google Flights. These are search fares, not a ticket or guaranteed agency wholesale price. Confirm availability, baggage, taxes, and final fare with the booking supplier.</div>'
else:
    fare_note = '<div class="trust-note"><b>Setup needed:</b> Add your SerpApi key to Streamlit Secrets to enable live flight prices. Never add the key to GitHub or share it in chat.</div>'
st.markdown(fare_note, unsafe_allow_html=True)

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
    st.caption("Enter the route and dates, save the request, choose the matching cities or airports, then search live fares.")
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
            st.session_state.live_results = None
            st.session_state.live_request_key = None
            st.success("Route saved. Choose the matching cities below, then search live fares.")

    current = st.session_state.search
    if current:
        return_text = f" returning {current['return'].strftime('%d %b %Y')}" if current["return"] else " one-way"
        search_query = (
            f"Flights from {current['origin']} to {current['destination']} on "
            f"{current['depart'].strftime('%d %b %Y')}{return_text}; "
            f"{current['adults']} adults, {current['children']} children, {current['cabin']}"
        )
        st.markdown(f"**Current request:** {current['route']} · {current['depart'].strftime('%d %b %Y')}{return_text}")
        api_key = get_serpapi_key()
        if not api_key:
            st.info('To enable live prices, open Streamlit → Manage app → Settings → Secrets and add: `SERPAPI_API_KEY = "your_key"`.')
        else:
            try:
                with st.spinner("Finding matching cities and airports..."):
                    origin_suggestions = get_location_suggestions(current["origin"], api_key)
                    destination_suggestions = get_location_suggestions(current["destination"], api_key)
            except ValueError as exc:
                st.error(str(exc))
                origin_suggestions, destination_suggestions = [], []

            if not origin_suggestions or not destination_suggestions:
                st.warning("No matching airport or city was found. Try an airport code such as ISB, LHE, or DXB.")
            else:
                st.caption("Select the correct locations. A live search uses one SerpApi request; new city lookups may use two more requests.")
                location_columns = st.columns(2)
                origin_labels = {location_label(item): item for item in origin_suggestions}
                destination_labels = {location_label(item): item for item in destination_suggestions}
                selected_origin_label = location_columns[0].selectbox(
                    "Departure city / airport",
                    list(origin_labels),
                    key=f"serpapi_origin_choice_{current['origin']}",
                )
                selected_destination_label = location_columns[1].selectbox(
                    "Arrival city / airport",
                    list(destination_labels),
                    key=f"serpapi_destination_choice_{current['destination']}",
                )
                selected_origin_id = str(origin_labels[selected_origin_label].get("id", ""))
                selected_destination_id = str(destination_labels[selected_destination_label].get("id", ""))
                request_key = (
                    selected_origin_id,
                    selected_destination_id,
                    current["depart"].isoformat(),
                    current["return"].isoformat() if current["return"] else "one-way",
                    current["adults"],
                    current["children"],
                    current["cabin"],
                )

                if st.button("Search live flight prices", type="primary", use_container_width=True):
                    if not selected_origin_id or not selected_destination_id:
                        st.error("The selected location did not include a usable airport or city code.")
                    else:
                        try:
                            with st.spinner("Searching Google Flights prices..."):
                                st.session_state.live_results = search_live_flights(
                                    current, selected_origin_id, selected_destination_id, api_key
                                )
                                st.session_state.live_request_key = request_key
                        except ValueError as exc:
                            st.session_state.live_results = None
                            st.session_state.live_request_key = None
                            st.error(str(exc))

                live_results = st.session_state.live_results
                if live_results and st.session_state.live_request_key == request_key:
                    offers = live_results.get("best_flights", []) + live_results.get("other_flights", [])
                    offers = sorted(
                        [offer for offer in offers if isinstance(offer.get("price"), (int, float))],
                        key=lambda offer: offer["price"],
                    )
                    if not offers:
                        st.warning("No flight prices were returned for this route and date. Try another date or airport.")
                    else:
                        google_query = (
                            f"Flights from {selected_origin_id} to {selected_destination_id} "
                            f"on {current['depart'].isoformat()}"
                        )
                        if current["return"]:
                            google_query += f" returning {current['return'].isoformat()}"
                        google_flights_url = (
                            "https://www.google.com/travel/flights?q=" + quote_plus(google_query)
                        )
                        st.markdown(f"#### {len(offers)} flight options · lowest fare first")
                        for offer_index, offer in enumerate(offers):
                            segments = offer.get("flights", [])
                            airlines = list(dict.fromkeys(
                                segment.get("airline", "Airline") for segment in segments
                            ))
                            stops = max(len(segments) - 1, 0)
                            first_departure = segments[0].get("departure_airport", {}).get("time", "") if segments else ""
                            last_arrival = segments[-1].get("arrival_airport", {}).get("time", "") if segments else ""
                            total_minutes = offer.get("total_duration")
                            duration = (
                                f"{int(total_minutes) // 60}h {int(total_minutes) % 60}m"
                                if isinstance(total_minutes, (int, float)) else "Duration unavailable"
                            )
                            with st.container(border=True):
                                result_columns = st.columns([3, 1])
                                result_columns[0].markdown(f"**{' / '.join(airlines) or 'Airline not listed'}**")
                                result_columns[0].write(f"{first_departure} → {last_arrival} · {stops} stop(s) · {duration}")
                                result_columns[1].metric("Approx. fare", f"PKR {offer['price']:,.0f}")
                                if segments:
                                    result_columns[0].caption(" · ".join(
                                        f"{segment.get('flight_number', '')} {segment.get('departure_airport', {}).get('id', '')}–{segment.get('arrival_airport', {}).get('id', '')}".strip()
                                        for segment in segments
                                    ))
                                booking_token = offer.get("booking_token")
                                if booking_token:
                                    if st.button(
                                        "Find booking links",
                                        key=f"find_booking_{offer_index}",
                                    ):
                                        with st.spinner("Getting seller booking options..."):
                                            try:
                                                booking_options = find_booking_options(
                                                    str(booking_token), api_key
                                                )
                                                resolved_options = []
                                                for booking_option in booking_options:
                                                    separate = booking_option.get("separate_tickets", False)
                                                    parts = (
                                                        [("Departing", booking_option.get("departing")),
                                                         ("Returning", booking_option.get("returning"))]
                                                        if separate
                                                        else [("Book together", booking_option.get("together"))]
                                                    )
                                                    for part_label, part in parts:
                                                        if not isinstance(part, dict):
                                                            continue
                                                        booking_request = part.get("booking_request", {})
                                                        booking_url = resolve_booking_url(booking_request)
                                                        if booking_url:
                                                            resolved_options.append({
                                                                "seller": str(part.get("book_with", "Booking provider")),
                                                                "price": part.get("price"),
                                                                "label": part_label,
                                                                "url": booking_url,
                                                            })
                                                st.session_state.booking_links[str(booking_token)] = {
                                                    "options": resolved_options,
                                                    "found": bool(booking_options),
                                                }
                                            except ValueError as exc:
                                                st.session_state.booking_links[str(booking_token)] = {
                                                    "error": str(exc)
                                                }

                                    booking_result = st.session_state.booking_links.get(str(booking_token))
                                    if booking_result and booking_result.get("error"):
                                        st.error(booking_result["error"])
                                    elif booking_result:
                                        if booking_result.get("options"):
                                            st.caption("Choose a seller to continue. Check the final fare and passenger details on their site.")
                                            for option_index, booking_option in enumerate(booking_result["options"]):
                                                price = booking_option.get("price")
                                                label = f"{booking_option['label']}: {booking_option['seller']}"
                                                if isinstance(price, (int, float)):
                                                    label += f" · PKR {price:,.0f}"
                                                st.markdown(
                                                    '<a href="' + escape(booking_option["url"], quote=True) + '" target="_self" '
                                                    'style="display:block;text-align:center;padding:.65rem 1rem;margin-top:.4rem;'
                                                    'border:1px solid #117c78;border-radius:.5rem;color:#117c78;font-weight:600;">'
                                                    + escape(label) + '</a>',
                                                    unsafe_allow_html=True,
                                                )
                                        else:
                                            st.info("No direct seller booking link was returned for this fare. Use the Google Flights results link below to continue.")
                                else:
                                    st.caption("No direct booking link was provided for this fare.")
                                if google_flights_url:
                                    st.markdown(
                                        '<a href="' + escape(google_flights_url, quote=True) + '" target="_self" '
                                        'style="display:block;text-align:center;padding:.65rem 1rem;margin-top:.5rem;'
                                        'border:1px solid #117c78;border-radius:.5rem;color:#117c78;font-weight:600;">'
                                        'Open these flights in Google Flights</a>',
                                        unsafe_allow_html=True,
                                    )
                        if google_flights_url:
                            st.caption("Google Flights opens the matching route and dates. Select the same airline and times there, then continue to the seller to finish booking.")
                        st.warning("Prices and seats can change. Confirm the final fare, baggage, taxes, and booking terms with your supplier before quoting or buying.")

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
        st.info("This portal compares search prices only. It does not reserve seats or issue tickets; book through your authorized supplier.")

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

        **SerpApi setup:** In Streamlit, open **Manage app → Settings → Secrets** and add `SERPAPI_API_KEY = "your_key_here"`. Keep the key private: do not put it in GitHub or send it in chat.

        SerpApi supplies Google Flights search results for fare comparison. It does not issue tickets or provide negotiated wholesale fares. Confirm each fare and availability with the supplier before quoting or buying.
        """
    )
    st.warning("Search results are indicative and may change before booking. This portal is not connected to an airline ticketing or wholesaler booking system.")

st.divider()
st.caption("Emaan Travel Agency · Umer Farooq · Search and quotes only until an approved supplier is connected.")

