"""Validation log: every cross-check is recorded (value, reference, % difference, PASS/FAIL) -> docs/validation_log.md"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
JSON = ROOT / "results" / "validation.json"
MD = ROOT / "docs" / "validation_log.md"

def log_validation(stage, item, ref_label, ref, test_label, test, tol_pct, unit=""):
    data = json.loads(JSON.read_text()) if JSON.exists() else {}
    pct = 100.0 * (test - ref) / ref if ref else float("nan")
    data[f"{stage}|{item}"] = dict(stage=stage, item=item, ref_label=ref_label, ref=ref, test_label=test_label,
                                   test=test, diff_pct=pct, tol_pct=tol_pct, unit=unit, status="PASS" if abs(pct) <= tol_pct else "FAIL")
    JSON.parent.mkdir(exist_ok=True); JSON.write_text(json.dumps(data, indent=2, sort_keys=True))
    _render(data); return data[f"{stage}|{item}"]

def log_note(stage, item, text, status="INFO"):
    data = json.loads(JSON.read_text()) if JSON.exists() else {}
    data[f"{stage}|{item}"] = dict(stage=stage, item=item, note=text, status=status)
    JSON.parent.mkdir(exist_ok=True); JSON.write_text(json.dumps(data, indent=2, sort_keys=True)); _render(data)

def _render(data):
    lines = ["# Validation log (auto-generated - do not edit by hand)", "",
             "Every cross-check in the project. A PASS means agreement within the stated tolerance; it does NOT mean the design is flight-qualified.", "",
             "| Stage | Check | Reference | Value | Diff | Tol | Status |", "|---|---|---|---|---|---|---|"]
    for k in sorted(data):
        d = data[k]
        if "note" in d:
            lines.append(f"| {d['stage']} | {d['item']} | - | {d['note']} | - | - | {d['status']} |")
        else:
            u = f" {d['unit']}" if d["unit"] else ""
            lines.append(f"| {d['stage']} | {d['item']} | {d['ref_label']}: {d['ref']:.4g}{u} | {d['test_label']}: {d['test']:.4g}{u} | {d['diff_pct']:+.2f} % | ±{d['tol_pct']} % | {d['status']} |")
    MD.parent.mkdir(exist_ok=True); MD.write_text("\n".join(lines) + "\n")
