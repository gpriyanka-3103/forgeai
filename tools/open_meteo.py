import requests

def run(args, ctx):
    place = str(args.get("place", "")).strip()
    try:
        g = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                         params={"name": place, "count": 1}, timeout=15).json()
        if not g.get("results"):
            return f"Place not found: {place}"
        r = g["results"][0]
        w = requests.get("https://api.open-meteo.com/v1/forecast",
                         params={"latitude": r["latitude"], "longitude": r["longitude"],
                                 "current_weather": "true"}, timeout=15).json()["current_weather"]
        return (f"Weather in {r['name']}: {w['temperature']} C, "
                f"wind {w['windspeed']} km/h.")
    except Exception as e:
        return f"Weather lookup failed: {e}"