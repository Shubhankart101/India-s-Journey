"""Minimal Azure OpenAI chat-completions client (stdlib only) with tool calling."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings

from .budget import AiUnavailable

logger = logging.getLogger(__name__)
TIMEOUT_SECONDS = 30


def is_configured() -> bool:
    return bool(settings.AZURE_OPENAI_ENDPOINT and settings.AZURE_OPENAI_API_KEY)


def chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Return {'message': assistant message dict, 'prompt_tokens': int, 'completion_tokens': int}."""
    if not is_configured():
        raise AiUnavailable(503, 'Ask the Atlas is not enabled on this deployment.')
    url = (
        f'{settings.AZURE_OPENAI_ENDPOINT.rstrip("/")}/openai/deployments/'
        f'{settings.AZURE_OPENAI_CHAT_DEPLOYMENT}/chat/completions?api-version={settings.AZURE_OPENAI_API_VERSION}'
    )
    body: dict[str, Any] = {
        'messages': messages,
        'max_tokens': settings.AI_MAX_OUTPUT_TOKENS,
        'temperature': 0.1,
    }
    if tools:
        body['tools'] = tools
        body['tool_choice'] = 'auto'
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'api-key': settings.AZURE_OPENAI_API_KEY},
        method='POST',
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as error:
        logger.warning('Azure OpenAI returned HTTP %s', error.code)
        raise AiUnavailable(502 if error.code != 429 else 503, 'The AI service is busy or unavailable. Try again shortly.') from error
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        logger.warning('Azure OpenAI request failed: %s', error)
        raise AiUnavailable(502, 'The AI service could not be reached. Try again shortly.') from error
    try:
        message = payload['choices'][0]['message']
    except (KeyError, IndexError, TypeError) as error:
        raise AiUnavailable(502, 'The AI service returned an unexpected response.') from error
    usage = payload.get('usage') or {}
    return {
        'message': message,
        'prompt_tokens': int(usage.get('prompt_tokens') or 0),
        'completion_tokens': int(usage.get('completion_tokens') or 0),
    }
