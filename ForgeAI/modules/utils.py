from pathlib import Path
import json, zipfile, re, datetime

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"

def ensure_dirs():
    RUNS.mkdir(parents=True, exist_ok=True)

def slugify(value):
    return re.sub(r"[^a-z0-9_-]+", "-", value.lower()).strip("-")[:50] or "agent"

def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def save_run_artifacts(result, docs):
    ensure_dirs()
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RUNS / f"{slugify(result['agent_definition']['name'])}_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    for key, filename in [
        ("requirements", "requirements.json"),
        ("agent_definition", "agent_definition.json"),
        ("eval_cases", "generated_evals.json"),
        ("iteration_logs", "iteration_logs.json"),
        ("scorecards", "scorecards.json"),
        ("quality_report", "quality_report.md"),
    ]:
        value = result[key]
        if filename.endswith(".md"):
            (run_dir / filename).write_text(value, encoding="utf-8")
        else:
            write_json(run_dir / filename, value)
    doc_dir = run_dir / "documents"
    doc_dir.mkdir(exist_ok=True)
    for i, d in enumerate(docs):
        (doc_dir / f"{i+1:02d}_{slugify(d['source'])}.txt").write_text(d["text"], encoding="utf-8")
    result["zip_path"] = str(run_dir / "complete_run.zip")
    with zipfile.ZipFile(result["zip_path"], "w", zipfile.ZIP_DEFLATED) as z:
        for p in run_dir.rglob("*"):
            if p.is_file() and p.name != "complete_run.zip":
                z.write(p, p.relative_to(run_dir))
    return run_dir
