"""Search rules (see CLAUDE.md). Prices are per person, round trip, in HUF."""

ORIGIN = "BUD"
CURRENCY = "huf"
WINDOW_DAYS = 120

# Tier 1: long weekend (Thu/Fri -> Sun)
WEEKEND_MAX_PRICE = 40_000
WEEKEND_DEPARTURE_WEEKDAYS = (3, 4)  # Thursday, Friday (Monday = 0)
WEEKEND_RETURN_WEEKDAY = 6  # Sunday

# Tier 2: super deal on any days
SUPER_MAX_PRICE = 20_000
SUPER_MAX_WORKDAYS = 2

# Re-announce an already announced trip only if its price fell to <= 90% of the announced one
NOTIFY_DROP_RATIO = 0.9

AVIASALES_BASE = "https://www.aviasales.com"
