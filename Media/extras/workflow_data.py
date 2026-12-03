"""Collect the real artefacts of one feature for the "How we built it" part
and write them to Media/extras/workflow.json (committed, so assembling needs no gh).

    python Media/extras/workflow_data.py

The feature followed is the Quality check the video has just shown: spec
#110, its tickets, ticket #112, pull request #120, that merge's CI and Deploy
runs, and what stayed written down (CONTEXT.md, an ADR, the changelog).
Everything is read from GitHub (gh CLI) or from files in this repository; a
quote that is no longer found there stops the script instead of being kept.
No names of people are collected.
"""

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = "vives-project-xp/ProjectManagementPlatform"
ROOT = Path(__file__).resolve().parent.parent.parent
BRUSSELS = ZoneInfo("Europe/Brussels")
SPEC, TICKET, PULL_REQUEST = 110, 112, 120

# Sentences shown as decisions; each must still be in the spec's text.
DECISIONS = [
    "A **Quality check** refuses blurry, dark, overexposed or too small photos"
    " at upload",
    "nothing uploads without the **Consent tick**",
    "The AI only gets the Project's title, the update text and the media",
]
MEDIA_PY = "backend/src/pmp_backend/services/media.py"
TESTS_PY = "backend/tests/test_weekly_photos.py"
ADR = "docs/adr/0009-post-suggestions-from-the-school-llm-with-fixed-inputs.md"
CHANGELOG_ENTRY = "Photos with the Quality check and Consent tick"
# The steps of the runs worth showing (the rest is set-up and clean-up).
CI_STEPS = ["Lint", "Check formatting", "Backend tests", "Frontend tests"]
DEPLOY_STEPS = [
    "Build images",
    "Run migrations",
    "Start services",
    "Health check",
    "Backup and restore test",
]


def gh(*arguments: str):
    done = subprocess.run(
        ["gh", *arguments], capture_output=True, text=True, encoding="utf-8", check=True
    )
    return json.loads(done.stdout)


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def seconds(step: dict) -> int:
    return round(
        (moment(step["completed_at"]) - moment(step["started_at"])).total_seconds()
    )


def clock(text: str) -> str:
    """A GitHub time as Belgian date and time."""
    return moment(text).astimezone(BRUSSELS).strftime("%Y-%m-%d %H:%M")


def plain(text: str) -> str:
    return text.replace("**", "").replace("`", "")


def steps_of(run_id: int, names: list[str]) -> list[dict]:
    jobs = gh("api", f"repos/{REPO}/actions/runs/{run_id}/jobs")["jobs"]
    found = {step["name"]: step for job in jobs for step in job["steps"]}
    for name in names:
        if found[name]["conclusion"] != "success":
            raise SystemExit(f"{name} wasn't green in run {run_id}.")
    return [{"name": name, "seconds": seconds(found[name])} for name in names]


