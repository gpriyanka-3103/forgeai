from tools import calculator, current_date, csv_lookup, open_meteo

REGISTRY = {
    "csv_lookup": {
        "description": "Search rows of a CSV table (catalogue, price list) by keywords.",
        "args": '{"query": "keywords to find in the table rows"}',
        "needs_csv": True, "triggers": [], "run": csv_lookup.run},
    "calculator": {
        "description": "Do arithmetic: totals, percentages, discounts, conversions.",
        "args": '{"expression": "12*3.5"}',
        "needs_csv": False,
        "triggers": ["calculat", "total", "discount", "percent", "budget",
                     "convert", "compute", "sum of"],
        "run": calculator.run},
    "current_date": {
        "description": "Get today's date, for deadlines and 'days until' questions.",
        "args": "{}",
        "needs_csv": False,
        "triggers": ["today", "current date", "deadline", "days until", "days left"],
        "run": current_date.run},
    "open_meteo_weather": {
        "description": "Get the current weather for a named place (live public API).",
        "args": '{"place": "Rotterdam"}',
        "needs_csv": False,
        "triggers": ["weather", "forecast", "temperature", "rain"],
        "run": open_meteo.run},
}