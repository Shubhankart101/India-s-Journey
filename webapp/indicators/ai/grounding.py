"""Figure-grounding check: every number in an answer should appear in a tool result.

The check is advisory. It never blocks an answer; it tells the page which figures it could not verify.
"""

from __future__ import annotations

import re

NUMBER = re.compile(r'(?<![\w.])-?\d[\d,]*(?:\.\d+)?')
CITATION = re.compile(r'\[[a-z0-9_]+\]')
YEAR = re.compile(r'^(19|20)\d\d$')
MAX_FIGURES = 12


def _numbers(text: str) -> list[tuple[float, int]]:
    """Return (value, decimal places) for each number in the text."""
    found = []
    for raw in NUMBER.findall(text):
        cleaned = raw.replace(',', '')
        try:
            value = float(cleaned)
        except ValueError:
            continue
        found.append((value, len(cleaned.split('.')[1]) if '.' in cleaned else 0))
    return found


def unverified_figures(answer: str, tool_outputs: list[str]) -> list[str]:
    """Figures quoted in the answer that no tool result supports (after rounding)."""
    evidence = [value for text in tool_outputs for value, _ in _numbers(text)]
    missing: list[str] = []
    for raw in NUMBER.findall(CITATION.sub('', answer)):
        cleaned = raw.replace(',', '')
        if YEAR.match(cleaned.lstrip('-')):
            continue
        value = float(cleaned)
        places = len(cleaned.split('.')[1]) if '.' in cleaned else 0
        tolerance = 0.5 * 10 ** -places + 1e-9
        if abs(value) < 10 and places == 0:
            continue  # counts like "three states" or "ranked 2nd" are not data figures
        if any(abs(abs(value) - abs(known)) <= tolerance for known in evidence) and raw not in missing:
            continue
        if raw not in missing:
            missing.append(raw)
    return missing[:MAX_FIGURES]
