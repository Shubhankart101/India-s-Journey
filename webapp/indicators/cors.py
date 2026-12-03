"""CORS for the AI endpoints only, so the static dashboards can call them with a bearer token. No cookies are shared."""
from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers

AI_PREFIX = '/api/ai/'


class AiCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get('Origin')
        applies = bool(origin) and request.path.startswith(AI_PREFIX) and origin in settings.AI_CORS_ORIGINS
        if applies and request.method == 'OPTIONS':
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)
        if applies:
            response['Access-Control-Allow-Origin'] = origin
            response['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
            response['Access-Control-Allow-Headers'] = 'Authorization, Content-Type'
            response['Access-Control-Max-Age'] = '86400'
        patch_vary_headers(response, ['Origin'])
        return response
