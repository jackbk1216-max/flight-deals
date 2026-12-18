"""테스트용 가짜 HTTP 세션."""


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status
        self.url = None
        self.params = None

    def get(self, url, params=None, timeout=None):
        self.url, self.params = url, dict(params or {})
        return FakeResponse(self.payload, self.status)
