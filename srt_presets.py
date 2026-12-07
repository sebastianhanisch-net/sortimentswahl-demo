"""Permalink (Begrenzen), Presets je Reiter und Zufalls-Seed-Knopf.

Alle Regler der Seitenleiste sind „ausblendbar“ (KEPT-Muster, DEMO-PLAYBOOK §3): die Regler eines Reiters werden nur gezeichnet, solange der
Reiter gewählt ist, und Streamlit löscht den Zustand nicht gezeichneter Regler. Permalink, Preset und Zufalls-Seed-Knopf legen ihre Werte darum
nur in `KEPT` ab; `seed_widget(key)` setzt den Zustand erst unmittelbar vor dem Zeichnen des Reglers."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import streamlit as st

import srt_constants as C


def _bool(text) -> bool:
    return str(text).strip().lower() in ("1", "true", "ja", "wahr")


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type | object
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    # Reiter 1
    "f_quelle": SettingSpec("fq", str, "zufall", options=tuple(C.F_QUELLE_LABEL)),
    "f_beta": SettingSpec("fb", str, "mittel", options=tuple(C.F_BETA)),
    "f_min": SettingSpec("fm", _bool, False, options=(False, True)),
    "f_n": SettingSpec("fn", int, C.F_DEFAULT_N, C.F_N_MIN, C.F_N_MAX),
    "f_tight": SettingSpec("ft", float, 0.5, options=C.F_TIGHT),
    "f_greedy": SettingSpec("fg", str, "sprung", options=tuple(C.F_GREEDY_LABEL)),
    "f_seed": SettingSpec("fs", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    # Reiter 2
    "m_quelle": SettingSpec("mq", str, "zufall", options=tuple(C.M_QUELLE_LABEL)),
    "m_n": SettingSpec("mn", int, C.M_DEFAULT_N, C.M_N_MIN, C.M_N_MAX),
    "m_flaeche": SettingSpec("mf", float, 1.75, options=C.M_FLAECHE),
    "m_beta": SettingSpec("mb", str, "0.2-0.9", options=tuple(C.M_BETA)),
    "m_q0": SettingSpec("mz", float, C.M_DEFAULT_Q0, C.M_Q0_MIN, C.M_Q0_MAX),
    "m_marge": SettingSpec("mm", int, 4, options=tuple(range(len(C.M_MARGE)))),
    "m_fehler_art": SettingSpec("ma", str, "beta_shift", options=C.FEHLER_ARTEN),
    "m_fehler_stufe": SettingSpec("ms", int, 1, 1, 3),
    "m_seed": SettingSpec("md", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
TAB_KEYS = {
    C.TAB_FLAECHE: ("f_quelle", "f_beta", "f_min", "f_n", "f_tight", "f_greedy", "f_seed"),
    C.TAB_SORTIMENT: ("m_quelle", "m_n", "m_flaeche", "m_beta", "m_q0", "m_marge", "m_fehler_art", "m_fehler_stufe", "m_seed"),
}
KEPT = {key: f"_kept_{key}" for key in SETTING_SPECS}
URL_TAB = "tab"
TAB_URL = {C.TAB_FLAECHE: "flaeche", C.TAB_SORTIMENT: "sortiment"}


def same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), abs_tol=1e-9)
        except (TypeError, ValueError):
            return False
    return a == b


def current(key: str):
    """Aktueller Wert eines Reglers: Zustand des gezeichneten Reglers, sonst der gemerkte, sonst der Standard."""
    return st.session_state.get(key, st.session_state.get(KEPT[key], SETTING_SPECS[key].default))


def init_session_state_defaults():
    if C.TABS and "tab_select" not in st.session_state:
        st.session_state["tab_select"] = C.DEFAULT_TAB


def seed_widget(key: str):
    """Unmittelbar vor dem Zeichnen eines Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-) Wert."""
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(KEPT[key], SETTING_SPECS[key].default)


def remember(key: str, value):
    st.session_state[KEPT[key]] = value


def bounds(key: str):
    spec = SETTING_SPECS[key]
    return spec.lo, spec.hi


def _snap(spec: SettingSpec, value):
    """Wert auf Reglergrenzen begrenzen bzw. auf eine erlaubte Option einrasten; None, wenn nichts passt."""
    if spec.options is not None:
        for o in spec.options:
            if same(o, value):
                return o
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen (nur in KEPT; der Reiter in `tab_select`), auf Grenzen bzw. Optionen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    if URL_TAB in qp:
        for tab, code in TAB_URL.items():
            if qp[URL_TAB] == code:
                st.session_state["tab_select"] = tab
    for key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = _snap(spec, spec.caster(qp[spec.url_param]))
            except (ValueError, TypeError):
                continue
            if value is not None:
                st.session_state[KEPT[key]] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(tab: str):
    """Die Adresszeile spiegelt Reiter und aktuelle Einstellungen des gewählten Reiters."""
    try:
        st.query_params[URL_TAB] = TAB_URL[tab]
        for key in TAB_KEYS[tab]:
            st.query_params[SETTING_SPECS[key].url_param] = str(current(key))
    except Exception:
        pass


def preset_value(tab: str, name: str, key: str):
    return C.PRESETS[tab][name].get(key, SETTING_SPECS[key].default)


def apply_preset(tab: str, name: str):
    for key in TAB_KEYS[tab]:
        st.session_state[KEPT[key]] = preset_value(tab, name, key)
        st.session_state.pop(key, None)   # der Regler nimmt den Wert aus KEPT, sobald er gezeichnet wird


def aktives_preset(tab: str):
    """Name des Presets des Reiters, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler des Reiters (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert)."""
    for name in C.PRESETS[tab]:
        if all(same(current(key), preset_value(tab, name, key)) for key in TAB_KEYS[tab]):
            return name
    return None


def sidebar_presets(tab: str):
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario für den gewählten Reiter laden:")
    aktiv = aktives_preset(tab)
    for name in C.PRESETS[tab]:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(tab, name), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed(key: str):
    value = random.randint(0, C.SEED_MAX)
    st.session_state[KEPT[key]] = value
    st.session_state.pop(key, None)


# ------------------------------------------------------------------ Regler (alle mit KEPT)
def kept_slider(label: str, key: str, step=None, help=None, disabled: bool = False):
    seed_widget(key)
    lo, hi = bounds(key)
    kwargs = {"step": step} if step is not None else {}
    value = st.slider(label, lo, hi, key=key, help=help, disabled=disabled, **kwargs)
    remember(key, value)
    return value


def kept_select_slider(label: str, key: str, format_func=str, help=None, disabled: bool = False):
    seed_widget(key)
    value = st.select_slider(label, options=list(SETTING_SPECS[key].options), key=key, format_func=format_func, help=help, disabled=disabled)
    remember(key, value)
    return value


def kept_selectbox(label: str, key: str, format_func=str, help=None, disabled: bool = False):
    seed_widget(key)
    value = st.selectbox(label, list(SETTING_SPECS[key].options), key=key, format_func=format_func, help=help, disabled=disabled)
    remember(key, value)
    return value


def kept_toggle(label: str, key: str, help=None, disabled: bool = False):
    seed_widget(key)
    value = st.toggle(label, key=key, help=help, disabled=disabled)
    remember(key, value)
    return value


def kept_seed_input(label: str, key: str, disabled: bool = False):
    seed_widget(key)
    lo, hi = bounds(key)
    value = st.number_input(label, lo, hi, key=key, step=1, disabled=disabled)
    remember(key, int(value))
    return int(value)
