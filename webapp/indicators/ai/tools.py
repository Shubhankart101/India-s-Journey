"""Tools the agent may call. All numbers come from the catalogue database, never from the model."""

from __future__ import annotations

import json
import math
import re
from typing import Any

from django.db.models import Q

from ..models import Indicator

MAX_POINTS = 36
MAX_TOOL_CHARS = 6000
YEAR = re.compile(r'\b(19\d\d|20\d\d)\b')

TOOL_SPECS = [
    {
        'type': 'function',
        'function': {
            'name': 'search_indicators',
            'description': 'Find catalogue indicators by keywords. Returns keys, titles, latest values and frequency.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'query': {'type': 'string', 'description': 'Keywords such as "solar capacity" or "court pendency".'},
                    'limit': {'type': 'integer', 'description': 'Maximum results, 1 to 8.'},
                },
                'required': ['query'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_series',
            'description': 'Fetch the data points, unit, source and notes of one indicator by key.',
            'parameters': {
                'type': 'object',
                'properties': {'key': {'type': 'string'}},
                'required': ['key'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'series_stats',
            'description': 'Compute first, latest, peak, trough, change and compound annual growth for one indicator.',
            'parameters': {
                'type': 'object',
                'properties': {'key': {'type': 'string'}},
                'required': ['key'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'correlate',
            'description': 'Pearson correlation of two indicators over their shared periods.',
            'parameters': {
                'type': 'object',
                'properties': {'key_a': {'type': 'string'}, 'key_b': {'type': 'string'}},
                'required': ['key_a', 'key_b'],
            },
        },
    },
]


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 4)


def _points(indicator: Indicator) -> list[tuple[str, float]]:
    datasets = indicator.datasets or []
    values = datasets[0].get('values', []) if datasets and isinstance(datasets[0], dict) else []
    points = []
    for label, value in zip(indicator.labels or [], values):
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            points.append((str(label), float(value)))
    return points


def _load(key: Any) -> Indicator | None:
    if not isinstance(key, str):
        return None
    return Indicator.objects.filter(key=key.strip()).select_related('category', 'subgroup').first()


def search_indicators(query: str, limit: int = 6) -> dict[str, Any]:
    terms = [term for term in re.findall(r'[a-z0-9]+', str(query).lower()) if len(term) > 1][:8]
    if not terms:
        return {'results': []}
    match = Q()
    for term in terms:
        match |= Q(search_text__contains=term)
    rows = (
        Indicator.objects.filter(is_live=True).filter(match)
        .select_related('category', 'subgroup')
        .only('key', 'title', 'suffix', 'frequency', 'latest_label', 'latest_value', 'search_text', 'position',
              'category__name', 'subgroup__name')[:300]
    )

    def score(row):
        title = row.title.lower()
        return sum(term in row.search_text for term in terms) + 2 * sum(term in title for term in terms)

    best = sorted(rows, key=lambda row: (-score(row), row.position))[:max(1, min(int(limit or 6), 8))]
    return {'results': [
        {
            'key': row.key, 'title': row.title, 'group': row.category.name, 'subgroup': row.subgroup.name,
            'frequency': row.frequency, 'unit': row.suffix.strip(),
            'latest': {'period': row.latest_label, 'value': row.latest_value},
        }
        for row in best
    ]}


def get_series(key: str) -> dict[str, Any]:
    indicator = _load(key)
    if indicator is None:
        return {'error': f'Unknown indicator key: {key}'}
    points = _points(indicator)
    if not points:
        return {'error': f'{indicator.key} has no numeric data points.', 'key': indicator.key}
    chronological = all(YEAR.search(label) for label, _ in points)
    truncated = len(points) > MAX_POINTS
    shown = points[-MAX_POINTS:] if chronological else points[:MAX_POINTS]
    dataset = (indicator.datasets or [{}])[0]
    return {
        'key': indicator.key, 'title': indicator.title, 'unit': indicator.suffix.strip() or indicator.unit,
        'frequency': indicator.frequency, 'source': indicator.source, 'source_url': indicator.source_url,
        'note': (indicator.note or '')[:300], 'series_label': dataset.get('label', ''),
        'point_count': len(points), 'truncated': truncated,
        'points': [[label, _round(value)] for label, value in shown],
    }


def series_stats(key: str) -> dict[str, Any]:
    indicator = _load(key)
    if indicator is None:
        return {'error': f'Unknown indicator key: {key}'}
    points = _points(indicator)
    if len(points) < 2:
        return {'error': f'{indicator.key} needs at least two numeric points.', 'key': indicator.key}
    first, latest = points[0], points[-1]
    peak = max(points, key=lambda point: point[1])
    trough = min(points, key=lambda point: point[1])
    delta = latest[1] - first[1]
    first_year, latest_year = YEAR.search(first[0]), YEAR.search(latest[0])
    cagr = None
    if first_year and latest_year and first[1] > 0 and latest[1] > 0:
        span = int(latest_year.group(1)) - int(first_year.group(1))
        if span >= 2:
            cagr = ((latest[1] / first[1]) ** (1 / span) - 1) * 100
    return {
        'key': indicator.key, 'title': indicator.title, 'unit': indicator.suffix.strip() or indicator.unit,
        'point_count': len(points),
        'first': {'period': first[0], 'value': _round(first[1])},
        'latest': {'period': latest[0], 'value': _round(latest[1])},
        'peak': {'period': peak[0], 'value': _round(peak[1])},
        'trough': {'period': trough[0], 'value': _round(trough[1])},
        'change': _round(delta),
        'change_pct': _round(delta / abs(first[1]) * 100) if first[1] else None,
        'cagr_pct': _round(cagr),
    }


def _pearson(a: list[float], b: list[float]) -> float | None:
    n = len(a)
    if n < 4:
        return None
    mean_a, mean_b = sum(a) / n, sum(b) / n
    da, db = [x - mean_a for x in a], [y - mean_b for y in b]
    denominator = math.sqrt(sum(x * x for x in da) * sum(y * y for y in db))
    if denominator < 1e-12:
        return None
    return max(-1.0, min(1.0, sum(x * y for x, y in zip(da, db)) / denominator))


def correlate(key_a: str, key_b: str) -> dict[str, Any]:
    first, second = _load(key_a), _load(key_b)
    missing = [str(key) for key, item in ((key_a, first), (key_b, second)) if item is None]
    if missing:
        return {'error': f"Unknown indicator key(s): {', '.join(missing)}"}
    left, right = dict(_points(first)), dict(_points(second))
    labels = [label for label in left if label in right]
    if all(label[:4].isdigit() for label in labels):
        labels.sort()
    a, b = [left[label] for label in labels], [right[label] for label in labels]
    steps_a = [y - x for x, y in zip(a, a[1:])]
    steps_b = [y - x for x, y in zip(b, b[1:])]
    return {
        'keys': [first.key, second.key], 'titles': [first.title, second.title],
        'shared_periods': len(labels),
        'range': [labels[0], labels[-1]] if labels else None,
        'r_levels': _round(_pearson(a, b)),
        'r_period_changes': _round(_pearson(steps_a, steps_b)),
        'caution': 'Correlation is not causation. Trending series can correlate by chance; prefer r_period_changes.',
    }


def run_tool(name: str, raw_arguments: str) -> tuple[dict[str, Any], list[str]]:
    """Execute one tool call; returns (result, indicator keys that the result is based on)."""
    try:
        args = json.loads(raw_arguments or '{}')
        if not isinstance(args, dict):
            raise ValueError
    except ValueError:
        return {'error': 'Arguments must be a JSON object.'}, []
    if name == 'search_indicators':
        return search_indicators(args.get('query', ''), args.get('limit', 6)), []
    if name == 'get_series':
        result = get_series(args.get('key'))
        return result, [result['key']] if 'key' in result else []
    if name == 'series_stats':
        result = series_stats(args.get('key'))
        return result, [result['key']] if 'key' in result else []
    if name == 'correlate':
        result = correlate(args.get('key_a'), args.get('key_b'))
        return result, result.get('keys', [])
    return {'error': f'Unknown tool: {name}'}, []


def serialize(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False)[:MAX_TOOL_CHARS]
