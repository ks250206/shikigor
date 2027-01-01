"""Headless end-to-end regression test for the built static site."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root / "site"))
)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url + "/viewer/")
    expect(page.locator("#vname")).to_contain_text("transient")
    expect(page.locator("#value")).to_contain_text("最大")
    page.locator("#vlist button").nth(2).click()
    expect(page.locator("#summary")).to_contain_text("48 × 40 × 6")
    page.locator("#mode").select_option("surface")
    page.locator("#layer").press("ArrowRight")
    expect(page.locator("#ln")).to_have_text("1")
    page.locator("#angle").press("ArrowRight")
    page.locator("#vfile").set_input_files(root / "docs/samples/run.pxp")
    expect(page.locator("#summary")).to_contain_text("3 × 2")
    with page.expect_download() as raw:
        page.locator("#raw").click()
    binary = (root / "docs/samples/current.ibw").read_bytes()
    assert raw.value.path().read_bytes() == binary
    page.goto(url + "/convert/")
    page.locator("#converter button").first.click()
    expect(page.locator("#converter output")).to_contain_text("変換しました")
    expect(page.locator("#converter a")).to_be_visible()
    with page.expect_download() as out:
        page.locator("#converter a").click()
    assert out.value.path().read_bytes() == binary
    page.locator("#source").set_input_files(root / "docs/samples/current.ibw")
    expect(page.locator("#converter a")).to_contain_text("wave.itx")
    page.goto(url + "/notebook/")
    expect(page.locator("#feedback")).to_contain_text("7 段落")
    page.locator("#heads").check()
    expect(page.locator("#reading button")).to_have_count(2)
    page.locator("#heads").uncheck()
    page.locator("#query").fill("測定")
    expect(page.locator("#reading button")).to_have_count(1)
    page.locator("#query").fill("")
    page.locator("#bookfile").set_input_files(root / "docs/samples/log.ifn")
    page.get_by_text("Reading: 12", exact=True).click()
    page.locator("#replace").fill("Reading: 25")
    page.locator("#update").click()
    with page.expect_download() as edited:
        page.locator("#exportBook").click()
    assert edited.value.path().read_bytes() == (
        root / "docs/samples/log.ifn"
    ).read_bytes().replace(b"Reading: 12", b"Reading: 25")
    assert not errors, errors
    browser.close()
server.shutdown()
