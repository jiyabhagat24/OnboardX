import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

import server
from samples import get_samples

EXPECTED = ["APPROVED", "PENDING_DOCUMENTS", "ESCALATED", "REJECTED", "ESCALATED", "REJECTED"]


@pytest.fixture(scope="module")
def base():
    httpd = server.make_server(0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.status, r.read()


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_home_page_served(base):
    status, body = get(base + "/")
    assert status == 200 and b"OnboardX" in body


def test_samples_endpoint_has_custom_option(base):
    _, body = get(base + "/api/samples")
    items = json.loads(body)
    assert len(items) == 7 and items[-1]["title"] == "Enter my own"


@pytest.mark.parametrize("i,expected", list(enumerate(EXPECTED)))
def test_check_endpoint_decisions(base, i, expected):
    applicant = list(get_samples().values())[i]
    status, data = post(base + "/api/check", applicant)
    assert status == 200 and data["decision"] == expected
    assert len(data["steps"]) == 4


def test_missing_name_is_friendly_error(base):
    status, data = post(base + "/api/check", {"name": "", "dob": "2000-01-01"})
    assert status == 400 and "name" in data["error"].lower()


def test_bad_date_is_friendly_error(base):
    status, data = post(base + "/api/check", {"name": "A B", "dob": "not-a-date"})
    assert status == 400


def test_path_traversal_blocked(base):
    with pytest.raises(urllib.error.HTTPError) as e:
        get(base + "/../server.py")
    assert e.value.code == 404
