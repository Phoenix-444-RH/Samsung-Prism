"""Browser-level synthetic end-to-end check. No real Gemini calls or secrets."""
import os
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:10000"
TOKEN = "browser-ci-only-" + "z"*40

def main():
    env = dict(os.environ, PRISM_DEMO_TOKEN=TOKEN, PORT="10000", PRISM_GEMINI_ENABLED="false")
    env.pop("GEMINI_API_KEY", None)
    server = subprocess.Popen([sys.executable,"-m","prism_memory.render_host"],env=env)
    try:
        for _ in range(120):
            if server.poll() is not None:
                raise RuntimeError("Server stopped")
            try:
                with urllib.request.urlopen(BASE+"/healthz",timeout=2) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
            page = browser.new_page(viewport={"width":1280,"height":900})
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            page.goto(BASE+"/demo")
            page.get_by_label("Owner access token").fill(TOKEN)
            page.get_by_role("button",name="Connect",exact=True).click()
            expect(page.get_by_text("Authenticated · ephemeral storage")).to_be_visible(timeout=15000)
            expect(page.get_by_role("button",name="Test Gemini connection")).to_be_disabled()
            page.get_by_label("Where · Place").fill("library")
            page.get_by_label("What · Activity").fill("study")
            page.get_by_label("Predicate",exact=True).fill("browser_test_preference")
            page.get_by_label("Value (JSON)",exact=True).fill('"quiet"')
            expect(page.get_by_label("Question / retrieval query")).to_have_value("")
            page.get_by_label("I consent to storing this synthetic observation.").check()
            page.get_by_role("button",name="Validate snapshot").click()
            expect(page.get_by_text("Snapshot validated; no memory written.")).to_be_visible()
            page.get_by_role("button",name="Commit & reason").click()
            expect(page.get_by_text("Saved and retrieved through the actual memory API.")).to_be_visible(timeout=15000)
            expect(page.get_by_text("Review state: review_candidates")).to_be_visible()
            expect(page.get_by_text("Memories supported by this snapshot")).to_be_visible()
            expect(page.get_by_role("heading",name="browser_test_preference: quiet")).to_have_count(2)
            expect(page.get_by_role("heading",name="decline_meeting_calls: yes")).to_have_count(0)
            page.get_by_role("button",name="Why? / evidence").first.click()
            expect(page.locator("pre").filter(has_text="source_event_ids").first).to_be_visible()
            # Import a genuinely different snapshot. No meeting defaults or stale custom query may survive.
            import json
            snapshot={"event_id":"browser-commute","recording_id":"browser-commute","activity":"commuting","place":"station",
                      "media_start_s":0,"duration_s":30,"quality":0.95,"claims":[{"predicate":"commutes_by_train","value":"yes","memory_type":"behavioural","source_class":"user_action"}]}
            page.get_by_label("Question / retrieval query").fill("decline_meeting_calls")
            page.get_by_label("Import JSON snapshot").set_input_files({"name":"commute.json","mimeType":"application/json","buffer":json.dumps(snapshot).encode()})
            expect(page.get_by_label("Question / retrieval query")).to_have_value("")
            expect(page.get_by_label("Where · Place")).to_have_value("station")
            expect(page.get_by_label("Predicate",exact=True)).to_have_value("commutes_by_train")
            page.get_by_label("I consent to storing this synthetic observation.").check()
            page.get_by_role("button",name="Commit & reason").click()
            expect(page.get_by_text("Saved and retrieved through the actual memory API.")).to_be_visible(timeout=15000)
            expect(page.get_by_role("heading",name="commutes_by_train: yes")).to_have_count(2)
            expect(page.get_by_role("heading",name="decline_meeting_calls: yes")).to_have_count(0)
            expect(page.get_by_role("heading",name="browser_test_preference: quiet")).to_have_count(0)
            page.get_by_role("button",name="Memory explorer",exact=True).click()
            page.get_by_label("Filter memories").fill("browser_test_preference")
            expect(page.get_by_role("heading",name="browser_test_preference",exact=False).first).to_be_visible(timeout=15000)
            page.get_by_role("button",name="User statements",exact=True).click()
            page.get_by_label("I consent to storing this synthetic statement.").check()
            page.get_by_role("button",name="Save reviewed statement").click()
            expect(page.get_by_text("Statement stored; open Memory explorer to inspect it.")).to_be_visible()
            page.get_by_role("button",name="Reasoning & retrieval",exact=True).click()
            page.get_by_label("Question",exact=True).fill("morning_drink tea")
            page.get_by_label("Situation context (editable JSON)").fill("{}")
            page.get_by_role("button",name="Run retrieval and reasoning").click()
            expect(page.get_by_text("Reasoning completed.")).to_be_visible(timeout=15000)
            expect(page.get_by_text("Review state: provide_context")).to_be_visible()
            page.get_by_role("button",name="Disconnect").click()
            expect(page.get_by_role("heading",name="Connect to begin")).to_be_visible()
            assert not errors,errors
            browser.close()
        print("Browser E2E passed: authenticate, edit, validate, ingest, inspect evidence, statement, reasoning, disconnect.")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

if __name__ == "__main__":
    main()
