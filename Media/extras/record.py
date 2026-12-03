"""Record the scenes of the promo video on the real site, running locally.

    Media/extras/.venv/Scripts/python.exe Media/extras/record.py [--fake-llm]

Starts a PostgreSQL container, the backend and the frontend of its own (see
stack.py), seeds the fictional demo set (seed.py), plays the storyboard in a
headless Chromium and writes, per scene, the frames and a log to
Media/extras/work/recording/. assemble.py turns those into Media/promo.mp4.

--fake-llm uses the repo's testing.FakeLLM instead of the school's AI (for
when the endpoint can't be reached); the suggestion text is then a stand-in.
"""

import json
import subprocess
import sys
import time
from collections.abc import Callable

import seed
import stack
from playwright.sync_api import Page, sync_playwright
from recorder import BROWSER_ARGS, VIEWPORT, Recorder

RECORDING = stack.WORK / "recording"
UPLOAD = stack.WORK / "upload"
PHOTOS = stack.MEDIA / "photos"

UPDATE_TEXT = (
    "We wired the moisture sensor and the fan to the Arduino. "
    "The fan now starts by itself when it gets too warm!"
)
GOOD_PHOTOS = ["sensor-wiring.jpg", "fan-test.jpg", "tomato-plants.jpg"]


def menu(page: Page, label: str):
    return page.locator(".q-drawer").get_by_text(label, exact=True)


