import asyncio
import logging
import subprocess
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import DEVNULL
from threading import Thread
from typing import Any, override

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

enable_proxy = "proxy" in sys.argv
browser_type = "firefox" if "firefox" in sys.argv else "chromium"
proxy_port = 8080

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


@asynccontextmanager
async def serve_web() -> AsyncGenerator[str]:
    """Launches an HTTP server that returns HTTP status `xxx` on path `/xxx`."""

    class CustomHttpHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                status = int(self.path[1:])
            except ValueError:
                logger.debug(f"[server] Ignoring request on path '{self.path}'.")
                return

            logger.debug(f"[server] Sending status {status}.")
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
        logger.info(f"[server] Launched at '{address}'.")
        yield address
    finally:
        server.shutdown()
        thread.join()


@asynccontextmanager
async def serve_proxy() -> AsyncGenerator[str]:
    ready = Path("mitm.ready")
    ready.unlink(missing_ok=True)

    process = subprocess.Popen(
        ["mitmdump", "-p", str(proxy_port), "--set", "scripts=./log_status.py"],
        stdout=DEVNULL,
        stderr=DEVNULL,
    )
    while not ready.exists():
        await asyncio.sleep(0.1)
        if process.poll() is not None:
            raise RuntimeError("MitmProxy crashed during startup.")

    try:
        address = f"http://localhost:{proxy_port}"
        logger.info(f"[proxy] Launched at '{address}'.")
        yield address
    finally:
        process.terminate()
        ready.unlink(missing_ok=True)


async def main():
    async with (
        serve_proxy() if enable_proxy else nullcontext() as proxy_address,
        serve_web() as web_address,
        async_playwright() as playwright,
    ):
        settings = {"proxy": {"server": proxy_address}} if enable_proxy else {}
        browser = await playwright[browser_type].launch(**settings)
        try:
            page = await browser.new_page()
            for status in statuses:
                try:
                    logger.debug(f"[client] Visiting page '/{status}'.")
                    response = await page.goto(f"{web_address}/{status}", wait_until="load", timeout=5000)
                    if response is not None:
                        logger.debug(f"[Client] Received status {response.status}.")
                except PlaywrightError as error:
                    logger.error(
                        f"[client] While visiting '/{status}' got Playwright exception: '"
                        f"{error.message.partition("\n")[0]}'.",
                    )
                await asyncio.sleep(0.1)
        finally:
            await browser.close()


if __name__ == "__main__":
    logger.addHandler(logging.StreamHandler(sys.stdout))
    logger.setLevel(logging.INFO)
    asyncio.run(main())
