"""Break the running system and watch it get caught."""

import json
import shutil
import subprocess
import sys
import time

import joblib
import pandas as pd

from runner.collect import KINDS, switch, wait
from runner.run import is_healthy, start
from services.app import CALLS, PORTS
from src.agent import build_graph
from src.config import ROOT, load_settings
from src.detect import scores, zscore
from src.features import STEP, WINDOW, features_at, load_incident
from src.llm import LLM

NORMAL, WATCH = 30, 70  # seconds before the fault, and how long we wait for an alarm


def main(target: str, kind: str) -> None:
    if target not in PORTS or kind not in KINDS or (kind == "config" and target not in CALLS):
        sys.exit(f"Use: python -m runner.demo SERVICE FAULT\n{list(PORTS)}\n{KINDS}")
    if any(is_healthy(name) for name in PORTS):
        sys.exit("Services are already running. Stop runner.run first.")

    model = joblib.load(ROOT / "models" / "model.joblib")
    detector = joblib.load(ROOT / "models" / "detector.joblib")
    folder = load_settings().data_dir / "incidents" / "live"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "telemetry").mkdir(parents=True)

    processes = {name: start(name, str(folder)) for name in PORTS}
    load = None
    try:
        while not all(is_healthy(name) for name in PORTS):
            time.sleep(0.5)
        load = subprocess.Popen(
            [sys.executable, "-m", "services.load"], stdout=subprocess.DEVNULL
        )
        begin = time.time()
        broken_at = None
        now = begin + WINDOW
        print(f"System running normally for {NORMAL} s ...", flush=True)

        while time.time() < begin + NORMAL + WATCH:
            wait(1, processes, folder)
            if broken_at is None and time.time() >= begin + NORMAL:
                print(f"BREAKING {target}: {kind}", flush=True)
                broken_at = last_crash = time.time()
                switch(target, kind, 0.8)
            if kind == "crash" and broken_at and time.time() - last_crash >= 10:
                switch(target, kind)  # it restarts, so crash it again
                last_crash = time.time()
            if time.time() < now + 1:
                continue

            rows = pd.DataFrame(features_at(*load_incident(folder), begin, now))
            rows["incident"] = folder.name
            alarm = scores(zscore, detector["normal"], rows).iloc[0] > detector["threshold"]
            print(f"  {now - begin:3.0f} s: {'ALARM' if alarm else 'ok'}", flush=True)
            if not alarm:
                now += STEP
                continue
            if broken_at is None or now < broken_at:
                print("This was a false alarm, before anything was broken. Run it again.")
                return

            print("Collecting a bit more data, then investigating ...", flush=True)
            while time.time() < now + STEP + 1:
                wait(1, processes, folder)
                if kind == "crash" and time.time() - last_crash >= 10:
                    switch(target, kind)
                    last_crash = time.time()
            window = {"start": begin, "end": now + STEP}
            (folder / "window.json").write_text(json.dumps(window))
            state = build_graph(LLM(), model, detector).invoke({"folder": folder})
            print(json.dumps(state["report"], indent=2))
            print(f"\nWhat was really broken: {target}, {kind}")
            print(f"Alarm used data up to {now - broken_at:.0f} s after the break.")
            return
        print(f"No alarm. {target} ({kind}) was missed.")
    finally:
        for process in [load, *processes.values()]:
            if process:
                process.kill()
                process.wait()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Use: python -m runner.demo SERVICE FAULT (example: orders latency)")
    main(sys.argv[1], sys.argv[2])