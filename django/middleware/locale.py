from django.conf import settings
from django.conf.urls.i18n import is_language_prefix_patterns_used
from django.http import HttpResponseRedirect
from django.middleware import MiddlewareMixin
from django.urls import get_script_prefix, is_valid_path
from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.encoding import escape_uri_path
from django.utils.http import escape_leading_slashes


class LocaleMiddleware(MiddlewareMixin):
    """
    Parse a request and decide what translation object to install in the
    current thread context. This allows pages to be dynamically translated to
    the language the user desires (if the language is available).
    """

    async_capable = False
    response_redirect_class = HttpResponseRedirect

    def process_request(self, request):
        urlconf = getattr(request, "urlconf", settings.ROOT_URLCONF)
        (
            i18n_patterns_used,
            prefixed_default_language,
        ) = is_language_prefix_patterns_used(urlconf)
        language = translation.get_language_from_request(
            request, check_path=i18n_patterns_used
        )
        language_from_path = translation.get_language_from_path(request.path_info)
        if (
            not language_from_path
            and i18n_patterns_used
            and not prefixed_default_language
        ):
            language = settings.LANGUAGE_CODE
        translation.activate(language)
        request.LANGUAGE_CODE = translation.get_language()

    def process_response(self, request, response):
        language = translation.get_language()
        language_from_path = translation.get_language_from_path(request.path_info)
        urlconf = getattr(request, "urlconf", settings.ROOT_URLCONF)
        (
            i18n_patterns_used,
            prefixed_default_language,
        ) = is_language_prefix_patterns_used(urlconf)

        if response.status_code == 404 and i18n_patterns_used:
            path_info = request.path_info
            language_path = None
            if language_from_path:
                # Replace an unsupported variant with its fallback language.
                path_language, separator, rest = path_info[1:].partition("/")
                if path_language != language:
                    prefix = (
                        f"/{language}"
                        if prefixed_default_language
                        or language != settings.LANGUAGE_CODE
                        else ""
                    )
                    language_path = f"{prefix}{separator}{rest}"
            elif prefixed_default_language:
                # Try adding a missing language prefix.
                prefix = f"/{language}"
                language_path = f"/{language}{path_info}"

            path_valid = language_path and is_valid_path(language_path, urlconf)
            path_needs_slash = (
                language_path
                and not path_valid
                and settings.APPEND_SLASH
                and not language_path.endswith("/")
                and is_valid_path(f"{language_path}/", urlconf)
            )
            if path_valid or path_needs_slash:
                script_prefix = get_script_prefix()
                url_path = request.get_full_path_info(
                    force_append_slash=path_needs_slash
                )
                if language_from_path:
                    url_path = url_path.removeprefix(
                        escape_uri_path(f"/{path_language}")
                    )
                language_url = escape_leading_slashes(
                    f"{script_prefix.rstrip('/')}{prefix}{url_path}"
                )
                redirect = self.response_redirect_class(language_url)
                if not language_from_path:
                    patch_vary_headers(redirect, ("Accept-Language", "Cookie"))
                return redirect

        if not (i18n_patterns_used and language_from_path):
            patch_vary_headers(response, ("Accept-Language",))
        response.headers.setdefault("Content-Language", language)
        return response
