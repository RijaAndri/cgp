"""Local static server + Playwright helpers for browser checks and screenshots."""
import functools
import http.server
import socket
import threading
from contextlib import contextmanager

from tests.site import ROOT


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve():
    """Serve the repository root on a free localhost port; yields the base URL."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


def screenshots(pages, out_dir, widths=(1440, 375)):
    """Full-page PNGs of each page at each width into out_dir; returns the file paths."""
    from playwright.sync_api import sync_playwright

    paths = []
    with serve() as base, sync_playwright() as p:
        browser = p.chromium.launch()
        for width in widths:
            page = browser.new_page(viewport={"width": width, "height": 900})
            for name in pages:
                page.goto(f"{base}/{name}", wait_until="networkidle")
                page.evaluate("document.querySelectorAll('[data-reveal]').forEach(e => e.classList.add('is-visible'))")
                page.wait_for_timeout(700)
                target = f"{out_dir}/{name.replace('.html', '')}-{width}.png"
                page.screenshot(path=target, full_page=True)
                paths.append(target)
            page.close()
        browser.close()
    return paths
