"""
offline_api.py - Standalone REST API client blueprint for code review only.
IMPORTANT: Designed for offline inspection. Do NOT import or execute from app.py.
"""

import json
import urllib.error
import urllib.request

BASE_URL = "https://example.invalid"
DEFAULT_TIMEOUT = 10


def _build_headers(bearer_token: str | None = None) -> dict:
    """Assembles HTTP JSON headers with an optional Bearer authentication token."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    return headers


def get_learner(learner_id: str, bearer_token: str | None = None) -> dict:
    """GET /api/learner/{id} - Fetches a single learner resource by ID."""
    endpoint = f"{BASE_URL}/api/learner/{learner_id}"
    req = urllib.request.Request(
        endpoint,
        headers=_build_headers(bearer_token),
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise RuntimeError(f"Server returned unexpected status: {response.status}")
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return {"error": f"HTTP {err.code}: {err.reason}", "status": err.code}
    except urllib.error.URLError as err:
        return {"error": f"Connection failed: {err.reason}"}
    except Exception as exc:
        return {"error": f"GET request error: {exc}"}


def create_learner(payload: dict, bearer_token: str | None = None) -> dict:
    """POST /api/learner - Submits a new learner payload to the server."""
    endpoint = f"{BASE_URL}/api/learner"
    encoded_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=encoded_body,
        headers=_build_headers(bearer_token),
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status not in (200, 201):
                raise RuntimeError(f"Server returned unexpected status: {response.status}")
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return {"error": f"HTTP {err.code}: {err.reason}", "status": err.code}
    except urllib.error.URLError as err:
        return {"error": f"Connection failed: {err.reason}"}
    except Exception as exc:
        return {"error": f"POST request error: {exc}"}


def update_learner(learner_id: str, payload: dict, bearer_token: str | None = None) -> dict:
    """PUT /api/learner/{id} - Replaces or updates an existing learner resource."""
    endpoint = f"{BASE_URL}/api/learner/{learner_id}"
    encoded_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=encoded_body,
        headers=_build_headers(bearer_token),
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise RuntimeError(f"Server returned unexpected status: {response.status}")
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return {"error": f"HTTP {err.code}: {err.reason}", "status": err.code}
    except urllib.error.URLError as err:
        return {"error": f"Connection failed: {err.reason}"}
    except Exception as exc:
        return {"error": f"PUT request error: {exc}"}


def delete_learner(learner_id: str, bearer_token: str | None = None) -> dict:
    """DELETE /api/learner/{id} - Removes a learner resource from the server."""
    endpoint = f"{BASE_URL}/api/learner/{learner_id}"
    req = urllib.request.Request(
        endpoint,
        headers=_build_headers(bearer_token),
        method="DELETE",
    )
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status not in (200, 204):
                raise RuntimeError(f"Server returned unexpected status: {response.status}")
            raw_data = response.read().decode("utf-8")
            return json.loads(raw_data) if raw_data else {"status": "deleted"}
    except urllib.error.HTTPError as err:
        return {"error": f"HTTP {err.code}: {err.reason}", "status": err.code}
    except urllib.error.URLError as err:
        return {"error": f"Connection failed: {err.reason}"}
    except Exception as exc:
        return {"error": f"DELETE request error: {exc}"}

