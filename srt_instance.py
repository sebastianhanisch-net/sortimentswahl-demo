"""Instanzen: erfundene Filiale, ein Regalabschnitt (alle Zahlen sind Modellannahmen, keine Handelsdaten).

Zufall nur über SplitMix64 (`srt_rng.py`); Exponentialfunktion und Potenz über `decimal` (45 Stellen, einmal auf double gerundet), damit
Instanzen und Potenztabellen auf jeder Plattform dieselben Bits haben (`math.exp`/`pow` kommen aus der C-Bibliothek und weichen in der
letzten Binärstelle ab, DEMO-PLAYBOOK §5).

Zwei Instanzfamilien:
  * separabel (Reiter 1): Artikel i verkauft bei s Facings a_i * s^beta_i Stück, Deckungsbeitrag m_i * a_i * s^beta_i;
  * MNL (Reiter 2): Attraktivität V_j(s) = v_j * s^beta_j, Nichtkauf-Gewicht v0, Marge m_j.
"""

from __future__ import annotations

import decimal
from functools import lru_cache

import numpy as np

from srt_rng import MASK, SplitMix64

_CTX = decimal.Context(prec=45)


@lru_cache(maxsize=4096)
def _ln(x: float) -> decimal.Decimal:
    return _CTX.ln(decimal.Decimal(x))


def exact_exp(x: float) -> float:
    """e^x auf jeder Plattform bitgleich (praktisch auf das nächste double gerundet)."""
    return float(_CTX.exp(decimal.Decimal(x)))


def exact_pow(x: float, beta: float) -> float:
    """x^beta für x > 0 über exp(beta * ln x) in 45 Stellen, bitgleich auf jeder Plattform."""
    return float(_CTX.exp(_CTX.multiply(decimal.Decimal(beta), _ln(float(x)))))


def power_table(beta, smax: int) -> np.ndarray:
    """Zeile i: s^beta_i für s = 0..smax (s = 0 ergibt 0)."""
    out = np.zeros((len(beta), smax + 1))
    for i, b in enumerate(beta):
        for s in range(1, smax + 1):
            out[i, s] = exact_pow(float(s), float(b))
    return out


def stream(*parts: int) -> SplitMix64:
    """Eigener Zufallsstrom je Zweck: aus einer Liste ganzer Zahlen (Zufalls-Seed, Zweck, Zelle, Wiederholung) abgeleitet, ohne hash()."""
    rng = SplitMix64(int(parts[0]) & MASK)
    for p in parts[1:]:
        rng = SplitMix64(rng.next_u64() ^ (((int(p) + 1) * 0xD6E8FEB86659FD93) & MASK))
    return rng


def uniform(rng: SplitMix64, lo: float, hi: float, n: int) -> np.ndarray:
    return np.array([lo + (hi - lo) * rng.random() for _ in range(n)])


def lognormal(rng: SplitMix64, sigma: float, n: int) -> np.ndarray:
    return np.array([exact_exp(sigma * rng.normal()) for _ in range(n)])


def integers(rng: SplitMix64, lo: int, hi: int, n: int) -> np.ndarray:
    """Ganzzahlen in lo..hi (beide inklusive)."""
    return np.array([lo + rng.below(hi - lo + 1) for _ in range(n)], dtype=int)


# ------------------------------------------------------------------ separabel (Reiter 1)
def gen_sep(rng: SplitMix64, n: int, tight: float, beta_rng, family: str) -> dict:
    """Familie A: ab 1 Facing führbar, Obergrenze u_i = 4 bis 8. Familie B: Mindestpräsentation l_i in {1, 2, 3}, Obergrenze l_i + 2 bis l_i + 6.
    Fläche S = Anteil `tight` der Summe aller Obergrenzen (mindestens die kleinste Mindestpräsentation)."""
    a = lognormal(rng, 0.8, n)
    m = uniform(rng, 0.3, 1.5, n)
    beta = uniform(rng, beta_rng[0], beta_rng[1], n)
    if family == "A":
        low = np.ones(n, int)
        up = integers(rng, 4, 8, n)
    else:
        low = integers(rng, 1, 3, n)
        up = low + integers(rng, 2, 6, n)
    S = max(int(round(tight * int(up.sum()))), int(low.min()))
    return {"a": a, "m": m, "beta": beta, "l": low, "u": up, "S": S, "n": n}


# ------------------------------------------------------------------ MNL (Reiter 2)
def gen_mnl(rng: SplitMix64, n: int, S: int, beta_rng, q0: float, u: int = 5, sigma_v: float = 0.7, m_rng=(0.3, 1.5)) -> dict:
    """Attraktivität V_j(s) = v_j * s^beta_j, Marge m_j, Nichtkauf-Gewicht v0.

    v0 ist über q0 gesetzt: Im Gleichverteilungsplan mit reellen Facings S/n je Artikel kauft der Anteil q0 nichts:
    v0 = q0 / (1 - q0) * Summe_j v_j * (S/n)^beta_j."""
    v = lognormal(rng, sigma_v, n)
    m = uniform(rng, m_rng[0], m_rng[1], n)
    beta = uniform(rng, beta_rng[0], beta_rng[1], n)
    mean_facings = S / n
    v0 = q0 / (1.0 - q0) * sum(float(v[j]) * exact_pow(mean_facings, float(beta[j])) for j in range(n))
    return {"v": v, "m": m, "beta": beta, "v0": v0, "n": n, "S": S, "u": u, "q0": q0}
