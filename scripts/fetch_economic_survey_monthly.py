from __future__ import annotations

import json
import io
import os
import re
import ssl
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse

import pdfplumber
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "PolityPolicyUpdate Economic Survey monthly extractor"
MONTHS = {name: number for number, name in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
TARGETS = {
    "gst": ("tab91.pdf", "GST"),
    "upi": ("tab92.pdf", "UPI"),
    "iip": ("tab92.pdf", "IIP General Index"),
    "forex": ("tab93.pdf", "Forex Reserves"),
    "sensex": ("tab93.pdf", "Sensex"),
    "nifty": ("tab93.pdf", "Nifty Index"),
    "nifty_vix": ("tab93.pdf", "Nifty VIX"),
    "rupee": ("tab94.pdf", "Exchange Rate"),
    "power_consumption": ("tab91.pdf", "Power"),
    "eway_bills": ("tab91.pdf", "E-way"),
    "rail_freight": ("tab91.pdf", "Rail"),
    "port_cargo": ("tab91.pdf", "Port"),
    "core_industries": ("tab92.pdf", "8-Core Industries"),
    "crude_oil": ("tab93.pdf", "Indian"),
    "fuel_consumption": ("tab94.pdf", "Fuel Consumption"),
    "merchandise_exports": ("tab94.pdf", "Exports"),
    "merchandise_imports": ("tab94.pdf", "Imports"),
}
EDITIONS = [
    ("https://www.indiabudget.gov.in/budget2022-23/economicsurvey/doc/stat/", False),
    ("https://www.indiabudget.gov.in/budget2023-24/economicsurvey/doc/stat/", False),
    ("https://www.indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/", False),
    ("https://www.indiabudget.gov.in/economicsurvey/doc/stat/", True),
]
OEA_URL = "https://eaindustry.nic.in/download_data_2223.asp"
FISCAL_EDITIONS = [
    ("https://www.indiabudget.gov.in/budget2022-23/economicsurvey/doc/stat/tab24.xlsx", "2022-23"),
    ("https://www.indiabudget.gov.in/budget2023-24/economicsurvey/doc/stat/tab24.xlsx", "2023-24"),
    ("https://www.indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/tab24.xlsx", "2024-25"),
    ("https://www.indiabudget.gov.in/economicsurvey/doc/stat/tab2.4.xlsx", "latest"),
]


def download(base_url: str, name: str) -> bytes:
    request = Request(base_url + name, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=60) as response:
        return response.read()


def reverse_text(value: object) -> str:
    return str(value or "").replace("\n", " ").strip()[::-1]


def parse_period(value: object) -> str | None:
    match = re.search(r"([A-Z][a-z]{2})-(\d{2})", reverse_text(value))
    if not match or match.group(1) not in MONTHS:
        return None
    return f"20{match.group(2)}-{MONTHS[match.group(1)]:02d}"


def parse_number(value: object) -> float | None:
    text = reverse_text(value).replace(",", "").replace("'", "").strip()
    if not text or text in {"-", "..", "..."}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _is_cert_verify_error(error: BaseException) -> bool:
    reason = getattr(error, "reason", error)
    return isinstance(reason, ssl.SSLCertVerificationError)


_CHAIN_CONTEXTS: dict[str, ssl.SSLContext] = {}


def _chain_completing_context(host: str) -> ssl.SSLContext:
    """Return a verifying context that also trusts the issuer named in the server certificate's AIA field.

    eaindustry.nic.in omits its intermediate certificate. Browsers and Windows fetch it automatically; OpenSSL
    does not. The issuer is still checked against the system roots, so verification stays on.
    """
    if host not in _CHAIN_CONTEXTS:
        leaf = ssl.get_server_certificate((host, 443), timeout=30)
        with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as handle:
            handle.write(leaf)
        try:
            issuers = ssl._ssl._test_decode_cert(handle.name).get("caIssuers") or ()
        finally:
            os.unlink(handle.name)
        if not issuers:
            raise ssl.SSLError(f"{host} sends an incomplete chain and names no issuer to fetch")
        with urlopen(Request(issuers[0], headers={"User-Agent": USER_AGENT}), timeout=30) as response:
            issuer = response.read()
        context = ssl.create_default_context()
        context.load_verify_locations(cadata=issuer.decode() if issuer.startswith(b"-----") else ssl.DER_cert_to_PEM_cert(issuer))
        _CHAIN_CONTEXTS[host] = context
    return _CHAIN_CONTEXTS[host]


def open_url(url: str, attempts: int = 3):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    host = urlparse(url).hostname or ""
    for attempt in range(attempts):
        try:
            if host in _CHAIN_CONTEXTS:
                return urlopen(request, timeout=60, context=_CHAIN_CONTEXTS[host])
            return urlopen(request, timeout=60)
        except URLError as error:
            if _is_cert_verify_error(error):
                _chain_completing_context(host)
                continue
            # The OEA server sometimes resets the connection that follows a failed handshake.
            if not isinstance(getattr(error, "reason", None), ConnectionResetError) or attempt == attempts - 1:
                raise
            time.sleep(2 * (attempt + 1))
    return urlopen(request, timeout=60, context=_CHAIN_CONTEXTS.get(host))


def fetch_wpi() -> dict:
    with open_url(OEA_URL) as response:
        page = response.read().decode("utf-8", errors="replace")
    match = re.search(r'href=["\']([^"\']*wpi_monthly_index_\d+\.xlsx)', page, re.I)
    if not match:
        raise ValueError("OEA WPI monthly workbook link not found")
    with open_url(urljoin(OEA_URL, match.group(1))) as response:
        workbook = openpyxl.load_workbook(io.BytesIO(response.read()), data_only=True, read_only=True)
    rows = workbook.active.iter_rows(values_only=True)
    header = next(rows)
    all_commodities = next((row for row in rows if row[0] == "ALL"), None)
    if not all_commodities:
        raise ValueError("OEA WPI workbook has no All Commodities row")
    values = {}
    for label, value in zip(header[4:], all_commodities[4:]):
        if value is not None:
            try:
                period = label.strftime("%Y-%m") if hasattr(label, "strftime") else datetime.strptime(str(label), "%b-%y").strftime("%Y-%m")
                values[period] = float(value)
            except (TypeError, ValueError):
                continue
    # The dashboard charts WPI inflation, which OEA defines as the year-on-year change in the All Commodities index.
    inflation = {}
    for period, index in values.items():
        year, month = period.split("-")
        base = values.get(f"{int(year) - 1}-{month}")
        if base:
            inflation[period] = round((index / base - 1) * 100, 2)
    if len(inflation) < 6:
        raise ValueError("OEA WPI workbook yielded too few year-on-year observations")
    labels = sorted(inflation)
    return {
        "labels": labels,
        "values": [inflation[label] for label in labels],
        "source": "Office of Economic Adviser, DPIIT: WPI (base 2022-23 = 100) monthly index workbook, All Commodities",
        "note": "Year-on-year change in the All Commodities index, the definition used in OEA's monthly WPI press release.",
    }


def fetch_fiscal_deficit() -> dict:
    values = {}
    for url, edition in FISCAL_EDITIONS:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=60) as response:
            workbook = openpyxl.load_workbook(io.BytesIO(response.read()), data_only=True, read_only=True)
        rows = workbook.active.iter_rows(values_only=True)
        next(rows)
        years = next(rows)
        if not any("20" in str(value) for value in years):
            years = next(rows)
        deficit = next((row for row in rows if "Fiscal Deficit" in str(row[1] or "")), None)
        if not deficit:
            continue
        for year, value in zip(years[2:], deficit[2:]):
            if year and isinstance(value, (int, float)):
                values[str(year).replace("\n", "").strip()] = float(value)
    labels = sorted(values)
    if len(labels) < 4:
        raise ValueError("Economic Survey fiscal table yielded too few annual observations")
    return {"labels": labels, "values": [values[label] for label in labels], "source": "Economic Survey Statistical Appendix table 2.4; fiscal deficit as percent of GDP"}


