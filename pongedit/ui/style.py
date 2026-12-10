"""Palette de l'interface (thèmes sombre / clair / marbre) et helpers de widgets.

Trois thèmes, mêmes jetons :
  - « dark »   : l'interface d'origine, bleu nuit, à plat (suit macOS tant que rien n'est choisi) ;
  - « light »  : son pendant clair ;
  - « marble » : marbre noir (photo, veines atténuées), filets d'or, ivoire, titres en serif
                 (même charte que Cockpit et Jarvis Terminal).
`UI` contient les jetons du thème actif et est mis à jour EN PLACE par `apply_theme_name()`
(les modules l'importent par référence). Les feuilles de style locales enregistrées via
`themed()` sont ré-appliquées par `restyle_registered()` lors d'un changement de thème.
Les incrustations vidéo (HUD, bandeaux) utilisent `UI_DARK` : elles ne changent pas avec le thème.
"""

from PySide6.QtWidgets import QVBoxLayout, QLabel, QFrame


# ── Palettes (design system) ─────────────────────────────────────────────────
# Mêmes clés dans les trois thèmes. Les jetons « tl_* » servent au dessin de la
# timeline (QColor, format #AARRGGBB).

UI_DARK = {
    "bg":      "#0B0E14",
    "surface": "#141821",
    "raised":  "#1A1F2B",
    "border":  "#232936",
    "text":    "#FFFFFF",   # blanc franc : l'ancien #E6E9EF paraissait gris
    "muted":   "#8B93A5",
    "dim":     "#6B7387",
    "faint":   "#4B5366",
    "accent":  "#4F8DFF",
    "p1":      "#386CD4",   # = OV_P1 du rendu final (export/cards.py)
    "p2":      "#DE6842",   # = OV_P2
    "danger":  "#F0525A",
    "success": "#3DDC97",
    "gold":    "#F5C542",
    "warn":    "#F5C542",
    # Survol / états
    "hover":          "#222838",
    "border_hover":   "#2E3648",
    "selected":       "#182642",
    "on_accent":      "#0B0E14",
    "on_player":      "#0B0E14",
    "accent_hover":   "#6AA0FF",
    "accent_pressed": "#3B74E0",
    "accent_dis_bg":  "#2A3A5C",
    "accent_dis_fg":  "#7C8CAB",
    "danger_bg":      "#3A1518",
    "danger_edge":    "#4A1B1F",
    "danger_pressed": "#2A0E10",
    "danger_text":    "#F58A90",
    "danger_soft":    "#FBB4B8",
    "success_bg":     "#0F3B2C",
    "success_edge":   "#1B5A43",
    # Rotation (violet)
    "rot":            "#B08CFF",
    "rot_bg":         "#2A1F4D",
    "rot_fg":         "#C9B8FF",
    "rot_edge":       "#372A63",
    "rot_fg_hover":   "#EDE8FF",
    "rot_on":         "#7A5BE0",
    "rot_on_hover":   "#8B6CF6",
    "rot_on_fg":      "white",
    # Timeline (dessin)
    "tl_mid":       "#0EFFFFFF",
    "tl_cut":       "#66F0525A",
    "tl_live_cut":  "#A0F0525A",
    "tl_reject":    "#78000000",
    "tl_hatch":     "#1CFFFFFF",
    "tl_played":    "#164F8DFF",
    "tl_hover":     "#46FFFFFF",
    "tl_tc_bg":     "#BE0B1120",
    "tl_tc_fg":     "#8B93A5",
    # Jetons ajoutés depuis (utilisés par les thèmes ; mêmes valeurs d'usage que l'original)
    "p1_text":      "#6C9BF2",   # P1/P2 en TEXTE : un peu plus clairs que les couleurs de rendu
    "p2_text":      "#F08A66",
    "tl_bg":        "#141821",   # fond de la timeline (= surface)
    "field":        "#1A1F2B",   # fond des champs (= raised)
    "popup":        "#1A1F2B",   # menus déroulants, infobulles (opaques)
    "veil":         "#0B0E14",   # fond des boîtes de dialogue
    "serif":        "",          # famille serif des titres (marbre seulement)
    # ── Moniteur (écran + barre de lecture) : un seul objet sombre, quel que soit le thème ──
    "plate":           "#07090D",
    "plate_line":      "#232A39",
    "plate_sep":       "#1C212C",
    "plate_text":      "#FFFFFF",
    "plate_muted":     "#8B93A5",
    "plate_faint":     "#646D82",
    "plate_btn":       "#1A1F2B",
    "plate_btn_hover": "#232A39",
    "plate_btn_line":  "#323A4C",
    "plate_success":   "#3DDC97",
    "plate_danger":    "#F0525A",
    # ── Plaques, segment de mode, touches, menus ──
    "panel":           "#141821",
    "panel_line":      "#232936",
    "seg_track":       "#141821",
    "seg_on":          "#232A39",
    "seg_on_line":     "#323A4C",
    "seg_on_text":     "#FFFFFF",
    "key_bg":          "#1A1F2B",
    "key_line":        "#323A4C",
    "popup_line":      "#323A4C",
    "popup_hover":     "#232A39",
    "scrim":           "#80040507",
    # ── Timeline : règle + piste ──
    "lane":            "#0E121A",
    "lane_line":       "#232936",
    "tl_tick":         "#384053",
    "tl_tick_major":   "#8C8B93A5",
    "tl_label":        "#8B93A5",
    "tl_cut_hatch":    "#578B93A5",
    "tl_live":         "#26F0525A",
}

