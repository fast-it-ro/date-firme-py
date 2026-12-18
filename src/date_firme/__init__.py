"""Date firme după CUI din ANAF, prin API-ul MentorSync (https://mentorsync.ro/date-firme)."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

__all__ = ["DateFirme", "DateFirmeError", "normalize_cui", "is_valid_cui", "DEFAULT_BASE_URL"]
__version__ = "1.0.0"

DEFAULT_BASE_URL = "https://api.mentorsync.ro/v1"
_KEY_RE = re.compile(r"^ms_[0-9a-f]{40}$")


def normalize_cui(value: Any) -> str:
    """"RO 14.399.840" -> "14399840"; "" when it is not 2 to 10 digits."""
    v = re.sub(r"[\s.\-]+", "", str(value or "")).upper()
    v = re.sub(r"^RO", "", v)
    return v if re.fullmatch(r"[1-9]\d{1,9}", v) else ""


def is_valid_cui(value: Any) -> bool:
    """True when the code is well formed and its control digit matches. Offline."""
    cui = normalize_cui(value)
    if not cui:
        return False
    body = cui[:-1].rjust(9, "0")
    total = sum(int(d) * int(k) for d, k in zip(body, "753217532"))
    c = total * 10 % 11
    return (0 if c == 10 else c) == int(cui[-1])


class DateFirmeError(Exception):
    """error: invalid_cui, not_found, invalid_key, quota_exceeded, anaf_unavailable, too_many_requests, network_error."""

    def __init__(self, error: str, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.error = error
        self.status = status


class DateFirme:
    """Client for GET /v1/firme/{cui}. Free key (100 lookups a month): https://mentorsync.ro/date-firme"""

    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 15) -> None:
        if not _KEY_RE.match(str(api_key)):
            raise ValueError(
                "A MentorSync key looks like ms_ followed by 40 hex characters. "
                "Get one free at https://mentorsync.ro/date-firme"
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.remaining: Optional[int] = None
        """Lookups left this month, from the last answer; None before the first lookup."""

    def lookup(self, cui: Any) -> Dict[str, Any]:
        code = normalize_cui(cui)
        if not is_valid_cui(code):
            # Checked here so a wrong code does not use up a lookup.
            raise DateFirmeError("invalid_cui", "CUI invalid: format greșit sau cifra de control nu se potrivește.", 400)
        req = urllib.request.Request(
            f"{self.base_url}/firme/{code}",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": f"date-firme-python/{__version__}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                status, headers, body = res.status, res.headers, res.read()
        except urllib.error.HTTPError as e:
            status, headers, body = e.code, e.headers, e.read()
        except (urllib.error.URLError, OSError) as e:
            raise DateFirmeError("network_error", f"Nu s-a putut contacta API-ul: {e}") from e

        quota = headers.get("X-Quota-Remaining") if headers else None
        if quota is not None:
            self.remaining = int(quota)
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise DateFirmeError("network_error", f"Răspuns neașteptat de la API (HTTP {status}).", status)
        if status != 200:
            raise DateFirmeError(str(data.get("error", f"http_{status}")), str(data.get("message", f"HTTP {status}")), status)
        return data
