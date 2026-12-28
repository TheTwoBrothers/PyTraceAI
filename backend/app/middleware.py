from starlette.responses import JSONResponse


class MaxBodySizeMiddleware:

    def __init__(self, app, max_bytes=1024 * 1024):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        body = bytearray()

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            if message["type"] != "http.request":
                continue

            body.extend(message.get("body", b""))

            if len(body) > self.max_bytes:
                response = JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Request body exceeds the 1 MB limit."
                    }
                )

                await response(scope, receive, send)
                return

            if not message.get("more_body", False):
                break

        replayed = False

        async def replay_receive():
            nonlocal replayed

            if not replayed:
                replayed = True

                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False
                }

            return await receive()

        await self.app(scope, replay_receive, send)