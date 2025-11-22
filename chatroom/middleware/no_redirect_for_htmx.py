# middleware/no_redirect_for_htmx.py
from django.http import HttpResponse
from django.shortcuts import redirect
from django.conf import settings

class HtmxLoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # If HTMX asked for a page requiring auth, avoid redirect loop
        if request.headers.get("HX-Request") and response.status_code == 302:
            if settings.LOGIN_URL in response["Location"]:
                return HttpResponse("Unauthorized", status=401)

        return response
