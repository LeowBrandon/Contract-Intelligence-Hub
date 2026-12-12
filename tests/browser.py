"""Run against an isolated local server. Use --capture to regenerate the gallery."""

import os, sys, shutil, subprocess, time, tempfile, socket
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import urllib.request


def exercise(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        tab = browser.new_page(viewport={"width": 1440, "height": 1024})
        tab.set_default_timeout(4500)
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))

        def snap(name):
            tab.evaluate("document.fonts.ready")
            assert tab.evaluate("document.body.scrollWidth<=innerWidth"), name
            if "--capture" in sys.argv:
                tab.screenshot(path=f"docs/screenshots/{name}.png", full_page=True)

        def click(s):
            tab.get_by_text(s, exact=True).first.click()

        tab.goto(url, wait_until="networkidle")
        expect(tab.get_by_text("Total agreements")).to_be_visible()
        snap("overview")
        tab.set_viewport_size(dict(width=390, height=844))
        snap("mobile")
        tab.get_by_label("Open navigation").click()
        click("Agreements")
        tab.get_by_label("Filter register").fill("Stripe")
        expect(tab.locator("tbody tr")).to_have_count(2)
        tab.set_viewport_size(dict(width=1440, height=1024))
        click("AI agent")
        click("What liability cap was agreed with Linear?")
        expect(tab.locator(".response .answer")).to_contain_text("MYR 24,000")
        snap("assistant")
        tab.set_viewport_size(dict(width=390, height=844))
        snap("mobile-agent")
        tab.set_viewport_size(dict(width=1440, height=1024))
        tab.locator(".result").first.click()
        expect(tab.locator("mark")).to_contain_text("24,000")
        snap("review")
        click("Clauses")
        tab.get_by_label("Compare precedent").select_option(index=1)
        expect(tab.locator(".contents .hint").first).to_be_visible()
        tab.get_by_label("Version", exact=True).select_option("1")
        expect(tab.locator(".paper")).to_contain_text("12,000")
        click("Back")
        expect(tab.locator(".response .answer")).to_contain_text("24,000")
        click("Confirm task")
        expect(tab.get_by_text("Saved to Review queue")).to_be_visible()
        tab.get_by_role("button", name="Review queue").click()
        expect(tab.locator(".task-list")).to_contain_text("Verify the cited provision")
        click("Complete")
        click("AI agent")
        click("Compare versions")
        expect(tab.locator(".response")).to_contain_text("12,000")
        snap("comparison")
        click("Evaluation")
        expect(tab.get_by_text("Retrieval quality")).to_be_visible()
        snap("evaluation")
        click("Challenge · first run")
        expect(tab.get_by_text("What is the monthly rent amount?")).to_be_visible()
        click("Playbook")
        click("Revise positions")
        tab.get_by_label("Approval evidence").fill("Fictional test evidence")
        click("Approve playbook v1")
        expect(tab.get_by_text("Approved v1", exact=False).first).to_be_visible()
        click("Overview")
        click("New agreement")
        tab.get_by_label("Choose file").set_input_files(
            dict(
                name="new.txt",
                mimeType="text/plain",
                buffer=b"Title: Pilot\nCounterparty: Pilot Test\nOwner: Mei Tan\nLiability is uncapped.",
            )
        )
        expect(tab.get_by_label("Counterparty")).to_have_value("Pilot Test")
        tab.get_by_role("button", name="Register agreement").click()
        expect(tab.locator("h2").first).to_have_text("Pilot")
        click("Workflow")
        for status in ["Under Review", "Approved"]:
            tab.get_by_label("Decision").select_option("status:" + status)
            tab.get_by_label("Evidence").fill(
                "Recorded decision in isolated browser test"
            )
            click("Record decision")
            expect(tab.locator(".badge")).to_have_text(status)
        click("Draft agreement")
        tab.get_by_label("Agreement title").fill("Project Dawn")
        tab.get_by_label("Counterparty").fill("Dawn")
        tab.get_by_label("Business owner").fill("Mei Tan")
        tab.get_by_label("Scope of work").fill("Monthly reporting")
        click("Generate draft")
        expect(tab.locator(".paper")).to_contain_text("Monthly reporting")
        with tab.expect_download() as dl:
            click("Original v1")
        assert b"DRAFT FOR REVIEW" in dl.value.path().read_bytes()
        tab.get_by_label("Account", exact=True).first.click()
        click("Sign out / Switch role")
        tab.get_by_role("combobox", name="Account").select_option("admin")
        click("Sign in")
        expect(tab.locator("h1")).to_have_text("System activity")
        assert not errors, errors
        browser.close()
        print("Browser workflows passed")


if __name__ == "__main__":
    assert Path("dist/index.html").is_file(), "Run npm run build first"
    with tempfile.TemporaryDirectory() as temp:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "api.main:app",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            env=dict(
                os.environ,
                CIH_DB=temp + "/demo.db",
                CIH_DEMO="1",
                CIH_EMPTY="",
                CIH_SCAN="",
                CIH_PASSWORDS="{}",
                CIH_OLLAMA_MODEL="",
            ),
        )
        try:
            for _ in range(200):
                try:
                    with urllib.request.urlopen(url + "/api/session", timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            exercise(url)
        finally:
            server.terminate()
            server.wait()
