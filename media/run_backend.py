"""Start the real backend for the promo video on a port of its own.

With PROMO_FAKE_LLM=1 the school's AI is replaced by the repo's
testing.FakeLLM (a stand-in, for when the endpoint can't be reached).
"""

import os

import uvicorn

from pmp_backend.app import create_app

app = create_app()
if os.environ.get("PROMO_FAKE_LLM"):
    from pmp_backend import testing

    app.state.llm = testing.FakeLLM()

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(os.environ["PROMO_BACKEND_PORT"]),
        log_level="warning",
    )
