from fastapi import APIRouter

from services import weather

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/today")
async def get_weather_today(city: str = ""):
    message = f"weather in {city}" if city else ""
    return {"response": await weather.weather_summary(message)}
