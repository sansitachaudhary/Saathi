import base64
import os
import secrets
import socket
import subprocess
import sys
import time

from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parents[3]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for_server(port, process):

    for _ in range(100):

        if process.poll() is not None:
            raise RuntimeError("Server stopped unexpectedly.")

        try:
            with socket.create_connection(
                ("127.0.0.1", port),
                timeout=0.5,
            ):
                return

        except OSError:
            time.sleep(0.2)

    raise RuntimeError("Server startup timed out.")


api_port = free_port()
web_port = free_port()

env = os.environ.copy()

env.update({
    "DEMO_API_KEY": secrets.token_hex(32),
    "DRY_RUN": "true",
    "USE_REAL_AI": "false",
    "VOICE_REPLIES": "false",
    "DATABASE_URL": "postgresql://127.0.0.1:1/saathi_smoke",
    "SAATHI_API_URL": f"http://127.0.0.1:{api_port}",
    "PYTHONPATH": str(ROOT),
    "NEXT_TELEMETRY_DISABLED": "1",
})

processes = []

try:

    api = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
        ],
        cwd=ROOT / "apps" / "bot-api",
        env=env,
    )

    processes.append(api)

    wait_for_server(api_port, api)

    dashboard = subprocess.Popen(
        [
            "node",
            "node_modules/next/dist/bin/next",
            "start",
            "-H",
            "127.0.0.1",
            "-p",
            str(web_port),
        ],
        cwd=ROOT / "client-dashboard",
        env=env,
    )

    processes.append(dashboard)

    wait_for_server(web_port, dashboard)

    cookies = []

    for _ in range(2):

        with httpx.Client(
            trust_env=False,
            timeout=30,
        ) as client:

            for _ in range(2):

                response = client.post(
                    f"http://127.0.0.1:{web_port}/api/demo",
                    json={
                        "session_id": "visitor_001",
                        "message": "weekly pdf",
                    },
                )

                assert response.status_code == 200

                reply = response.json()["replies"][0]

                assert reply["filename"] == "saathi-weekly.pdf"

                content = base64.b64decode(
                    reply["pdf_base64"],
                    validate=True,
                )

                assert content.startswith(b"%PDF")

                cookies.append(
                    client.cookies["saathi-demo"]
                )

    assert cookies[0] == cookies[1]
    assert cookies[2] == cookies[3]
    assert cookies[0] != cookies[2]

    print("\n===== END-TO-END RESULT =====")
    print("Dashboard connection: PASSED")
    print("PDF generation: PASSED")
    print("Four PDF responses: PASSED")
    print("Browser session isolation: PASSED")
    print("Shared database unused: PASSED")
    print("ALL TESTS PASSED")

finally:

    for process in reversed(processes):

        if process.poll() is None:
            process.terminate()

            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()