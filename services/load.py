"""Sends requests to the gateway until you press Ctrl+C."""

import random
import sys
import time

import httpx

from services.app import PORTS


def main(max_delay: float = 0.2) -> None:
    url = f"http://127.0.0.1:{PORTS['gateway']}/work"
    sent = failed = 0
    with httpx.Client(timeout=5.0, trust_env=False) as client:
        try:
            while True:
                try:
                    client.get(url).raise_for_status()
                except httpx.HTTPError:
                    failed += 1
                sent += 1
                if sent % 50 == 0:
                    print(f"sent={sent} failed={failed}")
                time.sleep(random.uniform(0.05, max_delay))
        except KeyboardInterrupt:
            print(f"stopped: sent={sent} failed={failed}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.2)