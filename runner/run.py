"""Start all services and restart any that stop answering. Ctrl+C stops everything."""

import subprocess
import sys
import time

import httpx

from services.app import PORTS


def start(name: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-m", "services.app", name])


def is_healthy(name: str) -> bool:
    try:
        url = f"http://127.0.0.1:{PORTS[name]}/health"
        return httpx.get(url, timeout=2.0, trust_env=False).status_code == 200
    except httpx.HTTPError:
        return False


def main() -> None:
    processes = {name: start(name) for name in PORTS}
    failures = {name: 0 for name in PORTS}
    print("Services starting. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(3)
            for name, process in processes.items():
                failures[name] = 0 if is_healthy(name) else failures[name] + 1
                # Restart if the process exited, or failed 3 health checks in a row.
                if process.poll() is not None or failures[name] >= 3:
                    print(f"restarting {name}")
                    process.kill()
                    process.wait()
                    processes[name] = start(name)
                    failures[name] = 0
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes.values():
            process.terminate()


if __name__ == "__main__":
    main()