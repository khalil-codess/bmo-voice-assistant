import re
from typing import Optional

import httpx

from core.config import settings
from core.errors import safe_message


def parse_city(message: str) -> str:
    french_match = re.search(r"\b(?:météo|meteo|temps)\s+(?:à|a|de|pour)\s+([A-Za-zÀ-ÿ .'-]+)$", message, re.IGNORECASE)
    if french_match:
        city = _clean_city(french_match.group(1))
        if city:
            return city

    match = re.search(r"\b(?:in|at|for|à|a)\s+([A-Za-zÀ-ÿ .'-]+)$", message, re.IGNORECASE)
    if match:
        city = _clean_city(match.group(1))
        if city:
            return city
    return settings.DEFAULT_WEATHER_CITY


async def weather_summary(message: str = "") -> str:
    city = parse_city(message)
    if not settings.OPENWEATHER_API_KEY:
        return "Weather is not configured yet. Set OPENWEATHER_API_KEY in .env."

    try:
        current = await _fetch_weather(city)
    except Exception as exc:
        # Not str(exc): the request URL carries ?appid=<key>, and httpx puts
        # the whole URL in the exception text.
        return safe_message("I could not read the weather", exc)

    current_weather = current["weather"][0]
    temp = round(current["main"]["temp"])
    feels_like = round(current["main"]["feels_like"])
    description = current_weather["description"]
    wind_speed = current.get("wind", {}).get("speed", 0)
    return (
        f"Weather in {current.get('name', city)}: {temp}°C, feels like {feels_like}°C, "
        f"{description}, wind {wind_speed} m/s."
    )


async def _fetch_weather(city: str) -> dict:
    params = {
        "q": city,
        "appid": settings.OPENWEATHER_API_KEY,
        "units": settings.WEATHER_UNITS,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        current_response = await client.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params=params,
        )
        current_response.raise_for_status()

    return current_response.json()


def _clean_city(value: str) -> Optional[str]:
    value = re.sub(r"\b(météo|temps|aujourd'hui|aujourd|hui|demain|pluie|parapluie)\b", "", value, flags=re.IGNORECASE)
    city = re.sub(r"\b(today|tomorrow|weather|umbrella|meteo|météo)\b", "", value, flags=re.IGNORECASE)
    city = " ".join(city.strip(" ?.!,").split())
    return city or None
