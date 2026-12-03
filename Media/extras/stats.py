"""Count the numbers of the video's closing part from the repository itself
and write them to Media/extras/stats.json (committed, so assembling needs no gh).

    python Media/extras/stats.py

Needs the gh CLI, logged in. Nothing is invented: specs and tickets are
GitHub Issues (a spec's title starts with "Spec:"), pull requests are the
merged ones, tests are the test functions in backend/tests and
frontend/tests, and ADRs and migrations are files.
"""

import json
import re
import subprocess
from datetime import date
from pathlib import Path

REPO = "vives-project-xp/ProjectManagementPlatform"
ROOT = Path(__file__).resolve().parent.parent.parent


def gh(*arguments: str) -> list[dict]:
    done = subprocess.run(
        ["gh", *arguments, "--repo", REPO, "--limit", "1000"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )  # fmt: skip
    return json.loads(done.stdout)


def test_functions(folder: Path) -> int:
    pattern = re.compile(r"^(?:async )?def test_", re.MULTILINE)
    return sum(
        len(pattern.findall(path.read_text(encoding="utf-8")))
        for path in folder.rglob("test_*.py")
    )


def main() -> None:
    issues = gh("issue", "list", "--state", "all", "--json", "number,title,state")
    specs = [issue for issue in issues if issue["title"].startswith("Spec:")]
    tickets = [issue for issue in issues if not issue["title"].startswith("Spec:")]
    merged = gh("pr", "list", "--state", "merged", "--json", "number")
    stats = {
        "counted_on": date.today().isoformat(),
        "specs": len(specs),
        "tickets": len(tickets),
        "tickets_closed": sum(1 for ticket in tickets if ticket["state"] == "CLOSED"),
        "merged_pull_requests": len(merged),
        "backend_tests": test_functions(ROOT / "backend" / "tests"),
        "frontend_tests": test_functions(ROOT / "frontend" / "tests"),
        "adrs": len(list((ROOT / "docs" / "adr").glob("*.md"))),
        "migrations": len(
            list((ROOT / "backend" / "migrations" / "versions").glob("*.py"))
        ),
    }
    stats["tests"] = stats["backend_tests"] + stats["frontend_tests"]
    path = Path(__file__).parent / "stats.json"
    path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