def extract(pdf_bytes: bytes, target: str) -> dict:
    periods: dict[int, str] = {}
    values: dict[str, float] = {}
    with pdfplumber.open(__import__("io").BytesIO(pdf_bytes)) as document:
        for page in document.pages:
            for table in page.extract_tables():
                date_row = next((row for row in table if sum(parse_period(cell) is not None for cell in row) >= 3), None)
                if not date_row:
                    continue
                page_periods = {index: parse_period(cell) for index, cell in enumerate(date_row)}
                for row in table:
                    label = " ".join(reverse_text(cell) for cell in row[:4] if cell).strip()
                    if target.lower() not in label.lower():
                        continue
                    for index, period in page_periods.items():
                        if period:
                            value = parse_number(row[index]) if index < len(row) else None
                            if value is not None:
                                periods[index] = period
                                values[period] = value
    labels = sorted(values)
    if len(labels) < 6:
        raise ValueError(f"Economic Survey table did not yield enough monthly values for {target}")
    return values


def _keep_previous(result: dict, previous: dict, key: str, error: str) -> None:
    """Keep the last published series when a refresh fails, so one outage cannot blank a chart."""
    earlier = previous.get(key) or {}
    if earlier.get("labels") and earlier.get("values"):
        result["series"][key] = earlier
        print(f"warning: {key} refresh failed, keeping the previous series: {error}", file=sys.stderr)
    else:
        result["series"][key] = {"error": error}


def main() -> None:
    output = ROOT / "data" / "economic-survey-monthly.json"
    try:
        previous = json.loads(output.read_text(encoding="utf-8")).get("series", {})
    except (OSError, ValueError):
        previous = {}
    result = {"generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "series": {}}
    for key, (filename, target) in TARGETS.items():
        merged = {}
        errors = []
        for edition, is_current in EDITIONS:
            try:
                edition_filename = filename.replace("tab9", "tab9.") if is_current else filename
                merged.update(extract(download(edition, edition_filename), target))
            except Exception as error:
                errors.append(f"{edition}: {error}")
        labels = sorted(merged)
        if len(labels) < 6:
            _keep_previous(result, previous, key, "; ".join(errors) or "No observations extracted")
        else:
            result["series"][key] = {
                "labels": labels,
                "values": [merged[label] for label in labels],
                "source": "Economic Survey Statistical Appendix tables 9.1-9.4 across 2022-23 to latest edition",
            }
    for key, fetch in (("wpi", fetch_wpi), ("fiscal_deficit", fetch_fiscal_deficit)):
        try:
            result["series"][key] = fetch()
        except Exception as error:
            _keep_previous(result, previous, key, str(error))
    result_text = json.dumps(result, indent=2) + "\n"
    output.write_text(result_text, encoding="utf-8")
    (ROOT / "docs" / "data" / "economic-survey-monthly.json").write_text(result_text, encoding="utf-8")


if __name__ == "__main__":
    main()
