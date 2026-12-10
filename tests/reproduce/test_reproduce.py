from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Generator, override

import pytest
from playwright.async_api import Page

statuses = [
    *range(100, 104),
    199,
    *range(201, 209),
    226,
    299,
    *range(300, 309),
    399,
    *range(400, 408),
    *range(408, 419),
    *range(421, 427),
    428,
    429,
    431,
    451,
    499,
    *range(500, 512),
    599,
    600,
    999,
]


@pytest.fixture(scope="session")
def web_server() -> Generator[str]:
    """Launches an HTTP server that returns HTTP status `xxx` on path `/xxx`."""

    class CustomHttpHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                status = int(self.path[1:])
            except ValueError:
                return

            self.send_response(status)
            self.end_headers()

        @override
        def log_message(self, format: str, *args: Any):
            """Outputs nothing."""

    server = ThreadingHTTPServer(("localhost", 0), CustomHttpHandler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        address = f"http://localhost:{server.server_port}"
        yield address
    finally:
        server.shutdown()
        thread.join()


@pytest.mark.asyncio(loop_scope="session")
@pytest.mark.parametrize("status_code", statuses)
async def test_reproduce(status_code: int, page: Page, web_server: str):
    await page.goto(f"{web_server}/{status_code}", wait_until="load", timeout=5000)
