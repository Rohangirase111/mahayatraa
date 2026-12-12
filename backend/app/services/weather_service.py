"""Weather service powered by Open-Meteo."""
import logging
import time
import httpx

logger = logging.getLogger(__name__)
GEOCODING_URL = 'https://geocoding-api.open-meteo.com/v1/search'
WEATHER_URL = 'https://api.open-meteo.com/v1/forecast'
WEATHER_CODES = {0:'Clear sky',1:'Mainly clear',2:'Partly cloudy',3:'Overcast',45:'Fog',48:'Freezing fog',51:'Light drizzle',53:'Moderate drizzle',55:'Heavy drizzle',56:'Light freezing drizzle',57:'Heavy freezing drizzle',61:'Light rain',63:'Moderate rain',65:'Heavy rain',66:'Light freezing rain',67:'Heavy freezing rain',71:'Light snowfall',73:'Moderate snowfall',75:'Heavy snowfall',77:'Snow grains',80:'Light rain showers',81:'Moderate rain showers',82:'Heavy rain showers',85:'Light snow showers',86:'Heavy snow showers',95:'Thunderstorm',96:'Thunderstorm with hail',99:'Severe thunderstorm with hail'}


def _request_json(url, params, stage):
    for attempt in range(2):
        try:
            response = httpx.get(url, params=params, timeout=httpx.Timeout(20.0, connect=8.0))
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            logger.warning('Open-Meteo %s: HTTP %s (attempt %s)', stage, status, attempt + 1)
            if status not in {500, 502, 503, 504} or attempt == 1:
                raise
        except httpx.TransportError as exc:
            logger.warning('Open-Meteo %s: %s: %s (attempt %s)', stage, type(exc).__name__, str(exc), attempt + 1)
            if attempt == 1:
                raise
        except ValueError:
            logger.warning('Open-Meteo %s: invalid JSON', stage)
            raise
        time.sleep(1)


def get_location(city: str) -> dict | None:
    data = _request_json(GEOCODING_URL, {'name': city, 'count': 10, 'language': 'en', 'format': 'json', 'countryCode': 'IN'}, 'geocoding')
    results = data.get('results', [])
    if not results:
        return None
    return next((item for item in results if item.get('admin1') == 'Maharashtra'), results[0])


def get_weather(city: str) -> dict:
    stage = 'geocoding'
    try:
        location = get_location(city)
        if not location:
            return {'ok': False, 'error': f"Location '{city}' could not be found."}
        stage = 'forecast'
        data = _request_json(WEATHER_URL, {
            'latitude': location['latitude'], 'longitude': location['longitude'],
            'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m',
            'daily': 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max',
            'timezone': 'Asia/Kolkata', 'forecast_days': 3,
        }, stage)
        if not data.get('current') or not data.get('daily', {}).get('time'):
            raise ValueError('Missing weather data')
        return {'ok': True, 'location': location['name'], 'state': location.get('admin1', ''), 'country': location.get('country', ''), 'current': data['current'], 'daily': data['daily'], 'source': 'Open-Meteo'}
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
        logger.warning('Weather service failed at %s: %s', stage, type(exc).__name__)
        return {'ok': False, 'error': 'Live weather information is currently unavailable.'}


def _value(value, unit=''):
    return 'N/A' if value is None else f'{value}{unit}'


def format_weather_response(weather: dict) -> str:
    if not weather.get('ok'):
        return weather.get('error', 'Weather information is unavailable.')
    current = weather['current']
    daily = weather['daily']
    place = ', '.join(filter(None, [weather['location'], weather['state']]))
    lines = [f'## Weather in {place}', '', '### Current Weather', '',
        f"- **Temperature:** {_value(current.get('temperature_2m'), ' °C')}",
        f"- **Feels like:** {_value(current.get('apparent_temperature'), ' °C')}",
        f"- **Condition:** {WEATHER_CODES.get(current.get('weather_code'), 'Unknown conditions')}",
        f"- **Humidity:** {_value(current.get('relative_humidity_2m'), '%')}",
        f"- **Wind speed:** {_value(current.get('wind_speed_10m'), ' km/h')}",
        f"- **Precipitation:** {_value(current.get('precipitation'), ' mm')}",
        f"- **Data time (IST):** {current.get('time', 'N/A')}", '',
        '### 3-Day Weather Forecast', '', '| Date | Min Temp | Max Temp | Rain Probability |', '|---|---:|---:|---:|']
    def daily_value(key, index, unit):
        values = daily.get(key) or []
        return _value(values[index] if index < len(values) else None, unit)
    for i, date in enumerate(daily.get('time', [])):
        lines.append(f"| {date} | {daily_value('temperature_2m_min', i, ' °C')} | {daily_value('temperature_2m_max', i, ' °C')} | {daily_value('precipitation_probability_max', i, '%')} |")
    lines.extend(['', '**Source:** [Open-Meteo](https://open-meteo.com/)', '', '*Weather forecasts may change. Check local weather warnings before travelling.*'])
    return '\n'.join(lines)
