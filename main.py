import os
import json
import httpx
import redis
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()

api_key = os.getenv("WEATHER_API_KEY") 
locations = [ "Moscow", "Tokyo", "Kyoto", "London", "New York", "Dubai"] 
base_url = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/" 

cache = redis.Redis(host = "localhost", port = 6379, db = 0, decode_responses = True)

@app.get("/weather/{city}")
async def get_weather(city: str):
    city_name = city.strip().lower()

    cached_data = cache.get(city_name)

    if cached_data:
        print(f"--- Данные для {city_name} взяты из Redis ---")
        return json.loads(cached_data)
    
    print(f"--- Выполняем запрос к Visual Crossing API для {city_name}")

    url = f"{base_url}{city_name}?unitGroup=metric&key={api_key}&contentType=json"

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
        
            if response.status_code == 400: 
                raise HTTPException(
                    status_code=400,
                    detail=f"--- Город {city_name} не найден ---"
                )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code = response.status_code,
                    detail = f"--- Ошибка внешнего сервиса ---"
                )
            
            weather_data = response.json()
            cache.setex(city_name, 43200, json.dumps(weather_data))

            return weather_data
        
        except httpx.RequestError as e:
            raise HTTPException(
                status_code = 503,
                detail = f"--- Не удалось связаться с сервером ---"
            )
        
@app.get("/locations")
async def get_supported_locations():
    return {"Поддерживаемые города": locations}