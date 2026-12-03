import json
import queue
import time
from django.http import StreamingHttpResponse, HttpResponseForbidden
from django.views.decorators.http import require_GET
from .notify_broker import subscribe, unsubscribe


def _sse_pack(event: str, data: dict) -> str:
    # SSE wire format: each line terminated by \n, event separated by \n\n
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@require_GET
def notify_stream(request):
    user = request.user
    if not user.is_authenticated:
        return HttpResponseForbidden("Authentication required")

    user_id = user.id

    def event_stream():
        q = subscribe(user_id)
        try:
            # Handshake so the browser knows the channel is live
            yield _sse_pack("connected", {"user_id": user_id})
            # Heartbeat every 25s keeps proxies from killing idle connections
            last_beat = time.monotonic()
            while True:
                try:
                    payload = q.get(timeout=1.0)
                    yield _sse_pack(payload.get("event", "message"), payload)
                except queue.Empty:
                    now = time.monotonic()
                    if now - last_beat >= 25:
                        last_beat = now
                        yield ": heartbeat\n\n"   # comment line = keepalive
        finally:
            unsubscribe(user_id, q)

    resp = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"   # disable nginx buffering
    return resp