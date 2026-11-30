<p align="center"><img src="./assets/readme-banner.svg" alt="CropMate: crop recommendation, comparison, profitability and a seasonal calendar" width="100%"></p>

CropMate is a Flask web app that recommends a crop from soil and climate readings, then adds tools for comparing crops, estimating profitability and browsing a seasonal calendar.

> **Status:** personal project, run with Flask's development server. Market, price and community content is sample data (see [Data notes](#data-notes)). Every page tries to detect the visitor's location automatically, in the browser and on the server (see [Privacy and external services](#privacy-and-external-services)).

[Problem](#problem) · [Features](#features) · [Architecture](#architecture) · [Tech stack](#tech-stack) · [Demo](#demo) · [Getting started](#getting-started) · [Testing](#testing) · [Known limitations](#known-limitations) · [Security](#security) · [Contributing](#contributing) · [License](#license) · [Acknowledgments](#acknowledgments)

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
| `POST /predict` | Runs the model on its own, but the response does not show the prediction (see [Known limitations](#known-limitations)). |

## Architecture

```mermaid
flowchart TD
    Browser["Browser pages<br/>Jinja templates + static/location-detector.js"] --> App["Flask app.py routes"]
    Browser --> BrowserExt["Browser-side external services<br/>ipapi.co, ipinfo.io, geoplugin.net, BigDataCloud"]
    App --> Model["ML model<br/>model.pkl + 2 scalers"]
    App --> Data["data_loader.py crop DB<br/>hard-coded market and community data"]
    App --> LocSvc["location_service.py<br/>imported by /api/location/* routes"]
    App --> ServerExt["Server-side external services<br/>app.py: ip-api.com, ipapi.co, api.ipify.org, Nominatim, Open-Meteo<br/>location_service.py: ipapi.co, ipinfo.io, geoplugin.net, BigDataCloud, OpenCage"]
    LocSvc --> ServerExt
```

- **Pages:** `templates/` (Jinja) extend `templates/base.html`, which loads `static/location-detector.js` on every page.
- **Routes:** all 43 routes live in `app.py`. It loads `model.pkl`, `standscaler.pkl` and `minmaxscaler.pkl` at startup and imports the crop database and scoring helpers from `data_loader.py`.
- **Sample data:** `MARKET_DATA`, `SEASONAL_DATA` and `COMMUNITY_DATA` are dictionaries in `app.py`.
- **Server-side lookups:** `get_user_location_from_ip`, the `reverse_geocode` helper for Nominatim and the Open-Meteo weather calls (`WEATHER_BASE_URL`), all in `app.py`.
- **`/api/location/*`:** `/api/location/detect`, `/api/location/reverse-geocode` and `/api/location/current` import `location_service.py`, which calls its own set of providers.

### Machine learning

- Model: scikit-learn `RandomForestClassifier` (100 trees, 22 classes), saved as `model.pkl`.
- Preprocessing: `minmaxscaler.pkl` followed by `standscaler.pkl`, applied in that order.
- Training data: `Crop_recommendation.csv`, 2,200 rows, 7 features, 22 crop labels. Training is in `Crop Recommendation Using Machine Learning.ipynb`.
- `utils.py` defines input ranges: N 0-140, P 0-145, K 0-205, temperature 8-44 C, humidity 14-100 %, pH 3.5-10, rainfall 20-300 mm. Only `POST /predict` checks them. `/api/smart-recommend`, which the `/recommend` form uses, does not.
- The `/recommend` form sets its own HTML limits: N 0-140, P 0-140, K 0-200, temperature 0-50 C, humidity 0-100 %, pH 3-10, rainfall 0-4000 mm. That is wider than `utils.py` for temperature, humidity, pH and rainfall, the same for N, and narrower for P (140 vs 145) and K (200 vs 205).
- The three pickles record scikit-learn 1.3.2, and `requirements.txt` pins `scikit-learn==1.3.2` to match. Loading them with a different scikit-learn version raises `InconsistentVersionWarning` and is not guaranteed to work.

### Data notes

- Market data comes from the hard-coded `MARKET_DATA` dictionary in `app.py`, adjusted by fixed per-city multipliers (`get_market_trends`, `apply_location_adjustments`). It is not live market data.
- `get_real_market_prices` in `app.py` adds random variation to those prices on each call, despite its name. A comment in the code says the location-based pricing is simulated.
- Forum posts, success stories and expert advice are static sample content (`COMMUNITY_DATA` in `app.py`).
- Crop profiles (`data_loader.py`) and seasonal calendar entries (`SEASONAL_DATA` in `app.py`) are curated by hand.

### Project structure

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

The eight `test_*.py` files in the repository root are smoke scripts. Six of them call a running server on port 5000. `test_calendar.py` and `test_suitability.py` instead import `app` and use Flask's `app.test_client()` in-process, so they need no running server. Most scripts print results and exit 0 even when checks fail, so read their output; `test_location_detection.py` exits 1 on failure. No script exercises `/api/smart-recommend`, which is what the `/recommend` form uses.

`test_location_detection.py` imports `location_service.py` and sends this machine's public IP address to external geolocation services, and it also calls the `/api/location/*` endpoints, so run it only if you accept that.

On Windows, set `PYTHONUTF8=1` first (`set PYTHONUTF8=1` in cmd, `$env:PYTHONUTF8=1` in PowerShell). The scripts print emoji, which the default console encoding cannot encode.

<details>
<summary>Smoke script commands</summary>

```bash
python app.py                    # terminal 1
python test_app.py               # terminal 2 (needs the server)
python test_api.py               # needs the server
python test_compare.py           # needs the server
python test_compare_api.py       # needs the server
python test_market_trends.py     # needs the server
python test_location_detection.py   # needs the server; also calls third-party IP and geocoding services
python test_calendar.py          # in-process test client, no server needed
python test_suitability.py       # in-process test client, no server needed
```

</details>

## Known limitations

- Development server only. There are no user accounts and no database; data lives in code, pickles and a CSV.
- Reference and market data are illustrative. Do not use the profitability or market output for real decisions.
- `POST /predict` (form fields `Nitrogen`, `Phosporus`, `Potassium`, `Temperature`, `Humidity`, `pH`, `Rainfall`) re-renders `recommend.html`, which does not display the `result` value it is given, so the prediction is not visible in the response.
- Only `POST /predict` enforces the `utils.py` input ranges.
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

- `/api/auto-detect` is called by the home page on load (`templates/index.html`), by `/market` on load, and by `/recommend` when its Auto-Detect button is clicked. It queries `ip-api.com` (over plain HTTP), `ipapi.co` and `api.ipify.org` (`get_user_location_from_ip`). These requests do not include the visitor's IP, so they locate the machine running the app. It then sends the detected coordinates to Nominatim (`nominatim.openstreetmap.org`, OpenStreetMap) for reverse geocoding (helper `reverse_geocode`) and to Open-Meteo (`api.open-meteo.com`) for current weather.
- `/api/suitability/from-coords` receives the browser's coordinates (from `templates/suitability.html`) and sends them to Nominatim for reverse geocoding.
- `/api/location/detect`, `/api/location/reverse-geocode` and `/api/location/current` import `location_service.py`. It calls ipapi.co, ipinfo.io and geoplugin.net from the server, and BigDataCloud and OpenCage for reverse geocoding. The OpenCage request uses a placeholder API key, so it cannot succeed.

**Fixed: `reverse_geocode` name clash.** A route function named `reverse_geocode` used to replace the Nominatim helper of the same name, so `/api/auto-detect` always returned the New Delhi fallback and `/api/suitability/from-coords` returned HTTP 500. Now that the route function is `api_location_reverse_geocode`, the server really does send coordinates to Nominatim and Open-Meteo after the IP lookup, as described above.

## Contributing

This is a personal project. Issues and pull requests are welcome. Please run the unit tests (`python -m unittest discover -s tests -v`) before opening a pull request, and do not add tests that make real network requests.

## License

No license has been chosen yet, so default copyright applies. There is no license file in the repository.

## Acknowledgments

- The original model, training notebook, dataset file and first Flask app were committed by Mishu Dhar Chando ([@Chando0185](https://github.com/Chando0185)) in April 2024. Later features are by Onkar Damale.
- The training data is the Crop Recommendation dataset, credited to Kaggle in earlier versions of this README (the exact source has not been re-verified).
- Leaflet.js, Bootstrap 5 and Bootstrap Icons.
- Seasonal data follows common Indian agricultural calendars.
