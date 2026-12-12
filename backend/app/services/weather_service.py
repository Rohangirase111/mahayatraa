"""Live weather service powered by Open-Meteo."""

import httpx


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Heavy drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    80: "Light rain showers",
    81: "Moderate rain showers",
    82: "Heavy rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm with hail",
}


# 1. Find location coordinates

def get_location(city: str) -> dict | None:

    response = httpx.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 10,
            "language": "en",
            "format": "json",
            "countryCode": "IN",
        },
        timeout=10.0,
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    # Prioritize Maharashtra locations

    for location in results:
        if location.get("admin1") == "Maharashtra":
            return location

    return results[0]


# 2. Fetch current weather and forecast

def get_weather(city: str) -> dict:

    try:
        location = get_location(city)

        if not location:
            return {
                "ok": False,
                "error": f"Location '{city}' could not be found.",
            }

        response = httpx.get(
            WEATHER_URL,
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "precipitation,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "daily": (
                    "weather_code,"
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "timezone": "Asia/Kolkata",
                "forecast_days": 3,
            },
            timeout=10.0,
        )

        response.raise_for_status()

        data = response.json()

        return {
            "ok": True,
            "location": location["name"],
            "state": location.get("admin1", ""),
            "country": location.get("country", ""),
            "current": data.get("current", {}),
            "daily": data.get("daily", {}),
            "source": "Open-Meteo",
        }

    except (httpx.HTTPError, ValueError, KeyError) as exc:

        return {
            "ok": False,
            "error": "Live weather information is currently unavailable.",
        }


# 3. Convert weather data into formatted response

def format_weather_response(weather: dict) -> str:

    if not weather.get("ok"):
        return weather.get(
            "error",
            "Weather information is unavailable."
        )

    current = weather["current"]
    daily = weather["daily"]

    condition = WEATHER_CODES.get(
        current.get("weather_code"),
        "Unknown conditions",
    )

    lines = [
        f"## Weather in {weather['location']}, {weather['state']}",
        "",
        "### Current Weather",
        "",
        f"- **Temperature:** {current.get('temperature_2m', 'N/A')} °C",
        f"- **Feels like:** {current.get('apparent_temperature', 'N/A')} °C",
        f"- **Condition:** {condition}",
        f"- **Humidity:** {current.get('relative_humidity_2m', 'N/A')}%",
        f"- **Wind speed:** {current.get('wind_speed_10m', 'N/A')} km/h",
        f"- **Precipitation:** {current.get('precipitation', 'N/A')} mm",
        f"- **Data time (IST):** {current.get('time', 'N/A')}",
        "",
        "### 3-Day Weather Forecast",
        "",
        "| Date | Min Temp | Max Temp | Rain Probability |",
        "|---|---:|---:|---:|",
    ]

    dates = daily.get("time", [])

    for i, date in enumerate(dates):

        minimum = daily["temperature_2m_min"][i]
        maximum = daily["temperature_2m_max"][i]
        rain = daily["precipitation_probability_max"][i]

        lines.append(
            f"| {date} | {minimum} °C | "
            f"{maximum} °C | {rain}% |"
        )

    lines.extend([
        "",
        "**Source:** [Open-Meteo](https://open-meteo.com/)",
        "",
        "*Weather forecasts may change. Check local "
        "weather warnings before travelling.*",
    ])

    return "\n".join(lines)