UI_LIGHT = {
    "bg":      "#EEF1F6",
    "surface": "#F8F9FC",
    "raised":  "#FFFFFF",
    "border":  "#D6DBE4",
    "text":    "#1A1F2B",
    "muted":   "#5B6475",
    "dim":     "#646C7E",
    "faint":   "#8A92A3",
    "accent":  "#2563D9",
    "p1":      "#2F5FC4",
    "p2":      "#C4532F",
    "danger":  "#C2303A",
    "success": "#0B7A50",
    "gold":    "#D99A00",
    "warn":    "#8A5D00",
    "hover":          "#F0F3F8",
    "border_hover":   "#BEC5D2",
    "selected":       "#DCE7FB",
    "on_accent":      "#FFFFFF",
    "on_player":      "#FFFFFF",
    "accent_hover":   "#3A74E6",
    "accent_pressed": "#1D52BA",
    "accent_dis_bg":  "#C9D6EE",
    "accent_dis_fg":  "#6F7F9C",
    "danger_bg":      "#FBE4E6",
    "danger_edge":    "#F0C3C7",
    "danger_pressed": "#F6CFD3",
    "danger_text":    "#B42630",
    "danger_soft":    "#9E1F29",
    "success_bg":     "#DDF4EA",
    "success_edge":   "#A6DCC4",
    "rot":            "#7447D6",
    "rot_bg":         "#EEE8FD",
    "rot_fg":         "#5B34B8",
    "rot_edge":       "#D8CCF7",
    "rot_fg_hover":   "#46238F",
    "rot_on":         "#7A5BE0",
    "rot_on_hover":   "#6A4AD4",
    "rot_on_fg":      "white",
    "tl_mid":       "#14000000",
    "tl_cut":       "#4AE5484F",
    "tl_live_cut":  "#99E5484F",
    "tl_reject":    "#2E1A1F2B",
    "tl_hatch":     "#38000000",
    "tl_played":    "#1A2563D9",
    "tl_hover":     "#591A1F2B",
    "tl_tc_bg":     "#E6FFFFFF",
    "tl_tc_fg":     "#5B6475",
    "p1_text":      "#2F5FC4",
    "p2_text":      "#C4532F",
    "tl_bg":        "#F8F9FC",
    "field":        "#FFFFFF",
    "popup":        "#FFFFFF",
    "veil":         "#EEF1F6",
    "serif":        "",
    # Le moniteur reste sombre en thème clair (comme un écran) : sa barre de lecture aussi.
    "plate":           "#16191F",
    "plate_line":      "#16191F",
    "plate_sep":       "#262A33",
    "plate_text":      "#F4F5F7",
    "plate_muted":     "#9EA5B2",
    "plate_faint":     "#717888",
    "plate_btn":       "#22262F",
    "plate_btn_hover": "#2C313B",
    "plate_btn_line":  "#3A404D",
    "plate_success":   "#3DDC97",
    "plate_danger":    "#F0525A",
    "panel":           "#FFFFFF",
    "panel_line":      "#D6DBE4",
    "seg_track":       "#E4E8EF",
    "seg_on":          "#FFFFFF",
    "seg_on_line":     "#C9CFDA",
    "seg_on_text":     "#1A1F2B",
    "key_bg":          "#FFFFFF",
    "key_line":        "#C9CFDA",
    "popup_line":      "#D6DBE4",
    "popup_hover":     "#EEF1F6",
    "scrim":           "#4D1A1F2B",
    "lane":            "#F3F5F9",
    "lane_line":       "#DCE0E8",
    "tl_tick":         "#C9CED8",
    "tl_tick_major":   "#8A92A3",
    "tl_label":        "#5B6475",
    "tl_cut_hatch":    "#735B6475",
    "tl_live":         "#24C2303A",
}

