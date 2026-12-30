import hashlib
import json
import re

import joblib
from fastapi import FastAPI, HTTPException

from src.agent import build_graph
from src.config import ROOT, load_settings
from src.llm import LLM

app = FastAPI(title="incident-investigator")


def incident_folder(incident: str):
    folder = load_settings().data_dir / "incidents" / incident
    # The pattern check stops names like "..\.." from reaching other folders.
    if not re.fullmatch(r"inc_\d{3}", incident) or not folder.exists():
        raise HTTPException(404, "unknown incident")
    return folder


def report_file(incident: str):
    return load_settings().data_dir / "reports" / f"{incident}.json"


@app.post("/investigate/{incident}")
def investigate(incident: str) -> dict:
    folder = incident_folder(incident)
    path = ROOT / "models" / "model.joblib"
    detector = joblib.load(ROOT / "models" / "detector.joblib")
    state = build_graph(LLM(), joblib.load(path), detector).invoke({"folder": folder})
    version = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    report = {**state["report"], "model_version": version, "approved": False}
    report_file(incident).parent.mkdir(exist_ok=True)
    report_file(incident).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


@app.post("/approve/{incident}")
def approve(incident: str) -> dict:
    """Records a human's approval. Nothing is executed."""
    incident_folder(incident)
    if not report_file(incident).exists():
        raise HTTPException(404, "investigate first")
    report = json.loads(report_file(incident).read_text(encoding="utf-8"))
    report["approved"] = True
    report_file(incident).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report