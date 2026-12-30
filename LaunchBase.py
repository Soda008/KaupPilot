"""
KaupPilot development launcher.

Starts the Django API on this PC for testing and development, then opens it
in the browser. The live app runs on Render instead (see render.yaml).

Usage:  python LaunchBase.py
"""

import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / 'backend'
# Which Python runs Django: KAUPPILOT_PYTHON if set, otherwise the Python
# running this script (in a codespace, packages are installed into it).
VENV_PYTHON = Path(os.environ.get('KAUPPILOT_PYTHON', sys.executable))
HOST, PORT = '127.0.0.1', 8000
HEALTH_URL = f'http://{HOST}:{PORT}/api/health/'


def fail(message):
    print(f'[LaunchBase] ERROR: {message}')
    input('Press Enter to close...')
    sys.exit(1)


def wait_for_server(timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=2) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    if not VENV_PYTHON.exists():
        fail(f'Python not found at {VENV_PYTHON}.')
    try:
        subprocess.run([str(VENV_PYTHON), '-c', 'import django'], check=True)
    except subprocess.CalledProcessError:
        fail('Django is not installed. Run: pip install -r backend/requirements.txt')
    if not (BACKEND / '.env').exists():
        fail('backend/.env is missing. Copy backend/.env.example to backend/.env and fill it in.')

    manage = [str(VENV_PYTHON), 'manage.py']

    print('[LaunchBase] Applying database migrations...')
    if subprocess.run([*manage, 'migrate', '--no-input'], cwd=BACKEND).returncode != 0:
        fail('migrate failed (see output above).')

    print(f'[LaunchBase] Starting Django at http://{HOST}:{PORT} ...')
    server = subprocess.Popen([*manage, 'runserver', f'{HOST}:{PORT}'], cwd=BACKEND)

    try:
        if wait_for_server():
            print('[LaunchBase] API is up. Opening browser. Press Ctrl+C to stop.')
            webbrowser.open(HEALTH_URL)
        else:
            print('[LaunchBase] Server did not answer the health check in time.')
        server.wait()
    except KeyboardInterrupt:
        print('\n[LaunchBase] Stopping...')
        server.terminate()
        server.wait()


if __name__ == '__main__':
    main()
