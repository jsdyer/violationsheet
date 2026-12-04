"""Exercise Violation Sheet at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "violationsheet")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                base = f"http://127.0.0.1:{server.server_port}/violationsheet/"
                page.goto(base)
                page.wait_for_function("() => /per 100,000|not published/i.test(document.querySelector('#finding').textContent)")
                page.locator("#service").fill("Kitimat")
                page.locator("#options button").first.click()
                page.wait_for_function("() => document.querySelector('#finding').textContent.includes('Kitimat')")
                page.locator("#service").fill('<img src=x onerror="alert(1)">')
                html = page.locator("#finding").inner_html()
                assert "<img" not in html
                assert page.locator("img").count() == 0
                page.locator("#service").fill("Langley")
                assert page.locator("#result").is_hidden()
                page.locator("#options button").filter(has_text="Township").click()
                assert "service=54" in page.url
                assert page.locator("#chart path").count()==2
                assert page.locator("#ranking a").count()==13
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 320, "height": 844})
                page.get_by_role("link",name="Halifax property crime").click()
                page.wait_for_selector('#coverage a[href*="service=78"]')
                assert "2007" in page.locator("#coverage").inner_text()
                assert "Nova Scotia" in page.locator("#regional").text_content()
                assert page.locator("#source a").get_attribute("href").endswith("3510017801")
                assert page.locator("#rows tr").count()>=28
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                url = page.url
                page.reload()
                page.wait_for_selector('#coverage a[href*="service=78"]')
                assert page.url==url
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.select_option("#year","2005")
                page.select_option("#national-offence","69")
                page.locator("#ranking a").filter(has_text="Nunavut").click()
                page.wait_for_function("document.querySelector('#legend').textContent.includes('Nunavut total')")
                assert page.locator("#chart path").count()==1
                assert page.locator("#offence").input_value()=="69"
                for code in page.locator("#region option").evaluate_all("opts=>opts.map(o=>o.value)"):
                    page.select_option("#region",code)
                    page.wait_for_function("code=>location.hash.includes('region='+code) && !document.querySelector('#result').hidden",arg=code)
                    assert page.locator("#source a").count()==1
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.select_option("#region","QC")
                page.wait_for_function("location.hash.includes('region=QC')")
                page.fill("#service","Montreal")
                assert "Montréal" in page.locator("#options").inner_text()
                plain = browser.new_page(java_script_enabled=False,viewport={"width":320,"height":720})
                plain.goto(base+"areas/ns/")
                assert plain.locator('a[href*="service=94&offence=64"]').count()==1
                assert plain.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, a service beyond the shortcuts, safe text and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
