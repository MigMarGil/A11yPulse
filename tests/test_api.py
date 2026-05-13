from unittest.mock import Mock, patch

from backend.app import app


HTML_OK = """
<html>
  <body>
    <h1>Main</h1>
    <img src=\"x.png\" alt=\"desc\" />
    <a href=\"/home\">Home</a>
    <label for=\"email\">Email</label>
    <input id=\"email\" type=\"email\" />
  </body>
</html>
"""

HTML_WITH_ISSUES = """
<html>
  <body>
    <h1>Main</h1><h3>Skipped</h3>
    <img src=\"x.png\" />
    <a href=\"/home\"></a>
    <input id=\"name\" type=\"text\" />
  </body>
</html>
"""


def test_health():
    client = app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json["status"] == "ok"


def test_analyze_missing_url():
    client = app.test_client()
    res = client.post("/analyze", json={})
    assert res.status_code == 400


def test_analyze_valid_page_low_issues():
    client = app.test_client()

    fake_res = Mock()
    fake_res.text = HTML_OK
    fake_res.content = HTML_OK.encode()
    fake_res.raise_for_status = Mock()

    with patch("backend.app.requests.get", return_value=fake_res):
      res = client.post("/analyze", json={"url": "https://example.com"})

    assert res.status_code == 200
    assert res.json["total"] == 0
    assert res.json["score"] == 100


def test_analyze_detects_issues():
    client = app.test_client()

    fake_res = Mock()
    fake_res.text = HTML_WITH_ISSUES
    fake_res.content = HTML_WITH_ISSUES.encode()
    fake_res.raise_for_status = Mock()

    with patch("backend.app.requests.get", return_value=fake_res):
        res = client.post("/analyze", json={"url": "https://example.com"})

    assert res.status_code == 200
    assert res.json["total"] >= 3
    assert res.json["score"] < 100
