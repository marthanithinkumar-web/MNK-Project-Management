from urllib.request import HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    """Reject redirects so bearer credentials stay on the original host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