def main() -> None:
    view = ["--repo", REPO, "--json"]
    spec = gh("issue", "view", str(SPEC), *view, "title,body")
    body = spec["body"]
    for sentence in DECISIONS:
        if sentence not in body:
            raise SystemExit(f"Not in spec #{SPEC} any more: {sentence}")
    stories = re.findall(r"^(\d+)\. (As .+)$", body, re.MULTILINE)
    story = next(text for number, text in stories if "blurry" in text)
    grilling = re.search(r"grilling sessions on (.+?) \(Q1–Q(\d+)\)", body)

    listed = gh(
        "issue", "list", "--repo", REPO, "--state", "all", "--limit", "1000",
        "--json", "number,title,body,state",
    )  # fmt: skip
    tickets = []
    for issue in sorted(listed, key=lambda issue: issue["number"]):
        if not re.search(rf"## Parent\s+#{SPEC}\b", issue["body"] or ""):
            continue
        blocked_by = gh(
            "api", f"repos/{REPO}/issues/{issue['number']}/dependencies/blocked_by"
        )
        tickets.append(
            {
                "number": issue["number"],
                "title": issue["title"].removeprefix("Social media: "),
                "blocked_by": [blocker["number"] for blocker in blocked_by],
                "closed": issue["state"] == "CLOSED",
            }
        )
    ticket = next(issue for issue in listed if issue["number"] == TICKET)
    criteria = [
        plain(line) for line in re.findall(r"^- \[.\] (.+)$", ticket["body"], re.M)
    ]

    code = (ROOT / MEDIA_PY).read_text(encoding="utf-8")
    constants = re.findall(r"^((?:MIN|MAX)_[A-Z_]+ = [\d._]+)$", code, re.MULTILINE)
    tests = re.findall(
        r"^def (test_\w+)", (ROOT / TESTS_PY).read_text(encoding="utf-8"), re.M
    )

    pull = gh(
        "pr", "view", str(PULL_REQUEST), *view,
        "title,body,additions,deletions,changedFiles,commits,createdAt,mergedAt,"
        "mergeCommit",
    )  # fmt: skip
    blurry = re.search(r"\*\*blurry:\*\* (.+?);", pull["body"]).group(1)
    passed = {
        side.lower(): int(count)
        for side, count in re.findall(r"(Backend|Frontend): (\d+) passed", pull["body"])
    }
    runs = gh(
        "api",
        f"repos/{REPO}/actions/runs?head_sha={pull['mergeCommit']['oid']}",
    )["workflow_runs"]
    ci = next(run for run in runs if run["name"] == "CI")
    deploy = next(run for run in runs if run["name"] == "Deploy")
    if ci["conclusion"] != "success" or deploy["conclusion"] != "success":
        raise SystemExit("CI or Deploy of that merge wasn't green.")

    context = (ROOT / "CONTEXT.md").read_text(encoding="utf-8")
    term = re.search(r"^\*\*Quality check\*\*:\n(.+)$", context, re.MULTILINE).group(1)
    adr_title = (ROOT / ADR).read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
    changelog = (ROOT / "docs" / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"**{CHANGELOG_ENTRY}:**" not in changelog:
        raise SystemExit("The changelog entry isn't there any more.")

    data = {
        "collected_on": datetime.now(BRUSSELS).date().isoformat(),
        "spec": {
            "number": SPEC,
            "title": spec["title"],
            "sections": re.findall(r"^## (.+)$", body, re.MULTILINE),
            "user_stories": len(stories),
            "story": story,
            "questions": int(grilling.group(2)),
            "sessions": len(re.findall(r"\d{4}-\d{2}-\d{2}", grilling.group(1))),
            "decisions": [plain(sentence) for sentence in DECISIONS],
        },
        "tickets": tickets,
        "ticket": {
            "number": TICKET,
            "title": ticket["title"].removeprefix("Social media: "),
            "criteria": criteria,
        },
        "code": {"file": MEDIA_PY, "lines": constants},
        "tests": {"file": TESTS_PY, "count": len(tests), "names": tests},
        "pull_request": {
            "number": PULL_REQUEST,
            "title": re.sub(r" \(#\d+\)$", "", pull["title"]),
            "additions": pull["additions"],
            "deletions": pull["deletions"],
            "files": pull["changedFiles"],
            "commits": len(pull["commits"]),
            "opened": clock(pull["createdAt"]),
            "merged": clock(pull["mergedAt"]),
            "blurry": plain(blurry),
            "passed": passed,
        },
        "ci": steps_of(ci["id"], CI_STEPS),
        "deploy": {
            "steps": steps_of(deploy["id"], DEPLOY_STEPS),
            "seconds": seconds(
                {
                    "started_at": deploy["run_started_at"],
                    "completed_at": deploy["updated_at"],
                }
            ),
            "finished": clock(deploy["updated_at"]),
        },
        "records": {
            "term": "Quality check",
            "definition": term,
            "adr": adr_title,
            "adr_number": int(Path(ADR).name[:4]),
            "adrs": len(list((ROOT / "docs" / "adr").glob("*.md"))),
            "changelog": CHANGELOG_ENTRY,
        },
    }
    path = Path(__file__).parent / "workflow.json"
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
