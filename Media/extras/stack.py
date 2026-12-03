"""The local stack the promo video is recorded on: a PostgreSQL container of
its own, the backend and the frontend, all on ports nothing else uses.

Never the live site, never the test database on port 5433.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

MEDIA = Path(__file__).resolve().parent
# Media/extras/ -> the repository.
REPO = MEDIA.parent.parent
WORK = MEDIA / "work"
DATA = WORK / "data"

DB_CONTAINER = "pmp-video-db"
DB_PORT = 5440
DB_PASSWORD = "video-local"
DATABASE_URL = f"postgresql+psycopg://pmp:{DB_PASSWORD}@127.0.0.1:{DB_PORT}/pmp_video"
BACKEND_PORT = 8040
FRONTEND_PORT = 8041
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}"
FRONTEND_URL = f"http://127.0.0.1:{FRONTEND_PORT}"

# Starting accounts of the demo (invented; only ever on this local database).
STARTING = {
    "superuser": ("superuser@demo.local", "start-superuser-1"),
    "teacher": ("teacher@demo.local", "start-teacher-1"),
    "student": ("student@demo.local", "start-student-1"),
}
# The password every demo User gets after the forced change.
PASSWORD = "demo-password-1"

# A file outside the repository to read the LLM key from, when LLM_API_KEY
# isn't in the environment. The key itself never goes into the repository or
# a log.
LLM_KEY_FILE = os.environ.get("LLM_KEY_FILE", "")


def _python(project: str) -> str:
    folder = REPO / project / ".venv"
    exe = folder / "Scripts" / "python.exe"
    return str(exe if exe.exists() else folder / "bin" / "python")


def start_database() -> None:
    """Start (or reuse) the container and wait until it accepts connections."""
    names = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.Names}}"],
        capture_output=True, text=True, check=True,
    ).stdout.split()  # fmt: skip
    if DB_CONTAINER in names:
        subprocess.run(
            ["docker", "start", DB_CONTAINER], check=True, capture_output=True
        )
    else:
        subprocess.run(
            [
                "docker", "run", "-d", "--name", DB_CONTAINER,
                "-e", "POSTGRES_USER=pmp",
                "-e", f"POSTGRES_PASSWORD={DB_PASSWORD}",
                "-e", "POSTGRES_DB=pmp_video",
                "-p", f"127.0.0.1:{DB_PORT}:5432",
                "postgres:16",
            ],
            check=True, capture_output=True,
        )  # fmt: skip
    for _ in range(60):
        ready = subprocess.run(
            [
                "docker",
                "exec",
                DB_CONTAINER,
                "pg_isready",
                # Over TCP: the server that sets a new container up only
                # listens on its socket, and stops again.
                "-h",
                "127.0.0.1",
                "-U",
                "pmp",
                "-d",
                "pmp_video",
            ],
            capture_output=True,
        )
        if ready.returncode == 0:
            return
        time.sleep(1)
    raise SystemExit("The video database didn't start.")


def remove_database() -> None:
    subprocess.run(["docker", "rm", "-f", DB_CONTAINER], capture_output=True)


def sql(statement: str) -> str:
    """Run one statement in the video database (psql inside the container)."""
    done = subprocess.run(
        ["docker", "exec", DB_CONTAINER, "psql", "-U", "pmp", "-d", "pmp_video",
         "-v", "ON_ERROR_STOP=1", "-At", "-c", statement],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return done.stdout.strip()


def fresh_database() -> None:
    """An empty, migrated database and empty file folders."""
    sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    subprocess.run(
        [_python("backend"), "-m", "alembic", "upgrade", "head"],
        cwd=REPO / "backend",
        env={**os.environ, "DATABASE_URL": DATABASE_URL},
        check=True, capture_output=True,
    )  # fmt: skip
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    lines = [
        f"{role},{email},{password}" for role, (email, password) in STARTING.items()
    ]
    (DATA / "logins.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def llm_key() -> str:
    key = os.environ.get("LLM_API_KEY", "")
    if not key and LLM_KEY_FILE and Path(LLM_KEY_FILE).is_file():
        key = Path(LLM_KEY_FILE).read_text(encoding="utf-8").strip()
    return key


class Stack:
    """The backend and frontend as child processes; `with Stack(): ...`."""

    def __init__(self, fake_llm: bool = False) -> None:
        self.fake_llm = fake_llm
        self.processes: list[subprocess.Popen] = []

    def __enter__(self) -> "Stack":
        logs = WORK / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        backend_env = {
            **os.environ,
            "DATABASE_URL": DATABASE_URL,
            "JWT_SECRET": "promo-video-local-secret-not-used-anywhere-else",
            "LOGINS_FILE": str(DATA / "logins.txt"),
            "PHOTOS_DIR": str(DATA / "photos"),
            "CHAT_FILES_DIR": str(DATA / "chat-files"),
            "SOCIAL_MEDIA_DIR": str(DATA / "social-media"),
            "SITE_URL": FRONTEND_URL,
            "PROMO_FAKE_LLM": "1" if self.fake_llm else "",
            # Passed through the environment only (ADR 0009).
            "LLM_API_KEY": "stand-in" if self.fake_llm else llm_key(),
            "PROMO_BACKEND_PORT": str(BACKEND_PORT),
        }
        frontend_env = {
            **os.environ,
            "BACKEND_URL": BACKEND_URL,
            "STORAGE_SECRET": "promo-video-local-storage-secret",
            "PROMO_FRONTEND_PORT": str(FRONTEND_PORT),
        }
        self._start("backend", "run_backend.py", backend_env, logs)
        self._wait(f"{BACKEND_URL}/api/health")
        self._start("frontend", "run_frontend.py", frontend_env, logs)
        self._wait(f"{FRONTEND_URL}/login")
        return self

    def _start(self, project: str, script: str, env: dict, logs: Path) -> None:
        log = (logs / f"{project}.log").open("w", encoding="utf-8")
        self.processes.append(
            subprocess.Popen(
                [_python(project), str(MEDIA / script)],
                # NiceGUI keeps its .nicegui storage in the working directory.
                cwd=WORK,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )  # fmt: skip
        )

    def _wait(self, url: str) -> None:
        for _ in range(120):
            if any(process.poll() is not None for process in self.processes):
                raise SystemExit(f"A server stopped; see {WORK / 'logs'}.")
            try:
                if httpx.get(url, timeout=2).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        raise SystemExit(f"{url} didn't answer.")

    def __exit__(self, *_: object) -> None:
        for process in self.processes:
            process.terminate()
        for process in self.processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    # `python Media/extras/stack.py up` keeps the demo site running to look around;
    # `python Media/extras/stack.py remove-db` removes the container when done.
    command = sys.argv[1] if len(sys.argv) > 1 else "up"
    if command == "remove-db":
        remove_database()
    else:
        import seed

        start_database()
        fresh_database()
        with Stack(fake_llm="--fake-llm" in sys.argv):
            seed.seed()
            print(f"Demo site on {FRONTEND_URL} (Ctrl+C stops it).")
            print(f"Teacher: {seed.TEACHER['email']} / {PASSWORD}")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
