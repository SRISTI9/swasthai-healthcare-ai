"""Public, read-only health information search helpers."""
from __future__ import annotations

from html import unescape
import re
from typing import Any

import requests

MEDLINEPLUS_URL = "https://wsearch.nlm.nih.gov/ws/query"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def search_medlineplus(query: str, limit: int = 5) -> tuple[list[dict[str, str]], str | None]:
    """Search NIH MedlinePlus; returns a safe empty result when offline."""
    try:
        response = requests.get(
            MEDLINEPLUS_URL,
            params={"db": "healthTopics", "term": query, "retmax": limit},
            timeout=8,
            headers={"User-Agent": "SwasthAI-Student-Project/1.0"},
        )
        response.raise_for_status()
        import xml.etree.ElementTree as ET

        root = ET.fromstring(response.content)
        results: list[dict[str, str]] = []
        for doc in root.findall(".//document"):
            fields: dict[str, Any] = {
                item.attrib.get("name", ""): _clean(item.text or "") for item in doc.findall("content")
            }
            title = fields.get("title", "MedlinePlus result")
            url = fields.get("url", "https://medlineplus.gov/")
            summary = fields.get("snippet", fields.get("FullSummary", ""))
            results.append({"title": title, "url": url, "summary": summary[:700]})
        return results, None
    except (requests.RequestException, ValueError) as exc:
        return [], f"MedlinePlus could not be reached right now: {exc}"
