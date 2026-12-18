"""임시 시험: 깃허브 서버에서 구글 항공권 조회가 되는지, 가격이 총액인지 확인."""
from fast_flights import FlightQuery, Passengers, create_query, get_flights


def run(adults, children, to="FUK"):
    q = create_query(
        flights=[FlightQuery(date="2027-01-07", from_airport="ICN", to_airport=to),
                 FlightQuery(date="2027-01-10", from_airport=to, to_airport="ICN")],
        trip="round-trip", passengers=Passengers(adults=adults, children=children),
        language="ko", currency="KRW")
    res = get_flights(q)
    print(f"--- {to} adults={adults} children={children}: {len(res)} results")
    print("url:", q.url())
    for f in sorted(res, key=lambda f: f.price)[:5]:
        print(f.price, f.airlines, len(f.flights) - 1, "stops",
              [(s.from_airport.code, s.to_airport.code, s.departure.time) for s in f.flights])


for a, c, to in [(1, 0, "FUK"), (2, 2, "FUK"), (2, 2, "TYO"), (2, 2, "NRT")]:
    try:
        run(a, c, to)
    except Exception as e:
        print(f"--- {to} {a}/{c} ERROR {type(e).__name__}: {e}")
