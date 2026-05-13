from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import re

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

REQUEST_TIMEOUT_SECONDS = 12
MAX_RESPONSE_BYTES = 1_500_000


@dataclass
class Issue:
    type: str
    rule: str
    message: str
    element: str
    impact: str
    fix: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "rule": self.rule,
            "message": self.message,
            "element": self.element,
            "impact": self.impact,
            "fix": self.fix,
        }


def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def truncate_html_element(el: Any) -> str:
    text = str(el).strip().replace("\n", " ")
    if len(text) > 180:
        return text[:180] + "..."
    return text


def detect_heading_skips(soup: BeautifulSoup) -> list[Issue]:
    issues: list[Issue] = []
    last_level: int | None = None

    for heading in soup.find_all(re.compile(r"^h[1-6]$")):
        level = int(heading.name[1])
        if last_level is not None and level > last_level + 1:
            issues.append(
                Issue(
                    type="warning",
                    rule="WCAG 1.3.1",
                    message=f"Heading level jump from h{last_level} to h{level}",
                    element=truncate_html_element(heading),
                    impact="Screen reader navigation can become confusing.",
                    fix="Use heading levels in order without skipping levels.",
                )
            )
        last_level = level

    return issues


def detect_form_labels(soup: BeautifulSoup) -> list[Issue]:
    issues: list[Issue] = []

    for field in soup.find_all(["input", "select", "textarea"]):
        field_type = (field.get("type") or "").lower()
        if field_type in {"hidden", "submit", "button", "reset", "image"}:
            continue

        field_id = field.get("id")
        has_label_for = bool(field_id and soup.find("label", attrs={"for": field_id}))
        has_aria_label = bool(field.get("aria-label") or field.get("aria-labelledby"))

        if not has_label_for and not has_aria_label:
            issues.append(
                Issue(
                    type="error",
                    rule="WCAG 3.3.2",
                    message="Form control without accessible label",
                    element=truncate_html_element(field),
                    impact="Assistive tech users may not know the purpose of the field.",
                    fix="Add a <label for='...'> or aria-label/aria-labelledby.",
                )
            )

    return issues


def detect_images_without_alt(soup: BeautifulSoup) -> list[Issue]:
    issues: list[Issue] = []

    for img in soup.find_all("img"):
        if img.get("alt") is None:
            issues.append(
                Issue(
                    type="error",
                    rule="WCAG 1.1.1",
                    message="Image missing alt text",
                    element=truncate_html_element(img),
                    impact="Screen reader users cannot understand this image.",
                    fix="Add alt text; for decorative images use alt=''.",
                )
            )

    return issues


def detect_links_without_name(soup: BeautifulSoup) -> list[Issue]:
    issues: list[Issue] = []

    for link in soup.find_all("a"):
        has_text = bool(link.get_text(strip=True))
        has_aria = bool(link.get("aria-label") or link.get("aria-labelledby") or link.get("title"))
        if not has_text and not has_aria:
            issues.append(
                Issue(
                    type="error",
                    rule="WCAG 2.4.4",
                    message="Link without accessible name",
                    element=truncate_html_element(link),
                    impact="Screen reader users cannot understand link purpose.",
                    fix="Add visible text or aria-label/title.",
                )
            )

    return issues


def detect_inline_styles_that_need_manual_check(soup: BeautifulSoup) -> list[Issue]:
    issues: list[Issue] = []
    elements_with_color = soup.find_all(style=re.compile(r"color\s*:", re.I))

    for el in elements_with_color:
        issues.append(
            Issue(
                type="warning",
                rule="WCAG 1.4.3",
                message="Inline color style found; contrast should be verified",
                element=truncate_html_element(el),
                impact="Low contrast can reduce readability for low-vision users.",
                fix="Ensure minimum contrast ratio of 4.5:1 for normal text.",
            )
        )

    return issues


def calculate_score(total_issues: int, error_issues: int) -> int:
    # Penaliza más errores que warnings.
    score = 100 - (error_issues * 12) - ((total_issues - error_issues) * 5)
    return max(0, score)


@app.route("/analyze", methods=["POST"])
def analyze() -> Any:
    try:
        payload = request.get_json(silent=True) or {}
        url = (payload.get("url") or "").strip()

        if not url:
            return jsonify({"error": "Missing 'url' field"}), 400

        if not is_valid_url(url):
            return jsonify({"error": "Invalid URL. Use http:// or https://"}), 400

        headers = {"User-Agent": "a11y-simple/1.0 (+local checker)"}
        response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()

        if len(response.content) > MAX_RESPONSE_BYTES:
            return jsonify({"error": "Page too large to analyze with this lightweight checker"}), 413

        soup = BeautifulSoup(response.text, "html.parser")

        issues = []
        issues.extend(detect_images_without_alt(soup))
        issues.extend(detect_links_without_name(soup))
        issues.extend(detect_form_labels(soup))
        issues.extend(detect_heading_skips(soup))
        issues.extend(detect_inline_styles_that_need_manual_check(soup))

        total = len(issues)
        total_errors = sum(1 for i in issues if i.type == "error")
        score = calculate_score(total, total_errors)

        return jsonify(
            {
                "url": url,
                "score": score,
                "issues": [issue.to_dict() for issue in issues],
                "total": total,
                "summary": f"Found {total} issues ({total_errors} errors, {total - total_errors} warnings)",
            }
        )

    except requests.exceptions.RequestException as exc:
        return jsonify({"error": f"Could not fetch URL: {exc}"}), 502
    except Exception as exc:  # pragma: no cover
        return jsonify({"error": f"Internal error: {exc}"}), 500


@app.route("/health", methods=["GET"])
def health() -> Any:
    return jsonify({"status": "ok", "service": "a11y-simple"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
