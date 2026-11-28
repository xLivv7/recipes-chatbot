import json

from core.tool_call_validation import _unique_object


MAX_BODY_BYTES = 8192


class InvalidRequest(ValueError):
    """A rejected request with a public error code."""


async def read_json(request, *, max_bytes=MAX_BODY_BYTES):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise InvalidRequest("unsupported_media_type")

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > max_bytes:
            raise InvalidRequest("body_too_large")
        body.extend(chunk)
    try:
        return json.loads(body.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as exc:
        raise InvalidRequest("invalid_request") from exc
