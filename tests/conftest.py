"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

import srt_constants as C  # noqa: E402
import srt_instance as I  # noqa: E402
import srt_rng  # noqa: E402,F401


@pytest.fixture
def h3():
    """Handbeispiel H3 (Brot, Müsli, Aufstrich): Instanz und Attraktivitätstabelle V[j, s]."""
    inst = {"m": np.array(C.H3_M, float), "v0": float(C.H3_V0), "S": C.H3_S, "n": 3, "u": C.H3_U}
    return inst, np.array(C.H3_V, float)


def mini_sep(seed: int, n: int = 5, family: str = "A", tight: float = 0.5, beta=(0.3, 0.8)) -> dict:
    """Kleine separable Instanz (Aufzählung möglich)."""
    return I.gen_sep(I.stream(C.BASIS, 900, seed, n), n, tight, beta, family)


def mini_mnl(seed: int, n: int = 6, sfac: float = 1.5, q0: float = 0.3, u: int = 3, beta=(0.2, 0.9), m_rng=(0.3, 1.5)) -> dict:
    """Kleine MNL-Instanz (Aufzählung möglich)."""
    import srt_experiments as X
    return I.gen_mnl(I.stream(C.BASIS, 901, seed, n), n, X.flaeche_S(n, sfac), beta, q0, u=u, m_rng=m_rng)
