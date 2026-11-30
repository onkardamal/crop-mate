"""Regression tests for the location routes in app.py.

The route function for POST /api/location/reverse-geocode used to be named
`reverse_geocode`, which replaced the `reverse_geocode(lat, lon)` helper at module
level. These tests cover the helper and the routes that depend on it.

All outbound HTTP is mocked. `requests.get`, `requests.post` and `requests.Session.request`
are patched, and so is `socket.socket.connect`, so no test can reach a real service.
Run from the repository root: python -m unittest discover -s tests -v
"""
import os
import socket
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# app.py loads its model pickles with relative paths, so import it from the repo root.
_cwd = os.getcwd()
os.chdir(ROOT)
try:
    import app as cropmate  # noqa: E402
    import location_service  # noqa: E402
finally:
    os.chdir(_cwd)

PUNE_LAT, PUNE_LON = 18.5204, 73.8567


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


NOMINATIM_PAYLOAD = {
    "address": {
        "county": "Pune District",
        "state": "Maharashtra",
        "city": "Pune",
    }
}

OPEN_METEO_PAYLOAD = {
    "current": {
        "temperature_2m": 31.5,
        "relative_humidity_2m": 48,
        "wind_speed_10m": 9.0,
        "pressure_msl": 1008,
        "cloud_cover": 20,
        "weather_code": 1,
    },
    "daily": {"sunrise": ["2026-11-29T06:55"], "sunset": ["2026-11-29T17:58"]},
}

IP_API_PAYLOAD = {
    "status": "success",
    "city": "Pune",
    "regionName": "IP-reported region",
    "country": "India",
    "lat": PUNE_LAT,
    "lon": PUNE_LON,
    "timezone": "Asia/Kolkata",
}


class NetworkBlockedTestCase(unittest.TestCase):
    """Patches every outbound HTTP path. Unknown URLs are recorded and fail the test."""

    # Map of URL prefix -> payload returned by the fake requests.get.
    routes = {}

    def setUp(self):
        self.calls = []
        self.unexpected = []

        def fake_get(url, *args, **kwargs):
            self.calls.append(url)
            for prefix, payload in self.routes.items():
                if url.startswith(prefix):
                    return FakeResponse(payload)
            self.unexpected.append(url)
            raise AssertionError(f"unexpected outbound request: {url}")

        def fake_post(url, *args, **kwargs):
            self.unexpected.append(url)
            raise AssertionError(f"unexpected outbound POST: {url}")

        def fake_session_request(_session, method, url, *args, **kwargs):
            self.unexpected.append(url)
            raise AssertionError(f"unexpected outbound {method}: {url}")

        def fake_connect(_sock, address):
            self.unexpected.append(f"socket:{address}")
            raise AssertionError(f"unexpected socket connect: {address}")

        patches = [
            mock.patch("requests.get", side_effect=fake_get),
            mock.patch("requests.post", side_effect=fake_post),
            mock.patch("requests.Session.request", autospec=True, side_effect=fake_session_request),
            mock.patch("socket.socket.connect", autospec=True, side_effect=fake_connect),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.client = cropmate.app.test_client()

    def tearDown(self):
        # The app swallows exceptions, so check the record instead of relying on a raise.
        self.assertEqual(self.unexpected, [], "a test tried to reach a real external service")


class ReverseGeocodeHelperTest(NetworkBlockedTestCase):
    routes = {"https://nominatim.openstreetmap.org/reverse": NOMINATIM_PAYLOAD}

    def test_helper_accepts_lat_lon_and_parses_nominatim(self):
        result = cropmate.reverse_geocode(PUNE_LAT, PUNE_LON)
        self.assertEqual(
            result, {"district": "Pune District", "state": "Maharashtra", "city": "Pune"}
        )
        self.assertEqual(self.calls, ["https://nominatim.openstreetmap.org/reverse"])
        params = cropmate.requests.get.call_args.kwargs["params"]
        self.assertEqual((params["lat"], params["lon"]), (PUNE_LAT, PUNE_LON))

    def test_helper_is_not_the_route_view(self):
        view = cropmate.app.view_functions[self._endpoint_for("/api/location/reverse-geocode")]
        self.assertIsNot(cropmate.reverse_geocode, view)

    def _endpoint_for(self, rule):
        for r in cropmate.app.url_map.iter_rules():
            if r.rule == rule:
                return r.endpoint
        self.fail(f"no URL rule for {rule}")


class AutoDetectRouteTest(NetworkBlockedTestCase):
    routes = {
        "http://ip-api.com/json/": IP_API_PAYLOAD,
        "https://nominatim.openstreetmap.org/reverse": NOMINATIM_PAYLOAD,
        cropmate.WEATHER_BASE_URL: OPEN_METEO_PAYLOAD,
    }

    def test_returns_ip_location_enriched_by_reverse_geocode(self):
        resp = self.client.get("/api/auto-detect")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        location = body["location"]
        self.assertEqual(location["city"], "Pune")
        self.assertNotEqual(location["city"], "New Delhi")
        self.assertEqual((location["lat"], location["lon"]), (PUNE_LAT, PUNE_LON))
        # District and state come from the mocked Nominatim response.
        self.assertEqual(location["district"], "Pune District")
        self.assertEqual(location["region"], "Maharashtra")
        # Weather comes from the mocked Open-Meteo response.
        self.assertEqual(body["weather"]["temperature"], 31.5)
        self.assertEqual(body["nearest_state"], "Maharashtra")
        self.assertEqual(
            self.calls,
            [
                "http://ip-api.com/json/",
                "https://nominatim.openstreetmap.org/reverse",
                cropmate.WEATHER_BASE_URL,
            ],
        )


class SuitabilityFromCoordsRouteTest(NetworkBlockedTestCase):
    routes = {"https://nominatim.openstreetmap.org/reverse": NOMINATIM_PAYLOAD}

    def test_returns_200_for_coordinates_in_india(self):
        resp = self.client.get(f"/api/suitability/from-coords?lat={PUNE_LAT}&lon={PUNE_LON}")
        self.assertEqual(resp.status_code, 200, resp.get_json())
        body = resp.get_json()
        self.assertEqual(body["state"], "Maharashtra")
        self.assertEqual(body["district"], "Pune District")
        self.assertTrue(body["suitable_crops"])

    def test_missing_coordinates_still_400(self):
        resp = self.client.get("/api/suitability/from-coords?lat=18.5")
        self.assertEqual(resp.status_code, 400)


class LocationReverseGeocodeRouteTest(NetworkBlockedTestCase):
    routes = {}

    def test_post_route_uses_location_service(self):
        fake_location = {"city": "Pune", "state": "Maharashtra", "country": "India"}
        with mock.patch.object(
            location_service.location_service, "reverse_geocode", return_value=fake_location
        ) as svc:
            resp = self.client.post(
                "/api/location/reverse-geocode",
                json={"latitude": PUNE_LAT, "longitude": PUNE_LON},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"success": True, "location": fake_location})
        svc.assert_called_once_with(PUNE_LAT, PUNE_LON)

    def test_post_route_requires_coordinates(self):
        resp = self.client.post("/api/location/reverse-geocode", json={"latitude": PUNE_LAT})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json()["success"], False)


if __name__ == "__main__":
    unittest.main()