# Marbre : surfaces en voiles translucides (#AARRGGBB, valables en QSS comme en QColor) posés
# sur la photo de marbre peinte derrière la fenêtre (cf. ui/backdrop.py). Ivoire #EFE9DD,
# or #C9A45C, encre #1C1814, vert = OK, rouge brique = alerte. P1/P2 : ardoise et bordeaux (interface seulement, l'export garde ses couleurs).
UI_MARBLE = {
    "bg":      "#0B0B0D",
    "surface": "#B8121114",
    "raised":  "#CC1A181B",
    "border":  "#70C9A45C",
    "text":    "#EFE9DD",
    "muted":   "#B9B1A3",
    "dim":     "#9F9788",
    "faint":   "#8C8476",
    "accent":  "#C9A45C",
    "p1":      "#5F7FA3",   # bleu ardoise (l'export garde OV_P1/OV_P2 : seule l'interface change)
    "p2":      "#A8483F",   # bordeaux
    "danger":  "#E07A6F",
    "success": "#6FCF97",
    "gold":    "#E8B04B",
    "warn":    "#E8B04B",
    "hover":          "#2EC9A45C",
    "border_hover":   "#B3E3C887",
    "selected":       "#33C9A45C",
    "on_accent":      "#1C1814",
    "on_player":      "#EFE9DD",
    "accent_hover":   "#E3C887",
    "accent_pressed": "#B8914A",
    "accent_dis_bg":  "#3A3226",
    "accent_dis_fg":  "#8C8476",
    "danger_bg":      "#4D2B1614",
    "danger_edge":    "#99E07A6F",
    "danger_pressed": "#33150C0B",
    "danger_text":    "#F2B0A8",
    "danger_soft":    "#F7CEC8",
    "success_bg":     "#3D14281C",
    "success_edge":   "#996FCF97",
    "rot":            "#C98F6B",   # cuivre
    "rot_bg":         "#33C98F6B",
    "rot_fg":         "#E6C2A6",
    "rot_edge":       "#80C98F6B",
    "rot_fg_hover":   "#F6E3D4",
    "rot_on":         "#8E5F3F",
    "rot_on_hover":   "#A56F4A",
    "rot_on_fg":      "#EFE9DD",
    "tl_mid":       "#14EFE9DD",
    "tl_cut":       "#66E07A6F",
    "tl_live_cut":  "#A0E07A6F",
    "tl_reject":    "#78000000",
    "tl_hatch":     "#1CEFE9DD",
    "tl_played":    "#26C9A45C",
    "tl_hover":     "#46EFE9DD",
    "tl_tc_bg":     "#C80B0B0D",
    "tl_tc_fg":     "#B9B1A3",
    "p1_text":      "#9DB6D2",
    "p2_text":      "#D98E80",
    "tl_bg":        "#E00B0B0D",
    "field":        "#A60B0B0D",
    "popup":        "#1A181B",
    "veil":         "#121114",
    "serif":        '"Baskerville", "Didot", "Georgia", "Times New Roman", serif',
    # Moniteur et plaques : opaques (zones de lecture), filets d'or.
    "plate":           "#0D0C0E",
    "plate_line":      "#5CC9A45C",
    "plate_sep":       "#33C9A45C",
    "plate_text":      "#EFE9DD",
    "plate_muted":     "#B9B1A3",
    "plate_faint":     "#8C8476",
    "plate_btn":       "#1B181C",
    "plate_btn_hover": "#262126",
    "plate_btn_line":  "#73C9A45C",
    "plate_success":   "#6FCF97",
    "plate_danger":    "#E07A6F",
    "panel":           "#141216",
    "panel_line":      "#38C9A45C",
    "seg_track":       "#141216",
    "seg_on":          "#262126",
    "seg_on_line":     "#73C9A45C",
    "seg_on_text":     "#E3C887",
    "key_bg":          "#1B181C",
    "key_line":        "#73C9A45C",
    "popup_line":      "#73C9A45C",
    "popup_hover":     "#2A2529",
    "scrim":           "#80040405",
    "lane":            "#100F11",
    "lane_line":       "#38C9A45C",
    "tl_tick":         "#6BC9A45C",
    "tl_tick_major":   "#8CB9B1A3",
    "tl_label":        "#9F9788",
    "tl_cut_hatch":    "#47B9B1A3",
    "tl_live":         "#26E07A6F",
}