def log_in(page: Page, email: str) -> None:
    page.goto(stack.FRONTEND_URL + "/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(stack.PASSWORD)
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(lambda url: "/login" not in url)
    page.wait_for_timeout(1200)


def scene(page: Page, name: str) -> Recorder:
    return Recorder(page, RECORDING / name)


def create_project(page: Page) -> int:
    """The Teacher creates a Project and adds a Member."""
    rec = scene(page, "1-project")
    rec.start()
    rec.caption("A Teacher creates a new Project")
    rec.hold(0.9)
    rec.click(page.get_by_role("button", name="New Project"), after=0.7)
    dialog = page.get_by_role("dialog")
    rec.zoom(dialog, 1.4, dy=40)
    rec.hold(0.4)
    rec.type(dialog.get_by_label("Title"), seed.NEW_PROJECT["title"], delay=45)
    rec.caption("Every Project has a Product Owner and a team size")
    rec.click(dialog.get_by_label("Product Owner"))
    owner = f"{seed.TEACHER['first_name']} {seed.TEACHER['last_name']}"
    rec.click(page.get_by_role("option", name=owner), after=0.4)
    rec.type(dialog.get_by_label("Minimum Team size"), "2")
    page.keyboard.press("Tab")
    rec.hold(0.3)
    page.keyboard.type("4")
    rec.hold(0.7)
    rec.click(dialog.get_by_role("button", name="Create"))
    rec.zoom_out()
    row = page.get_by_role("cell", name=seed.NEW_PROJECT["title"])
    row.wait_for()
    rec.caption("Then the Teacher adds Students as its Members")
    rec.hold(1.2)
    rec.click(row, after=0.1)
    # Cut: the Project's page loading and scrolling down to its Members.
    rec.pause()
    page.wait_for_url("**/projects/*")
    page.get_by_text("Members (0").wait_for()
    project_id = int(page.url.rsplit("/", 1)[1])
    choice = page.get_by_label("Add a Student")
    rec.centre(choice, 380)
    page.wait_for_timeout(500)
    rec.resume()
    rec.hold(0.3)
    rec.zoom(choice, 1.4, dy=110)
    rec.hold(0.5)
    first, last, _ = seed.STUDENTS[0]
    rec.click(choice)
    rec.click(page.get_by_role("option", name=f"{first} {last}").first, after=0.5)
    rec.click(page.get_by_role("button", name="Add Member"), after=0.3)
    page.get_by_text(f"{first} {last} —").wait_for()
    rec.hold(2.2)
    rec.stop()
    return project_id


def planning(page: Page) -> None:
    """The Planning screen: today, then the days ahead."""
    rec = scene(page, "2-planning")
    rec.start()
    rec.caption("Planning shows every Project's deadlines and meetings")
    rec.hold(0.7)
    rec.click(menu(page, "Planning"), after=0.3)
    page.get_by_text("Weekly meetings").wait_for()
    rec.hold(0.9)
    rec.zoom(page.get_by_text("Today", exact=True), 1.35, dy=170)
    rec.move(1010, 330)
    rec.hold(1.8)
    rec.caption("Today comes first, then the days ahead")
    rec.hold(1.0)
    rec.scroll(250, 1.4)
    rec.hold(1.9)
    rec.stop()


def weekly_update(page: Page) -> None:
    """A Student writes the Weekly update and uploads photos; the Quality
    check accepts three and refuses two."""
    rec = scene(page, "3-weekly-update")
    rec.start()
    rec.caption("Every week, a Student writes what the team did")
    rec.hold(0.7)
    editor = page.get_by_label("What did your team do this week?")
    rec.zoom(editor, 1.35, dy=130)
    rec.type(editor, UPDATE_TEXT, delay=8)
    rec.hold(0.4)
    rec.click(page.get_by_role("button", name="Save"), after=0.0)
    # Saving reloads the page, which is blank for a moment: that moment is
    # cut out (the last frame of a pause is the one shown).
    rec.pause()
    page.get_by_text("Nobody has written anything yet.").wait_for(state="detached")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(800)
    rec.resume()
    rec.hold(0.4)
    rec.caption("Then the photos, after the Consent tick")
    consent = page.get_by_role("checkbox")
    rec.zoom(consent, 1.35, dy=60)
    rec.hold(0.4)
    rec.click(consent, after=0.8)
    uploader = page.locator(".q-uploader").first
    with page.expect_file_chooser() as chooser:
        rec.click(uploader.locator(".q-uploader__header .q-btn").first, after=0.9)
    rec.caption("The Quality check measures every photo before it is stored")
    rec.hold(0.4)
    rec.insert("quality")
    # Cut: choosing the files and waiting for the uploads.
    rec.pause()
    chooser.value.set_files([str(PHOTOS / name) for name in GOOD_PHOTOS])
    kept = page.get_by_text("3 of 5 photos")
    kept.wait_for(timeout=60000)
    upload = uploader.locator("input[type=file]")
    upload.set_input_files(str(UPLOAD / "greenhouse-dark.jpg"))
    page.get_by_text("This photo is too dark").wait_for(timeout=60000)
    upload.set_input_files(str(UPLOAD / "led-test-blurry.jpg"))
    refused = page.get_by_text("This photo is blurry")
    refused.wait_for(timeout=60000)
    page.wait_for_timeout(1500)
    rec.centre(kept, 400)
    rec.zoom(kept, 1.35, dy=110)
    rec.resume()
    rec.caption("The three good photos are kept")
    box = kept.bounding_box()
    rec.move(box["x"] + 560, box["y"] + 150)
    rec.hold(2.6)
    rec.caption("For a refused photo, the Student reads why")
    box = refused.bounding_box()
    rec.move(box["x"] + 300, box["y"] + 70)
    rec.hold(3.4)
    rec.stop()


def time_travel(project_id: int) -> None:
    """The one thing not done through the site: the AI writes a week after
    the Upload week closed, so the video moves this Weekly update two weeks
    back in the database. The backend's own job then makes the suggestion."""
    stack.sql(
        "UPDATE weekly_updates SET closes_at = closes_at - interval '14 days' "
        f"WHERE project_id = {project_id}"
    )
    teacher = seed.Api(seed.TEACHER["email"], stack.PASSWORD)
    for _ in range(240):
        # When the AI's answer breaks a rule the backend tries again 20
        # minutes later (3 tries); the recording doesn't wait for that.
        stack.sql(
            "UPDATE post_suggestions SET next_attempt_at = NULL "
            "WHERE state = 'generating' AND next_attempt_at IS NOT NULL"
        )
        found = teacher.call("GET", "/api/post-suggestions")
        states = [s["state"] for s in found if s["project"]["id"] == project_id]
        if states and states[0] != "generating":
            if states[0] != "waiting":
                raise SystemExit(f"The AI made no suggestion ({states[0]}): {found}")
            (stack.WORK / "suggestion.json").write_text(
                json.dumps(found, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            return
        time.sleep(2)
    raise SystemExit("No Post suggestion after 8 minutes.")


def review(page: Page) -> None:
    """The Teacher reviews the AI's Post suggestion and Posts it."""
    rec = scene(page, "4-review")
    rec.start()
    rec.caption("A week later: the school's AI has made a Post suggestion")
    rec.hold(0.8)
    rec.click(menu(page, "Post suggestions"), after=0.3)
    post = page.get_by_role("button", name="Post", exact=True)
    post.wait_for()
    page.wait_for_load_state("networkidle")
    rec.hold(1.9)
    # The whole suggestion fits the window: the camera does the walking.
    title = page.get_by_label("Title (at most 80 characters)")
    middle = title.bounding_box()["x"] + title.bounding_box()["width"] / 2
    rec.caption("It ranked the photos, best first, and says why")
    rec.zoom((middle, 420), 1.4)
    rec.move(middle + 120, 400)
    rec.hold(3.6)
    rec.caption("It wrote the title and the text, in Dutch")
    # A long text makes the page scroll: the buttons come to the same height
    # either way, clear of the subtitle.
    rec.centre(post, 760)
    low = post.bounding_box()["y"]
    rec.zoom((middle, low - 150), 1.4)
    rec.move(middle + 330, low - 180)
    rec.hold(3.0)
    rec.caption("A person always decides: edit, refuse, generate again…")
    rec.move(*rec.point(page.get_by_role("button", name="Refuse", exact=True)))
    rec.hold(1.6)
    rec.move(*rec.point(page.get_by_role("button", name="Generate again")))
    rec.hold(1.7)
    rec.caption("…or Post it")
    rec.click(post, after=1.0)
    rec.click(page.get_by_role("dialog").get_by_role("button", name="Post"), after=0.5)
    page.get_by_text("Scheduled for").first.wait_for()
    rec.zoom_out()
    rec.caption("Posted: it waits for the next Posting time")
    rec.hold(3.8)
    rec.stop()


def chat(page: Page, project_id: int) -> None:
    """The Project's Chat: the Teacher answers the team."""
    page.goto(stack.FRONTEND_URL + f"/chats/{project_id}")
    box = page.get_by_placeholder("Write a message…")
    box.wait_for()
    page.wait_for_timeout(1500)
    rec = scene(page, "5-chat")
    rec.start()
    # The message box is at the very bottom: the subtitle goes to the top.
    rec.caption("Every Project has its own Chat", top=True)
    rec.zoom((960, 700), 1.2)
    rec.hold(0.9)
    rec.type(box, "Great work, team! See you tomorrow.", delay=22)
    page.keyboard.press("Enter")
    rec.move(1250, 420)
    rec.hold(0.5)
    reply = "Thanks! We'll bring the prototype 🌱"
    seed.chat("Jonas", "Maes", project_id, reply)
    # The page asks for new messages every two seconds: only once the reply
    # is on screen does its time to be read start.
    page.get_by_text(reply).wait_for()
    rec.caption("The team's answers appear by themselves", top=True)
    rec.hold(3.7)
    rec.stop()


def play(new_page: Callable[[str], Page], students: list[int]) -> None:
    """The storyboard, scene by scene."""
    teacher = new_page(seed.TEACHER["email"])
    project_id = create_project(teacher)
    seed.after_project_made(project_id, students[1:3])
    planning(teacher)

    first, last, _ = seed.STUDENTS[0]
    student = new_page(seed.email_of(first, last))
    student.goto(stack.FRONTEND_URL + "/weekly-update")
    student.get_by_text("Photos and video", exact=True).wait_for()
    student.wait_for_timeout(1200)
    weekly_update(student)

    print("Waiting for the AI's Post suggestion…", flush=True)
    time_travel(project_id)
    teacher.goto(stack.FRONTEND_URL + "/projects")
    teacher.wait_for_timeout(1500)
    review(teacher)

    seed.chat(first, last, project_id, "The fan test worked on the first try! 🎉")
    seed.chat("Jonas", "Maes", project_id, "Can we show it at the kick-off?")
    chat(teacher, project_id)


def main() -> None:
    fake_llm = "--fake-llm" in sys.argv
    if not fake_llm and not stack.llm_key():
        raise SystemExit("No LLM key found: set LLM_API_KEY or use --fake-llm.")
    stack.start_database()
    stack.fresh_database()
    # The two failing photos and what the Quality check measures, with the
    # backend's own code (and Python).
    subprocess.run(
        [stack._python("backend"), str(stack.MEDIA / "quality.py"), str(UPLOAD)],
        check=True,
    )
    with stack.Stack(fake_llm=fake_llm), sync_playwright() as playwright:
        students = seed.seed()["student_ids"]
        browser = playwright.chromium.launch(args=BROWSER_ARGS)
        pages: list[Page] = []

        def new_page(email: str) -> Page:
            # en-GB: dates as day/month/year and a 24-hour clock.
            context = browser.new_context(viewport=VIEWPORT, locale="en-GB")
            page = context.new_page()
            pages.append(page)
            log_in(page, email)
            return page

        try:
            play(new_page, students)
        except Exception:
            # What the browser showed when a step failed.
            for number, page in enumerate(pages):
                page.screenshot(path=stack.WORK / f"failed-{number}.png")
            raise
        browser.close()
    (RECORDING / "info.json").write_text(
        json.dumps(
            {"fake_llm": fake_llm, "recorded_at": time.strftime("%Y-%m-%d %H:%M")}
        ),
        encoding="utf-8",
    )
    print("Recorded to", RECORDING)


if __name__ == "__main__":
    main()
