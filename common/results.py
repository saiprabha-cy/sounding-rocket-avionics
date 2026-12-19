"""results/results.json = single source of truth for headline numbers (README, report, email)."""
import json
from pathlib import Path
RESULTS = Path(__file__).resolve().parents[1] / "results" / "results.json"

def load_results():
    return json.loads(RESULTS.read_text()) if RESULTS.exists() else {}

def update_results(section, data):
    r = load_results(); r.setdefault(section, {}).update(data)
    RESULTS.parent.mkdir(exist_ok=True); RESULTS.write_text(json.dumps(r, indent=2, sort_keys=True))
