from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Generator, override

import pytest
from playwright.sync_api import Browser, sync_playwright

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


@pytest.fixture(scope="session")
def browser(request) -> Generator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright[request.param[0]].launch(channel=request.param[1])
        try:
            yield browser
        finally:
            browser.close()


@pytest.mark.parametrize(
    "browser",
    [
        pytest.param(["firefox", None], id="(browser=firefox)-(channel=none)"),
        pytest.param(["chromium", None], id="(browser=chromium)-(channel=none)"),
        pytest.param(["chromium", "chromium"], id="(browser=chromium)-(channel=chromium)"),
    ],
    indirect=True,
)
@pytest.mark.parametrize("status_code", [pytest.param(it, id=f"(status={it})") for it in statuses])
def test_reproduce(browser: Browser, status_code: int, web_server: str):
    page = browser.new_page()
    try:
        page.goto(f"{web_server}/{status_code}", wait_until="load", timeout=5000)
    finally:
        page.close()
