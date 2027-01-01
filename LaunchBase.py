"""
KaupPilot development launcher.

Starts the Django API and the Expo app for testing and development, then
opens the app in the browser. The live API runs on Render (see render.yaml).
Press w in the terminal to reopen the web app.

Usage:  python LaunchBase.py
"""

import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / 'backend'
FRONTEND = ROOT / 'frontend'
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

    npx = shutil.which('npx')
    if not npx:
        fail('Node.js is not installed (npx not found).')
    if not (FRONTEND / 'node_modules').exists():
        fail('Frontend packages are missing. Run: npm ci  (inside the frontend folder)')

    manage = [str(VENV_PYTHON), 'manage.py']

    print('[LaunchBase] Applying database migrations...')
    if subprocess.run([*manage, 'migrate', '--no-input'], cwd=BACKEND).returncode != 0:
        fail('migrate failed (see output above).')

    print(f'[LaunchBase] Starting Django at http://{HOST}:{PORT} ...')
    server = subprocess.Popen([*manage, 'runserver', f'{HOST}:{PORT}'], cwd=BACKEND)

    try:
        if not wait_for_server():
            fail('The API did not answer the health check in time (see output above).')
        print('[LaunchBase] API is up. Starting the app. Press Ctrl+C to stop both.')
        subprocess.run([npx, 'expo', 'start', '--web'], cwd=FRONTEND)
    except KeyboardInterrupt:
        pass
    finally:
        print('\n[LaunchBase] Stopping...')
        server.terminate()
        server.wait()


if __name__ == '__main__':
    main()
