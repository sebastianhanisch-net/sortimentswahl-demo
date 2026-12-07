"""Erzeugt und prüft die gefrorenen Messtabellen (srt_tab_*.json).

    python tools/srt_make_tables.py                    # alle Tabellen neu rechnen und schreiben
    python tools/srt_make_tables.py --only mnl         # nur eine Tabelle (flaeche | mnl | fehler | regeln)
    python tools/srt_make_tables.py --check            # neu rechnen und mit den Dateien vergleichen (Zahlen auf 1e-6, Zählungen exakt)

Einzelrechnung, ein Rechenkern (OMP_NUM_THREADS=1 setzen). Laufzeit gesamt wenige Minuten."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import srt_constants as C  # noqa: E402
import srt_experiments as X  # noqa: E402
import srt_frozen as F  # noqa: E402


def build_flaeche() -> dict:
    rows = {}
    for family, beta_key in C.F_ROWS:
        t0 = time.time()
        rows[F.flaeche_key(family, beta_key)] = X.flaeche_row(family, beta_key)
        print(f"  flaeche {family} {beta_key}: {time.time() - t0:.0f} s", flush=True)
    return {
        "meta": {"basis": C.BASIS, "zweck_bewertung": C.P_FLAECHE_BEWERTUNG, "zweck_abstimmung": C.P_FLAECHE_ABSTIMMUNG,
                 "artikelzahlen": list(C.F_GRID_N), "flaechenanteile": list(C.F_TIGHT), "instanzen_je_zelle": C.F_REPS,
                 "instanzen_je_zeile": len(C.F_GRID_N) * len(C.F_TIGHT) * C.F_REPS, "abstimmung_je_zelle": C.F_REPS_ABSTIMMUNG},
        "zeilen": rows,
    }


def build_mnl() -> dict:
    haupt, q0s, marge = {}, {}, {}
    t0 = time.time()
    for n in C.M_GRID_N:
        for beta_key, beta in C.M_BETA.items():
            for sfac in C.M_GRID_SFAC:
                haupt[f"{n}|{beta_key}|{sfac}"] = X.mnl_cell(C.P_MNL_HAUPT, n, sfac, beta, 0.3, (0.3, 1.5), C.M_REPS)
        print(f"  mnl haupt n={n}: {time.time() - t0:.0f} s", flush=True)
    for beta_key, beta in C.M_BETA.items():
        for q0 in C.M_Q0_GRID:
            q0s[f"{beta_key}|{q0}"] = X.mnl_cell(C.P_MNL_Q0, C.M_SERIES_N, C.M_SERIES_SFAC, beta, q0, (0.3, 1.5), C.M_SERIES_REPS)
        print(f"  mnl q0 {beta_key}: {time.time() - t0:.0f} s", flush=True)
    for i, mr in enumerate(C.M_MARGE):
        marge[str(i)] = X.mnl_cell(C.P_MNL_MARGE, C.M_SERIES_N, C.M_SERIES_SFAC, (0.2, 0.9), 0.3, mr, C.M_SERIES_REPS)
    print(f"  mnl marge: {time.time() - t0:.0f} s", flush=True)
    spitze = {}
    for n, reps in C.M_SPITZE:
        spitze[str(n)] = X.spitze_row(n, reps)
        print(f"  mnl spitze n={n}: {time.time() - t0:.0f} s", flush=True)
    klassisch = X.klassisch_rows()
    print(f"  mnl klassisch: {time.time() - t0:.0f} s", flush=True)
    return {
        "meta": {"basis": C.BASIS, "instanzen_je_zelle": C.M_REPS, "reihen_instanzen": C.M_SERIES_REPS, "reihen_artikel": C.M_SERIES_N,
                 "reihen_flaeche_je_artikel": C.M_SERIES_SFAC, "u": C.M_U, "nichtkauf_hauptraster": 0.3},
        "haupt": haupt, "q0": q0s, "marge": marge, "spitze": spitze, "klassisch": klassisch,
    }


def build_regeln() -> dict:
    cells = {}
    for beta_key, beta in C.M_BETA.items():
        for sfac in C.M_GRID_SFAC:
            cells[f"{beta_key}|{sfac}"] = X.tune_mnl_rules(12, sfac, beta, 0.3)
    return {"meta": {"basis": C.BASIS, "artikel": 12, "nichtkauf": 0.3, "abstimmung_instanzen": C.M_RULE_REPS_TUNE, "bewertung_instanzen": C.M_RULE_REPS_EVAL}, "zellen": cells}


def build_fehler() -> dict:
    t0 = time.time()
    b14 = X.fehler_rows()
    print(f"  fehler b14: {time.time() - t0:.0f} s", flush=True)
    b15 = X.gemischt_rows()
    print(f"  fehler b15: {time.time() - t0:.0f} s", flush=True)
    return {"meta": {"basis": C.BASIS, "b14": {"artikel": C.FEHLER_N, "flaeche": C.FEHLER_S, "nichtkauf": C.FEHLER_Q0, "beta": list(C.FEHLER_BETA), "instanzen": C.FEHLER_REPS},
                     "b15": {"artikel": C.GEMISCHT_N, "flaechen": list(C.GEMISCHT_S), "instanzen_je_flaeche": C.GEMISCHT_REPS}},
            "b14": b14, "b15": b15}


BUILDERS = {"flaeche": build_flaeche, "mnl": build_mnl, "fehler": build_fehler, "regeln": build_regeln}


def differences(a, b, path="", tol=1e-6):
    """Liste der Unterschiede zweier verschachtelter Objekte (Zahlen mit Toleranz, alles andere exakt)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: fehlt auf einer Seite")
            else:
                out.extend(differences(a[k], b[k], f"{path}/{k}", tol))
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: Länge {len(a)} gegen {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out.extend(differences(x, y, f"{path}[{i}]", tol))
    elif isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        if a != b:
            out.append(f"{path}: {a!r} gegen {b!r}")
    elif isinstance(a, int) and isinstance(b, int):
        if a != b:
            out.append(f"{path}: {a} gegen {b}")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > tol * max(1.0, abs(a), abs(b)):
            out.append(f"{path}: {a} gegen {b}")
    elif a != b:
        out.append(f"{path}: {a!r} gegen {b!r}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=sorted(BUILDERS))
    ap.add_argument("--check", action="store_true", help="neu rechnen und mit der gespeicherten Datei vergleichen, nichts schreiben")
    args = ap.parse_args(argv)
    bad = 0
    for name in ([args.only] if args.only else list(BUILDERS)):
        print(f"{name} ...", flush=True)
        t0 = time.time()
        new = X._round(BUILDERS[name]())
        path = F.FILES[name]
        if args.check:
            old = json.loads(path.read_text(encoding="utf-8"))
            diff = differences(old, new)
            print(f"  {name}: {'gleich' if not diff else f'{len(diff)} Unterschiede'} ({time.time() - t0:.0f} s)")
            for d in diff[:20]:
                print("    ", d)
            bad += bool(diff)
        else:
            path.write_text(json.dumps(new, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"  {path.name} geschrieben ({time.time() - t0:.0f} s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
