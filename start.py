"""Local development launcher. Run with python start.py."""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACK = ROOT / "backend"
FRONT = ROOT / "frontend"
PYTHON = BACK / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
MANAGE = [str(PYTHON), "manage.py"]


def check_config():
    from cryptography.fernet import Fernet
    from automateflow import settings as config
    Fernet(config.FERNET_KEY)
    if not config.SECRET_KEY or not config.GEMINI_API_KEY or config.GEMINI_MODEL != "gemini-3.5-flash-lite":
        raise ValueError
    if config.EMAIL_HOST != "127.0.0.1" or config.EMAIL_PORT != 1025:
        raise ValueError


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main():
    node = shutil.which("node")
    vite = FRONT / "node_modules/vite/bin/vite.js"
    mail = ROOT / "tools/mailpit/mailpit.exe"
    if not mail.exists():
        mail = shutil.which("mailpit")
    if not node or not vite.exists() or not mail or not PYTHON.exists():
        raise SystemExit("Check backend/venv, Node, frontend npm ci and Mailpit. See README.")
    ports = (1025, 8025, 8000, 5173)
    for port in ports:
        if listening(port):
            raise SystemExit(f"Port {port} is already in use. Stop the existing service first.")
    for args, error in [
        ([PYTHON, __file__, "--check"], "Check Python dependencies, secrets, Gemini model and loopback SMTP."),
        (MANAGE + ["check"], "Django configuration check failed."),
        (MANAGE + ["migrate", "--check"], "Check database connectivity and pending migrations. See README."),
    ]:
        if subprocess.run(args, cwd=BACK, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            raise SystemExit(error)
    services = [
        ("Mailpit", ROOT, [mail, "--smtp", "127.0.0.1:1025", "--listen", "127.0.0.1:8025"]),
        ("Django", BACK, MANAGE + ["runserver", "127.0.0.1:8000", "--noreload"]),
        ("React", FRONT, [node, vite, "--host", "127.0.0.1", "--port", "5173", "--strictPort"]),
        ("Worker and scheduler", BACK, MANAGE + ["run_worker"]),
    ]
    children = {}
    try:
        for name, folder, args in services:
            children[name] = subprocess.Popen(args, cwd=folder, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL)
            print(name, "PID", children[name].pid, flush=True)
        deadline = time.monotonic() + 45
        ready = False
        while True:
            for name, child in children.items():
                if child.poll() is not None:
                    raise SystemExit(f"{name} exited. Check dependencies, configuration and ports.")
            if not ready and all(listening(port) for port in ports):
                print("React http://127.0.0.1:5173  Mailpit http://127.0.0.1:8025  Ctrl+C to stop", flush=True)
                ready = True
            if not ready and time.monotonic() > deadline:
                raise SystemExit("Startup timed out. Check Mailpit, Django and Vite ports.")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Stopping services.")
    finally:
        for child in reversed(list(children.values())):
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        sys.path.insert(0, str(BACK))
        try:
            check_config()
        except Exception:
            sys.exit(1)
    else:
        try:
            main()
        except OSError:
            sys.exit("Could not launch a service. Check executable paths and permissions.")
