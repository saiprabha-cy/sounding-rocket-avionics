"""
Stage 1a - NASA CEA analysis of the AP/Al/HTPB solid propellant.
Uses the official NASA `cea` python package (pip install cea). If it is missing, falls back to the
cached reference results in 01_propulsion/cea/cea_reference_results.json (flagged in the output).
Outputs: 01_propulsion/cea/cea_results.json, cea_sweep.csv, cea_isp_vs_al.png
"""
import json, sys, csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P
from common.results import update_results

OUT = ROOT / "01_propulsion" / "cea"; OUT.mkdir(parents=True, exist_ok=True)
G0 = P.GRAVITY

def run_cea(frac_ap, frac_al, frac_binder, pc_bar, eps, T0=298.15):
    import numpy as np, cea
    htpb = cea.Reactant(name="HTPB", formula={"C": 7.3165, "H": 10.3360, "O": 0.1063},
                        molecular_weight=100.0, enthalpy=-1860.0, enthalpy_units="cal/mol", temperature=T0)
    names = ["NH4CLO4(I)", "AL(cr)", htpb]
    reac = cea.Mixture(names)
    prod = cea.Mixture(names, products_from_reactants=True)
    solver = cea.RocketSolver(prod, reactants=reac)
    sol = cea.RocketSolution(solver)
    w = np.array([frac_ap, frac_al, frac_binder])
    hc = reac.calc_property(cea.ENTHALPY, w, np.array([T0] * 3)) / cea.R
    solver.solve(sol, w, pc_bar, [2.0], supar=[eps], iac=True, hc=hc)
    i_th, i_ex = 1, sol.num_pts - 1
    return dict(Tc_K=float(sol.T[0]), T_throat_K=float(sol.T[i_th]), T_exit_K=float(sol.T[i_ex]),
                cstar_ms=float(sol.c_star[i_th]), gamma_chamber=float(sol.gamma_s[0]),
                gamma_throat=float(sol.gamma_s[i_th]), gamma_exit=float(sol.gamma_s[i_ex]),
                MW=float(sol.MW[0]), Cf_opt=float(sol.coefficient_of_thrust[i_ex]),
                Isp_opt_s=float(sol.Isp[i_ex]) / G0, Isp_vac_s=float(sol.Isp_vacuum[i_ex]) / G0,
                p_exit_bar=float(sol.P[i_ex]), Mach_exit=float(sol.Mach[i_ex]))

def main():
    fa, fl, fb = P.PROPELLANT["AP"], P.PROPELLANT["AL"], P.PROPELLANT["HTPB"]
    cache = OUT / "cea_reference_results.json"
    try:
        design = run_cea(fa, fl, fb, P.PC_BAR, P.EPS_EXIT)
        source = "NASA cea (live run)"
        sweep = []
        for al in (0.0, 0.05, 0.10, 0.15, 0.18, 0.20):
            ap = 0.85 - al + 0.15 - 0.15  # keep binder fixed at 15 %: AP = 0.85 - Al
            ap = 1.0 - fb - al
            r = run_cea(ap, al, fb, P.PC_BAR, P.EPS_EXIT); r.update(al_frac=al, ap_frac=ap); sweep.append(r)
        pc_sweep = []
        for pc in (20, 30, 40, 50, 60, 70, 80):
            r = run_cea(fa, fl, fb, pc, P.EPS_EXIT); r.update(pc_bar=pc); pc_sweep.append(r)
        cache.write_text(json.dumps(dict(design=design, al_sweep=sweep, pc_sweep=pc_sweep), indent=2))
    except Exception as e:                                           # pragma: no cover
        if not cache.exists():
            raise SystemExit(f"NASA cea package not usable ({e}) and no cache present. Run: pip install cea")
        print(f"[WARN] live CEA unavailable ({type(e).__name__}: {e}); using cached reference results")
        d = json.loads(cache.read_text()); design, sweep, pc_sweep = d["design"], d["al_sweep"], d["pc_sweep"]
        source = "CACHED reference results (live CEA not available)"
    design["source"] = source
    (OUT / "cea_results.json").write_text(json.dumps(design, indent=2))
    with open(OUT / "cea_sweep.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["al_frac", "ap_frac", "Tc_K", "cstar_ms", "Isp_opt_s", "Isp_vac_s"])
        for r in sweep:
            w.writerow([r["al_frac"], round(r["ap_frac"], 3), round(r["Tc_K"], 1), round(r["cstar_ms"], 1),
                        round(r["Isp_opt_s"], 2), round(r["Isp_vac_s"], 2)])
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
        ax[0].plot([r["al_frac"] * 100 for r in sweep], [r["Isp_vac_s"] for r in sweep], "o-", label="Isp vac")
        ax[0].plot([r["al_frac"] * 100 for r in sweep], [r["Isp_opt_s"] for r in sweep], "s-", label="Isp (pe=pa)")
        ax[0].set_xlabel("Al content [wt %] (binder 15 %)"); ax[0].set_ylabel("s"); ax[0].grid(alpha=.3); ax[0].legend()
        ax[1].plot([r["pc_bar"] for r in pc_sweep], [r["Isp_opt_s"] for r in pc_sweep], "o-")
        ax[1].set_xlabel("Chamber pressure [bar]"); ax[1].set_ylabel("Isp (pe=pa) [s]"); ax[1].grid(alpha=.3)
        fig.suptitle(f"NASA CEA - AP/Al/HTPB, eps={P.EPS_EXIT}"); fig.tight_layout()
        fig.savefig(OUT / "cea_isp_vs_al.png", dpi=140)
    except Exception as e:
        print("plot skipped:", e)
    update_results("propulsion_cea", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in design.items()})
    print(f"[CEA] source: {source}")
    print(f"[CEA] Tc={design['Tc_K']:.0f} K  c*={design['cstar_ms']:.0f} m/s  gamma_e={design['gamma_exit']:.3f} "
          f"Isp_opt={design['Isp_opt_s']:.1f} s  Isp_vac={design['Isp_vac_s']:.1f} s  Cf_opt={design['Cf_opt']:.3f}")

if __name__ == "__main__":
    main()
