"""임시 시험: 구글이 무엇을 돌려주는지 확인."""
import re
from fast_flights import FlightQuery, Passengers, create_query, fetch_flights_html
from fast_flights.parser import parse

for lang, cur, pax in [("", "", (1, 0)), ("en-US", "USD", (1, 0)), ("ko", "KRW", (2, 2))]:
    q = create_query(
        flights=[FlightQuery(date="2027-01-07", from_airport="ICN", to_airport="FUK"),
                 FlightQuery(date="2027-01-10", from_airport="FUK", to_airport="ICN")],
        trip="round-trip", passengers=Passengers(adults=pax[0], children=pax[1]),
        language=lang, currency=cur)
    html = fetch_flights_html(q)
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    print(f"=== lang={lang!r} cur={cur!r} pax={pax} len={len(html)} title={title.group(1)[:80] if title else None}")
    print("has ds:1:", "ds:1" in html, "| consent:", "consent" in html.lower(), "| captcha:", "captcha" in html.lower())
    try:
        res = parse(html)
        print("parsed", len(res), [(f.price, f.airlines, len(f.flights) - 1) for f in sorted(res, key=lambda f: f.price)[:4]])
    except Exception as e:
        print("parse error", type(e).__name__, e)
        i = html.find("ds:1"); print("snippet:", html[i:i+300] if i >= 0 else html[:300])
