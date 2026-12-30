import datetime as dt
import unittest

from flightdeals import goals, rules

GOAL = {
    "id": "g", "title": "Teszt", "depart_from": "2027-08-25", "depart_to": "2027-09-07",
    "nights_min": 3, "nights_max": 4, "adults": 2, "max_price": None,
    "destinations": [{"code": "CFU", "name": "Korfu", "km": 872}, {"code": "RHO", "name": "Rodosz", "km": 1426}],
}
TODAY = dt.date(2027, 1, 1)


def ticket(dest, dep, ret, price):
    return {"destination": dest, "departure_at": f"{dep}T06:00:00+02:00", "return_at": f"{ret}T20:00:00+03:00",
            "price": price, "transfers": 0, "return_transfers": 0,
            "link": "/search/BUD0109CFU05091?search_date=31122026"}


def find(*tickets):
    return goals.find_trips(list(tickets), GOAL, TODAY)


class GoalTests(unittest.TestCase):
    def test_match_near_and_dropped(self):
        trips = find(
            ticket("CFU", "2027-08-25", "2027-08-28", 50000),  # first day, 3 nights
            ticket("CFU", "2027-09-07", "2027-09-11", 50000),  # last day, 4 nights
            ticket("CFU", "2027-09-08", "2027-09-11", 50000),  # one day late
            ticket("CFU", "2027-09-01", "2027-09-06", 50000),  # 5 nights
            ticket("CFU", "2027-09-01", "2027-09-10", 50000),  # 9 nights: dropped
            ticket("CFU", "2027-09-20", "2027-09-23", 50000),  # too late: dropped
            ticket("MIL", "2027-09-01", "2027-09-04", 10000),  # other destination: dropped
        )
        self.assertEqual([t["match"] for t in trips], [True, True, False, False])

    def test_price_first_then_distance(self):
        order = lambda cfu, rho: [t["dest"] for t in find(
            ticket("CFU", "2027-09-01", "2027-09-04", cfu), ticket("RHO", "2027-09-01", "2027-09-04", rho))]
        self.assertEqual(order(54000, 51000), ["CFU", "RHO"])  # same 5 000 Ft step: closer wins
        self.assertEqual(order(60000, 51000), ["RHO", "CFU"])

    def test_news_reasons(self):
        def reason(price, announced):
            return [t["reason"] for t in goals.select_news(find(ticket("CFU", "2027-09-01", "2027-09-04", price)), announced)]
        self.assertEqual(reason(50000, {}), ["első ár"])
        self.assertEqual(reason(50000, {"RHO": 40000}), ["első ár"])
        self.assertEqual(reason(50000, {"CFU": 50000}), [])
        self.assertEqual(reason(49500, {"CFU": 50000}), [])  # 1% is noise
        self.assertEqual(reason(48000, {"CFU": 50000}), ["új legjobb ár"])
        self.assertEqual(reason(48000, {"CFU": 50000, "RHO": 40000}), [])
        self.assertEqual(reason(45000, {"CFU": 50000, "RHO": 40000}), ["olcsóbb lett"])

    def test_links(self):
        trip = find(ticket("CFU", "2027-09-01", "2027-09-04", 50000))[0]
        self.assertEqual(trip["link"], rules.live_price_link("BUD", "CFU", "2027-09-01", "2027-09-04"))
        # Opened by hand: Budapest - Rhodes, 1 adult, Sept 4-9, prices in HUF
        self.assertEqual(
            rules.live_price_link("BUD", "RHO", "2027-09-04", "2027-09-09"),
            "https://www.google.com/travel/flights/search?tfs=GhoSCjIwMjctMDktMDRqBRIDQlVEcgUSA1JITxoaEgoyMDI3LTA5"
            "LTA5agUSA1JIT3IFEgNCVURAAUgBmAEB&curr=HUF&hl=hu")
        self.assertEqual(trip["source_link"], "https://www.aviasales.com/search/BUD0109CFU05091")

    def test_near_miss_is_not_news(self):
        self.assertEqual(goals.select_news(find(ticket("CFU", "2027-09-01", "2027-09-06", 9000)), {}), [])

    def test_state_keeps_lowest_announced_and_issue_builds(self):
        state = {}
        trips = find(ticket("CFU", "2027-09-01", "2027-09-04", 50000))
        news = goals.select_news(trips, {})
        goals.update_state(state, trips, news, TODAY)
        self.assertEqual(state, {"announced": {"CFU": 50000}, "history": {"CFU": {"2027-01-01": 50000}}})
        self.assertEqual(goals.select_news(trips, state["announced"]), [])
        title, body = goals.build_issue([(GOAL, news)], "https://example.test/")
        self.assertEqual(title, "🎯 Korfu 50 000 Ft/fő – Teszt")
        self.assertIn("2\u00a0főre\u00a0100\u00a0000\u00a0Ft", body)
        self.assertIn("https://example.test/celok/", body)


if __name__ == "__main__":
    unittest.main()
