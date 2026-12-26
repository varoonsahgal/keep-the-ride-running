"""Every way a tool call can go wrong. The names matter: Lab 4 sorts them."""


class ToolError(Exception):
    kind = "error"

    def __init__(self, message="", **info):
        super().__init__(message or self.kind)
        self.info = info


class Timeout(ToolError):
    """No answer in time. The other side may or may not have done the work."""
    kind = "timeout"


class RateLimited(ToolError):
    """429: too many calls. info['retry_after'] says how long to wait."""
    kind = "rate_limited"


class Unavailable(ToolError):
    """503: refused at the door. Nothing was done."""
    kind = "unavailable"


class BadCredential(ToolError):
    """401: our key is wrong or expired."""
    kind = "bad_credential"


class InvalidRequest(ToolError):
    """422: the request itself is wrong."""
    kind = "invalid_request"


class CircuitOpen(ToolError):
    """We chose not to call. Raised by our own breaker, not by the provider."""
    kind = "circuit_open"


class Denied(ToolError):
    """Our own rules said no."""
    kind = "denied"
