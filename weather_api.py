import requests
from config import API_KEY
from datetime import datetime, timezone, timedelta

def get_weather(city_name):
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city_name}&appid={API_KEY}&units=metric"
        response = requests.get(url, timeout=5)

        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code}, {response.text}")

        d = response.json()
        main = d.get("main", {})
        wind = d.get("wind", {})
        sys  = d.get("sys", {})
        weather_list = d.get("weather", [{}])

        # Convert sunrise/sunset UTC epoch → IST (UTC+5:30)
        ist = timezone(timedelta(hours=5, minutes=30))
        def fmt_time(epoch):
            return datetime.fromtimestamp(epoch, tz=ist).strftime("%I:%M %p") if epoch else "N/A"

        return {
            "city":        city_name,
            "temperature": main.get("temp", 0),
            "feels_like":  main.get("feels_like", 0),
            "humidity":    main.get("humidity", 0),
            "pressure":    main.get("pressure", 0),
            "wind_speed":  round(wind.get("speed", 0) * 3.6, 1),   # m/s → km/h
            "wind_deg":    wind.get("deg", 0),
            "description": weather_list[0].get("description", "N/A").title(),
            "weather_main": weather_list[0].get("main", "Clear"),
            "sunrise":     fmt_time(sys.get("sunrise")),
            "sunset":      fmt_time(sys.get("sunset")),
            "visibility":  round(d.get("visibility", 0) / 1000, 1),  # m → km
            "clouds":      d.get("clouds", {}).get("all", 0),
            "country":     sys.get("country", "IN"),
        }

    except Exception as e:
        print(f"Error fetching weather for {city_name}:", e)
        return {
            "city": city_name, "temperature": 0, "feels_like": 0,
            "humidity": 0, "pressure": 0, "wind_speed": 0, "wind_deg": 0,
            "description": "Unavailable", "weather_main": "Clear",
            "sunrise": "N/A", "sunset": "N/A", "visibility": 0,
            "clouds": 0, "country": "IN",
        }