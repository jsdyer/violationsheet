"""Exercise Violation Sheet at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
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
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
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
                # These zeros represent the Halifax break in coverage.
                page.locator("#view-trend").click()
                assert page.locator("#area-name").evaluate("node=>document.activeElement===node")
                cursor = page.locator("#cursor")
                cursor.press("Home")
                assert page.locator("#cursor-year").inner_text() == "1998"
                assert page.locator("#earlier").is_disabled()
                for _ in range(9):
                    cursor.press("ArrowRight")
                assert page.locator("#cursor-year").inner_text() == "2007"
                assert page.locator("#cursor-count").inner_text() == "0"
                page.locator("#later").click()
                assert page.locator("#cursor-count").inner_text() == "17,734"
                assert page.locator("#cursor-rate").inner_text() == "4,547.47"
                page.locator("#see-row").click()
                row = page.locator("#rows tr[aria-current=true]")
                assert row.locator("td").first.inner_text() == "2008"
                assert row.evaluate("tr=>document.activeElement===tr")
                assert page.locator("#table-caption a").get_attribute("href").endswith("3510017801")
                assert "year=2008" in page.locator("#permalink").get_attribute("href")
                url = page.url
                page.reload()
                page.wait_for_selector('#coverage a[href*="service=78"]')
                assert page.url==url
                assert page.locator("#cursor-year").inner_text() == "2008"
                page.locator("#earlier").click()
                page.locator("#across").click()
                assert page.locator("#year").input_value() == "2007"
                assert page.locator("#national-offence").input_value() == "64"
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.select_option("#year","2005")
                page.select_option("#national-offence","69")
                page.locator("#ranking a").filter(has_text="Nunavut").click()
                page.wait_for_function("document.querySelector('#legend').textContent.includes('Nunavut total')")
                assert page.locator("#chart path").count()==1
                assert page.locator("#offence").input_value()=="69"
                assert page.locator("#cursor-year").inner_text() == "2005"
                assert page.locator("#regional-cell").is_hidden()
                page.locator("#chart svg").click(position={"x": 58, "y": 70})
                assert page.locator("#cursor-year").inner_text() == "1998"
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
                page.goto(base+"metros/#one=19&two=1&offence=69&edition=0&end=2025")
                page.wait_for_selector('#stats strong')
                assert page.locator("#stats strong").first.inner_text()=="237.95"
                assert "83,652" in page.locator("#stats").inner_text()
                assert page.locator("#rows tr").count()==10
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.click("#back")
                assert page.locator("#stats strong").first.inner_text()=="324.74"
                page.select_option("#one","6")
                page.select_option("#offence","79")
                assert "Halifax began" in page.locator("#coverage").inner_text()
                page.reload()
                page.wait_for_selector("#stats strong")
                assert "2024" in page.locator("#selected").inner_text()
                with page.expect_download() as captured:
                    page.click("#csv")
                assert "2143" in captured.value.path().read_text()
                page.select_option("#one","52")
                page.select_option("#end","2020")
                assert page.locator("#stats strong").first.inner_text()=="—"
                for w in [390,1280]:
                    page.set_viewport_size({"width":w,"height":1050})
                    page.goto(base+"metros/#one=19&two=1&offence=69&edition=0&end=2025")
                    page.reload()
                    page.wait_for_selector("#stats strong")
                    page.evaluate("scrollTo(0,0)")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.screenshot(path=str(screenshots / f"metros{w}.png"))
                page.locator("#local a").first.click()
                page.wait_for_function("location.hash.includes('service=200')")
                page.set_viewport_size({"width":320,"height":844})
                page.goto(base+"?compare=AB.64.2000.2025#counts")
                page.wait_for_selector("#count-tools")
                assert "More incidents, lower rate" in page.inner_text("#count-title")
                assert page.locator("#count-grid b").all_text_contents()==["175,103","221,298","5,827.17","4,400.13"]
                assert page.locator("#count-grid strong").all_text_contents()==["+26.4%","−24.5%"]
                assert page.locator("#count-grid").bounding_box()["y"] < 430
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.click("#next-counts")
                assert page.input_value("#count-area")=="BC"
                assert "7,844" in page.inner_text("#count-grid")
                page.select_option("#start-year","2005")
                page.select_option("#count-area","ON")
                page.goto(base+page.get_attribute("#pair-link","href"))
                page.reload()
                page.wait_for_selector("#count-tools")
                assert page.input_value("#start-year")=="2005"
                assert page.input_value("#count-kind")=="69"
                page.locator("#count-grid a").first.click()
                page.wait_for_function("document.querySelector('#cursor-year').textContent==='2005' && document.querySelector('#region').value==='ON'")
                page.goto(base+"areas/ab/")
                page.fill("#area-filter","edmont")
                assert "Edmonton" in page.locator(".chips a").first.inner_text()
                page.fill("#area-filter","no such place indeed")
                assert "No matches" in page.inner_text("#area-matches")
                page.goto(base+"?compare=unknown.64.2000.2025")
                page.wait_for_selector("#count-tools")
                assert page.input_value("#count-area")=="AB"
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, a service beyond the shortcuts, safe text and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
