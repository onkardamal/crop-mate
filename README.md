<p align="center"><img src="./assets/readme-banner.svg" alt="CropMate: a Flask web app that recommends crops from soil and climate readings" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white" alt="Python 3.10">
  <img src="https://img.shields.io/badge/Flask-2.3.3-000000?logo=flask&logoColor=white" alt="Flask 2.3.3">
  <img src="https://img.shields.io/badge/scikit--learn-1.3.2-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn 1.3.2">
</p>

CropMate is a Flask web app that recommends a crop from soil and climate readings, then adds tools for comparing crops, estimating profitability and browsing a seasonal calendar.

> **Status:** personal project, run with Flask's development server. Market, price and community content is sample data (see [Data notes](#data-notes)). Every page tries to detect the visitor's location automatically, in the browser and on the server (see [Privacy and external services](#privacy-and-external-services)).

## Contents

- [Problem](#problem)
- [Features](#features)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Demo](#demo)
- [Getting started](#getting-started)
- [Testing](#testing)
- [Known limitations](#known-limitations)
- [Security](#security)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgments](#acknowledgments)

## Problem

Choosing a crop depends on soil nutrients (N, P, K), pH, temperature, humidity and rainfall. CropMate trains a classifier on a labelled dataset of those readings and wraps it in a web app, alongside reference tools for comparing crops, estimating profit and checking sowing seasons for Indian conditions.

## Features

| Page | What you get |
| --- | --- |
| `/recommend` | Enter N, P, K, temperature, humidity, pH and rainfall. The form calls `POST /api/smart-recommend`, which combines the Random Forest prediction with location, weather and profitability signals. |
| `/compare` | Side-by-side comparison of two crops, with a map of suitable regions. |
| `/profitability` | Revenue, net profit and margin from a crop, area (hectares) and total cost. |
| `/calendar` | Sowing, growing and harvest periods for the 22 crops, filterable by Kharif, Rabi, Zaid or month. |
| `/suitability` | Crop suitability by Indian state. |
| `/market`, `/schemes`, `/community`, `/practices` | Reference pages. Their content is hard-coded in the Python source or templates, not fetched from live sources. |

`POST /predict` runs the model on its own (form fields `Nitrogen`, `Phosporus`, `Potassium`, `Temperature`, `Humidity`, `pH`, `Rainfall`). It responds by re-rendering `recommend.html`, which does not display the `result` value it is given, so the prediction is not visible in the response (`app.py` lines 693-734). The app defines 43 routes in `app.py`.

## Architecture

```mermaid
flowchart LR
    Browser["Browser pages<br/>Jinja templates + static/location-detector.js"] --> App["Flask app.py routes"]
    App --> Model["ML model<br/>model.pkl + 2 scalers"]
    App --> Data["data_loader.py crop DB<br/>hard-coded market and community data"]
    App --> Ext["External services<br/>IP lookup, Nominatim, Open-Meteo"]
    App --> LocRoutes["/api/location/* routes"]
    LocRoutes --> LocSvc["location_service.py"]
    LocSvc --> Providers["External providers<br/>ipapi.co, ipinfo.io, geoplugin.net,<br/>BigDataCloud, OpenCage"]
```

- **Pages:** `templates/` (Jinja) extend `templates/base.html`, which loads `static/location-detector.js` on every page (line 194).
- **Routes:** all 43 routes live in `app.py`. It loads `model.pkl`, `standscaler.pkl` and `minmaxscaler.pkl` at startup (lines 22-24) and imports the crop database and scoring helpers from `data_loader.py` (line 13).
- **Sample data:** `MARKET_DATA` (line 217), `SEASONAL_DATA` (line 30) and `COMMUNITY_DATA` (line 2170) are dictionaries in `app.py`.
- **Server-side lookups:** `get_user_location_from_ip` (line 1226), the `reverse_geocode` helper for Nominatim (line 1489) and the Open-Meteo weather calls (`WEATHER_BASE_URL`, line 208).
- **`/api/location/*`:** `/api/location/detect`, `/api/location/current` and `/api/location/reverse-geocode` import `location_service.py`, which calls its own set of providers.

### Machine learning

- Model: scikit-learn `RandomForestClassifier` (100 trees, 22 classes), saved as `model.pkl`.
- Preprocessing: `minmaxscaler.pkl` followed by `standscaler.pkl`, applied in that order (`app.py` lines 710-712).
- Training data: `Crop_recommendation.csv`, 2,200 rows, 7 features, 22 crop labels. Training is in `Crop Recommendation Using Machine Learning.ipynb`.
- `utils.py` defines input ranges: N 0-140, P 0-145, K 0-205, temperature 8-44 C, humidity 14-100 %, pH 3.5-10, rainfall 20-300 mm. Only `POST /predict` checks them (`app.py` line 704). `/api/smart-recommend`, which the `/recommend` form uses, does not, and the form's own limits are wider (for example rainfall up to 4000 mm and temperature up to 50 C).
- The three pickles record scikit-learn 1.3.2, and `requirements.txt` pins `scikit-learn==1.3.2` to match. Loading them with a different scikit-learn version raises `InconsistentVersionWarning` and is not guaranteed to work.

### Data notes

- Market data comes from the hard-coded `MARKET_DATA` dictionary in `app.py`, adjusted by fixed per-city multipliers (`get_market_trends`, `apply_location_adjustments`, from line 410). It is not live market data.
- `get_real_market_prices` (`app.py` lines 1951-2001) adds random variation to those prices on each call, despite its name. A comment in the code says the location-based pricing is simulated.
- Forum posts, success stories and expert advice are static sample content (`COMMUNITY_DATA`, `app.py` line 2170).
- Crop profiles (`data_loader.py`) and seasonal calendar entries (`app.py` line 29 onward) are curated by hand.

### Project layout

```
app.py                  Flask app: routes, ML inference, calculators, sample data
data_loader.py          Crop database (22 crops) and scoring helpers
utils.py                Input validation and range parsing
location_service.py     Location helpers used by the /api/location/* routes
start.py                Optional launcher with dependency checks
model.pkl, *.pkl        Random Forest model and the two scalers
Crop_recommendation.csv Training data
templates/, static/     Jinja templates, CSS, JS, crop images
test_*.py               Smoke scripts
tests/                  Unit tests (unittest, network mocked)
assets/                 README banner
```

Some templates (`*_old.html`, `schemes_new.html`) are earlier versions kept in the repository.

## Tech stack

| Layer | Technology |
| --- | --- |
| Web framework | Flask 2.3.3, Werkzeug 2.3.7 |
| Machine learning | scikit-learn 1.3.2, numpy 1.24.3, pandas 2.0.3 |
| HTTP client | requests 2.31.0 |
| Frontend | Jinja templates, Bootstrap 5, Bootstrap Icons, Leaflet.js (compare page) |
| Runtime | Python, tested on 3.10 |

Versions come from `requirements.txt`.

## Demo

There is no hosted demo, and no screenshots are included yet.

## Getting started

Tested on Python 3.10 (Windows). The pinned numpy and pandas versions support Python 3.8 to 3.11.

```bash
git clone https://github.com/onkardamal/crop-mate.git
cd crop-mate
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. `python app.py` starts Flask in debug mode, which is for local use only. Do not expose it to a network or deploy it as is.

`start.py` is an alternative launcher that checks dependencies and model files first. It binds to `0.0.0.0` with debug on, so use it only on a trusted network.

No configuration or environment variables are needed.

## Testing

### Unit tests

`tests/` holds unit tests for the location routes. They use only the standard library (`unittest`, `unittest.mock`), mock all outbound HTTP and fail if any real request is attempted. Run them from the repository root:

```bash
python -m unittest discover -s tests -v
```

They cover the `reverse_geocode` helper, `/api/auto-detect`, `/api/suitability/from-coords` and `POST /api/location/reverse-geocode`. They do not cover the model, the calculators or the other pages.

### Smoke scripts

The `test_*.py` files are smoke scripts. Most call a running server on port 5000 and print results. They do not fail on errors (they exit 0), so read their output.

```bash
python app.py                    # terminal 1
python test_app.py               # terminal 2
python test_calendar.py
python test_api.py
python test_compare.py
python test_compare_api.py
python test_suitability.py
python test_market_trends.py
python test_location_detection.py   # calls third-party IP and geocoding services directly
```

There are eight scripts. `test_location_detection.py` imports `location_service.py` and sends this machine's public IP address to external geolocation services, and it also calls the `/api/location/*` endpoints, so run it only if you accept that. The other seven only talk to the local server. No script exercises `/api/smart-recommend`, which is what the `/recommend` form uses.

On Windows, set `PYTHONUTF8=1` first (`set PYTHONUTF8=1` in cmd, `$env:PYTHONUTF8=1` in PowerShell). The scripts print emoji, which the default console encoding cannot encode.

## Known limitations

- Development server only. There are no user accounts and no database; data lives in code, pickles and a CSV.
- Reference and market data are illustrative. Do not use the profitability or market output for real decisions.
- `POST /predict` does not show its prediction (see [Features](#features)), and only that route enforces the `utils.py` input ranges.
- Three image files are placeholders: `static/images/crop.png` (empty), `static/images/wheat.png` and `static/images/sugarcane.png`.
- Some templates (`*_old.html`, `schemes_new.html`) are earlier versions kept in the repository.

## Security

- `python app.py` and `start.py` run Flask with debug mode on. `start.py` also binds to `0.0.0.0`. Neither is safe to expose to an untrusted network.
- There is no authentication; every route is public to whoever can reach the server.
- No secrets are needed. The OpenCage request in `location_service.py` uses a placeholder API key (`YOUR_API_KEY`), so it cannot succeed; do not commit a real key there.

### Privacy and external services

CropMate contacts third-party services from both the visitor's browser and the server.

**In the browser.** `static/location-detector.js` is loaded on every page (`templates/base.html`) and runs when the page loads, unless a location is already saved. It:

1. asks for the browser's location (the browser shows a permission prompt) and sends the coordinates to `/api/location/reverse-geocode`, falling back to `api.bigdatacloud.net` directly;
2. if that is refused or fails, calls `ipapi.co`, `ipinfo.io` and `www.geoplugin.net` directly from the browser, which sends the visitor's IP address to those services.

The detected location is stored in `localStorage` (`cropmate_location`).

**On the server** (`app.py`):

- `/api/auto-detect` is called by the home page on load (`templates/index.html` lines 321-336), by `/market` on load, and by `/recommend` when its Auto-Detect button is clicked. It queries `ip-api.com` (over plain HTTP), `ipapi.co` and `api.ipify.org` (lines 1226-1260). These requests do not include the visitor's IP, so they locate the machine running the app. It then sends the detected coordinates to Nominatim (`nominatim.openstreetmap.org`, OpenStreetMap) for reverse geocoding (helper `reverse_geocode`, line 1489) and to Open-Meteo (`api.open-meteo.com`) for current weather (lines 206-208, 1533).
- `/api/suitability/from-coords` receives the browser's coordinates (from `templates/suitability.html`) and sends them to Nominatim for reverse geocoding (line 921).
- `/api/location/detect`, `/api/location/current` and `/api/location/reverse-geocode` use `location_service.py` (lines 2626, 2648, 2708). It calls ipapi.co, ipinfo.io and geoplugin.net from the server, and BigDataCloud and OpenCage for reverse geocoding. The OpenCage request uses a placeholder API key, so it cannot succeed.

**Fixed: `reverse_geocode` name clash.** The route function for `/api/location/reverse-geocode` used to be named `reverse_geocode`, which replaced the `reverse_geocode(lat, lon)` helper, so `/api/auto-detect` always returned the New Delhi fallback and `/api/suitability/from-coords` returned HTTP 500. The route function is now `api_location_reverse_geocode` (line 2645); the URL and its behavior are unchanged. As a result, the Nominatim and Open-Meteo requests described above now actually happen.

## Contributing

This is a personal project. Issues and pull requests are welcome. Please run the unit tests (`python -m unittest discover -s tests -v`) before opening a pull request, and do not add tests that make real network requests.

## License

No license has been chosen yet, so default copyright applies. There is no license file in the repository.

## Acknowledgments

- The original model, training notebook, dataset file and first Flask app were committed by Mishu Dhar Chando ([@Chando0185](https://github.com/Chando0185)) in April 2024. Later features are by Onkar Damale.
- The training data is the Crop Recommendation dataset, credited to Kaggle in earlier versions of this README (the exact source has not been re-verified).
- Leaflet.js, Bootstrap 5 and Bootstrap Icons.
- Seasonal data follows common Indian agricultural calendars.
