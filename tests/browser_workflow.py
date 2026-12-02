"""Run against the locally started station with an authorized JPEG/PNG.

Optional browser verification dependency: Playwright with Chromium installed.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--station", default="http://127.0.0.1:5173")
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(accept_downloads=True)
        page.add_init_script("window.print = () => { window.printInvocations = (window.printInvocations ?? 0) + 1 }")
        submissions = []
        page.on("request", lambda request: submissions.append(request.url)
                if request.method == "POST" and request.url.endswith("/api/inspections/process") else None)
        page.goto(f"{args.station}/live")
        expect(page.get_by_role("heading", name="Live Inspection")).to_be_visible()
        upload = page.locator('input[type="file"]')
        upload.set_input_files(args.image)
        # Wait for the original to decode before comparing it with the overlay.
        expect(page.get_by_role("img", name="Wire harness test image:", exact=False)).to_be_visible()
        with page.expect_response(lambda response: response.url.endswith("/api/inspections/process"), timeout=30000) as response:
            page.get_by_role("button", name="Start inspection").click()
        assert response.value.ok
        evidence = response.value.json()
        assert evidence["source_sha256"] == hashlib.sha256(args.image.read_bytes()).hexdigest()
        assert evidence["summary"]["overall_status"] == "NOT_EVALUATED"
        assert evidence["calibration_status"] == "UNAVAILABLE"
        assert not evidence["summary"]["detections"]
        expect(page.get_by_text("NOT EVALUATED", exact=True).first).to_be_visible()
        image = page.get_by_role("img", name="Wire harness test image:", exact=False)
        expect(image).to_have_attribute("src", evidence["annotated_image"])
        page.get_by_role("button", name="Show original").click()
        assert image.get_attribute("src").startswith("blob:")
        page.get_by_role("button", name="Show annotation").click()

        page.locator('a[href="/reports"]').click()
        inspection_id = evidence["summary"]["inspection_id"]
        expect(page.get_by_text(inspection_id, exact=True)).to_be_visible()
        for name, suffix in (("Export CSV", ".csv"), ("Export JSON", ".json"), ("Export PNG", "-annotated.png")):
            with page.expect_download() as download:
                page.get_by_role("button", name=name).click()
            assert download.value.suggested_filename == inspection_id + suffix
            contents = Path(download.value.path()).read_bytes()
            if suffix == ".json":
                assert json.loads(contents) == evidence
            elif suffix == ".csv":
                rows = list(csv.DictReader(io.StringIO(contents.decode("utf-8-sig"))))
                assert rows[0]["record_id"] == inspection_id
                assert next(row for row in rows if row["record_id"] == "M-CENTRELINE")["unit"] == "px"
            else:
                assert hashlib.sha256(contents).digest() == hashlib.sha256(
                    base64.b64decode(evidence["annotated_image"].split(",", 1)[1])
                ).digest()
        page.get_by_role("button", name="Print / Save PDF").click()
        assert page.evaluate("window.printInvocations") == 1
        assert page.pdf().startswith(b"%PDF-")
        assert len(submissions) == 1

        page.locator('a[href="/live"]').click()
        upload.set_input_files(args.image)
        page.route("**/api/inspections/process", lambda route: route.abort("failed"))
        page.get_by_role("button", name="Start inspection").click()
        expect(page.get_by_role("alert").filter(has_text="inspection server is unavailable")).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("button", name="Upload test image")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(f"{args.station}/reports")
        expect(page.get_by_text("NO REPORT AVAILABLE")).to_be_visible()
        browser.close()


if __name__ == "__main__":
    main()
