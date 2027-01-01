"""Headless end-to-end regression test for the built static site."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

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
    expect(page.locator("#feedback")).to_contain_text("編集中のコピー")
    page.get_by_text("Reading: 25", exact=True).click()
    page.locator("#replace").fill("測定記録\n300 mV")
    page.locator("#update").click()
    expect(page.locator("#reading button")).to_have_count(4)
    expect(page.locator("#reading")).to_contain_text("300 mV")
    page.locator("#undo").click()
    expect(page.locator("#reading")).to_contain_text("Reading: 25")
    page.goto(url + "/assets/lab.html")
    expect(page.locator("#status")).to_contain_text("3 Windows", timeout=15000)
    canvas = page.locator("canvas").first
    expect(canvas).to_be_visible()
    initial = canvas.evaluate("el=>el.toDataURL()")
    cell = page.locator("table tr").nth(2).locator("td").nth(1)
    y = float(cell.inner_text())
    page.get_by_role("button", name="Gain +1").click()
    expect(page.locator("#output")).to_contain_text("Gain 3")
    assert abs(float(cell.inner_text()) / y - 1.5) < 0.0001
    assert initial != canvas.evaluate("el=>el.toDataURL()")
    page.get_by_role("button", name="Reset", exact=True).click()
    expect(page.locator("#output")).to_contain_text("Gain 3 Gain 2")
    page.locator("#example").select_option("session.pxp")
    expect(page.locator(".sheet canvas")).to_be_visible()
    expect(page.locator(".sheet table")).to_contain_text("-3")
    page.locator("#command").fill("Print signal[2][1]")
    page.locator("#command").press("Enter")
    expect(page.locator("#output")).to_contain_text("-3")
    with page.expect_download() as restored:
        page.locator("#files a").first.click()
    assert restored.value.path().read_bytes()[:2] == bytes([5, 0])
    page.locator("#input").set_input_files(root / "docs/samples/check.ipf")
    expect(page.locator("#name")).to_have_text("check.ipf")
    expect(page.locator("#files a")).to_have_count(0)
    expect(page.locator("#desk article")).to_have_count(0)
    page.locator("#entry").fill("ShikigorCheck(current)")
    page.locator("#waveInput").set_input_files(root / "docs/samples/current.ibw")
    expect(page.locator("#output")).to_contain_text("shikigor sample OK")
    page.goto(url + "/samples/workspace.html")
    expect(page.locator("#status")).to_contain_text("3 Windows", timeout=15000)
    page.context.set_offline(True)
    page.get_by_role("button", name="Gain +1").click()
    expect(page.locator("#output")).to_contain_text("Gain 3")
    assert not errors, errors
    browser.close()
server.shutdown()