assert UI_DARK.keys() == UI_LIGHT.keys() == UI_MARBLE.keys()

THEMES = {"dark": UI_DARK, "light": UI_LIGHT, "marble": UI_MARBLE}
THEME_ORDER = ("dark", "light", "marble")      # ordre du bouton de la barre d'outils
THEME_LABELS = {"dark": "sombre", "light": "clair", "marble": "marbre"}

# Palette active (mutée en place). Sombre par défaut.
UI = dict(UI_DARK)
_current = {"theme": "dark"}


def theme_name() -> str:
    return _current["theme"]


def is_marble() -> bool:
    return _current["theme"] == "marble"


def is_dark() -> bool:
    """Vrai pour tout thème à fond sombre (sombre et marbre)."""
    return _current["theme"] != "light"


def system_prefers_dark() -> bool:
    """Thème du système (Qt ≥ 6.5). Inconnu (ex. offscreen) → sombre."""
    try:
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtCore import Qt
        scheme = QGuiApplication.styleHints().colorScheme()
        return scheme != Qt.ColorScheme.Light
    except Exception:
        return True


def preferred_theme() -> str:
    """Thème voulu : variable PONGEDIT_THEME (tests), sinon choix mémorisé (bouton de la barre
    d'outils), sinon thème du système."""
    import os
    v = os.environ.get("PONGEDIT_THEME", "")
    if v in THEMES:
        return v
    try:
        from PySide6.QtCore import QSettings
        v = QSettings("PongEdit", "PongEdit").value("theme", "")
        if v in THEMES:
            return v
    except Exception:
        pass
    return "dark" if system_prefers_dark() else "light"


def save_theme_choice(name: str):
    try:
        from PySide6.QtCore import QSettings
        QSettings("PongEdit", "PongEdit").setValue("theme", name)
    except Exception:
        pass


def next_theme(name: str | None = None) -> str:
    cur = name or _current["theme"]
    return THEME_ORDER[(THEME_ORDER.index(cur) + 1) % len(THEME_ORDER)]


def apply_theme_name(name: str) -> bool:
    """Met `UI` à jour EN PLACE. Renvoie True si le thème a changé."""
    if name not in THEMES:
        name = "dark"
    changed = name != _current["theme"]
    _current["theme"] = name
    UI.clear()
    UI.update(THEMES[name])
    return changed


# ── Feuilles de style dépendant du thème ─────────────────────────────────────
# widget → fonction qui construit sa feuille de style à partir de UI.
_THEMED: dict[int, tuple[object, object]] = {}


def themed(widget, make_css):
    """Applique `make_css()` au widget et le ré-applique à chaque changement de thème."""
    widget.setStyleSheet(make_css())
    _THEMED[id(widget)] = (widget, make_css)
    return widget


def restyle_registered():
    try:
        from shiboken6 import isValid
    except Exception:          # pragma: no cover
        isValid = lambda _w: True
    for key, (w, make_css) in list(_THEMED.items()):
        try:
            if not isValid(w):
                raise RuntimeError
            w.setStyleSheet(make_css())
        except RuntimeError:
            _THEMED.pop(key, None)


# ── Helpers ───────────────────────────────────────────────────────────────────

def serif_css() -> str:
    """Famille serif des titres (marbre) ; vide dans les autres thèmes."""
    return f"font-family:{UI['serif']};" if UI["serif"] else ""


def pane_bg() -> str:
    """Fond des volets : plein en sombre / clair, transparent en marbre (la photo se voit)."""
    return "transparent" if is_marble() else UI["bg"]


def _sep():
    f = QFrame(); f.setFrameShape(QFrame.HLine)
    f.setFixedHeight(1)
    themed(f, lambda: f"background:{UI['border']};border:none;"); return f

def _section(text):
    lbl = QLabel(text.upper())
    lbl.setObjectName("sectionTitle")
    return lbl

def _field_label(text, min_w=0):
    lbl = QLabel(text)
    lbl.setObjectName("fieldLabel")
    if min_w:
        lbl.setMinimumWidth(min_w)
    return lbl

def _card(title: str | None = None, spacing: int = 8) -> tuple[QFrame, QVBoxLayout]:
    """Carte de section du panneau latéral : surface arrondie + titre discret."""
    f = QFrame()
    f.setObjectName("card")
    v = QVBoxLayout(f)
    v.setContentsMargins(12, 10, 12, 12)
    v.setSpacing(spacing)
    if title:
        v.addWidget(_section(title))
    return f, v
