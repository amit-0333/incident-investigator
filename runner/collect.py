"""Collect incidents one by one. Safe to stop with Ctrl+C and start again."""

import json
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

from runner.run import is_healthy, start
from services.app import CALLS, PORTS
from src.config import load_settings

KINDS = ["latency", "errors", "crash", "cpu", "memory", "config"]
FAULT_SECONDS, RECOVERY_SECONDS = 60, 20
NORMAL_SECONDS = (30, 50)  # random, so the fault never starts at a fixed time


def make_plan(seed: int = 1) -> list[dict]:
    """4 incidents of each fault and 6 with no fault, in random order."""
    rng = random.Random(seed)
    plan = []
    for kind in KINDS * 4 + ["off"] * 6:
        targets = list(CALLS) if kind == "config" else list(PORTS)
        plan.append(
            {"kind": kind, "target": rng.choice(targets), "strength": rng.uniform(0.4, 1.0)}
        )
    rng.shuffle(plan)
    return plan


def switch(target: str, kind: str, strength: float = 0.0) -> None:
    url = f"http://127.0.0.1:{PORTS[target]}/_control"
    try:
        httpx.post(url, json={"kind": kind, "strength": strength}, timeout=5, trust_env=False)
    except httpx.HTTPError:
        pass  # expected for a crash: the service exits before replying


def deploy(folder: Path, service: str) -> None:
    row = {
        "time": time.time(),
        "service": service,
        "level": "INFO",
        "trace_id": "",
        "message": "new version deployed",
    }
    with (folder / "telemetry" / "deploy_logs.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(row) + "\n")


def wait(seconds: float, processes: dict, folder: Path) -> None:
    """Wait, restarting any service that has exited."""
    end = time.time() + seconds
    while time.time() < end:
        time.sleep(1)
        for name, process in processes.items():
            if process.poll() is not None:
                processes[name] = start(name, str(folder))


def run_incident(folder: Path, fault: dict) -> dict:
    (folder / "telemetry").mkdir(parents=True)
    processes = {name: start(name, str(folder)) for name in PORTS}
    load = None
    try:
        deadline = time.time() + 30
        while not all(is_healthy(name) for name in PORTS):
            if time.time() > deadline:
                raise RuntimeError("services did not start")
            time.sleep(0.5)

        max_delay = str(random.uniform(0.1, 0.3))  # different traffic each time
        load = subprocess.Popen(
            [sys.executable, "-m", "services.load", max_delay], stdout=subprocess.DEVNULL
        )
        window_start = time.time()
        if random.random() < 0.3:
            deploy(folder, random.choice(list(PORTS)))  # harmless deploy
        wait(random.uniform(*NORMAL_SECONDS), processes, folder)

        kind, target = fault["kind"], fault["target"]
        fault_start = time.time()
        if kind == "config" and random.random() < 0.5:
            deploy(folder, target)
        if kind == "crash":
            for _ in range(6):  # crash again every 10 seconds
                switch(target, "crash")
                wait(FAULT_SECONDS / 6, processes, folder)
        else:
            if kind != "off":
                switch(target, kind, fault["strength"])
            wait(FAULT_SECONDS, processes, folder)
            switch(target, "off")
        fault_end = time.time()
        wait(RECOVERY_SECONDS, processes, folder)

        window = {"start": window_start, "end": time.time()}
        (folder / "window.json").write_text(json.dumps(window))
        return {**fault, "fault_start": fault_start, "fault_end": fault_end}
    finally:
        for process in [load, *processes.values()]:
            if process:
                process.kill()
                process.wait()


def main(limit: int) -> None:
    if any(is_healthy(name) for name in PORTS):
        sys.exit("Services are already running. Stop runner.run first.")
    data_dir = load_settings().data_dir
    truth_dir = data_dir / "truth"  # answers live apart from what models may read
    truth_dir.mkdir(parents=True, exist_ok=True)

    collected = 0
    for number, fault in enumerate(make_plan()):
        incident = f"inc_{number:03d}"
        truth_file = truth_dir / f"{incident}.json"
        if truth_file.exists():
            continue  # already done
        if collected == limit:
            break
        folder = data_dir / "incidents" / incident
        shutil.rmtree(folder, ignore_errors=True)  # remove a half-finished attempt
        print(f"collecting {incident} ...", flush=True)
        truth = run_incident(folder, fault)
        truth_file.write_text(json.dumps(truth))  # written last: marks it as done
        collected += 1
    print(f"done: {len(list(truth_dir.glob('inc_*.json')))} of 30 saved")


if __name__ == "__main__":
    try:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
    except KeyboardInterrupt:
        print("stopped. Run again to continue.")