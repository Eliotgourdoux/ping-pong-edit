"""Arrondis continus (squircle, façon Apple) pour Qt.

Le `border-radius` des feuilles de style est un quart de cercle : la courbure saute de 0 à 1/r
à la jonction avec le côté droit. Ici, les coins sont tracés à la main (algorithme de
figma-squircle, cornerSmoothing 0,6) :

- `squircle_path(rect, r)` : le tracé, pour les peintures maison (liste d'actions, options d'export) ;
- `SquircleFilter` : filtre d'événements global qui peint le fond et le bord des boutons, champs,
  listes déroulantes, cartes, groupes segmentés et pastilles avec ce tracé, avant que Qt dessine
  le texte. Les feuilles de style passent d'abord par `squircle_qss()`, qui rend ces fonds et
  ces bords transparents (le filtre prend le relais ; les marges de la boîte ne bougent pas).
"""
from __future__ import annotations

import math
import re

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QComboBox, QLineEdit,
                               QListWidget, QPushButton, QWidget)

SMOOTHING = 0.6

# Un seul jeu de rayons pour toute l'appli (concentriques : groupe 11 = segment 8 + marge 3).
R_CARD = 12
R_CONTROL = 10
R_GROUP = 11
R_SEG = 8
# Moniteur, timeline et menus (concentriques : plaque 14 − marge 8 = image 6 ; menu 12 − 6 = ligne 6).
R_PANEL = 14
R_SHEET = 16
R_IMAGE = 6
R_ITEM = 6
R_BTN = 9
R_KEY = 5


def _corner_params(r: float, smoothing: float, budget: float):
    p = (1 + smoothing) * r
    smoothing = min(smoothing, budget / r - 1)
    p = min(p, budget)
    arc_measure = 90 * (1 - smoothing)
    arc_len = math.sin(math.radians(arc_measure / 2)) * r * math.sqrt(2)
    alpha = (90 - arc_measure) / 2
    p3p4 = r * math.tan(math.radians(alpha / 2))
    beta = 45 * smoothing
    c = p3p4 * math.cos(math.radians(beta))
    d = c * math.tan(math.radians(beta))
    b = (p - arc_len - c - d) / 3
    a = 2 * b
    return a, b, c, d, p, arc_len, beta, arc_measure


def squircle_path(rect, radius: float, smoothing: float = SMOOTHING) -> QPainterPath:
    """Rectangle à coins continus. `rect` : QRect ou QRectF. Un rayon qui dépasse la moitié du
    petit côté est ramené à celui-ci (pilule)."""
    rect = QRectF(rect)
    w, h = rect.width(), rect.height()
    r = min(radius, w / 2, h / 2)
    path = QPainterPath()
    if r <= 0.5:
        path.addRect(rect)
        return path
    a, b, c, d, p, arc_len, beta, arc_measure = _corner_params(r, smoothing, min(w, h) / 2)

    # Arc central : cubique approchant un arc de cercle de `arc_measure` degrés.
    th = math.radians(arc_measure)
    k = 4 / 3 * math.tan(th / 4) * r
    t0 = math.radians(beta)
    t1 = math.radians(90 - beta)
    s = (a + b + c, d)                                  # début de l'arc (repère local)
    e = (s[0] + arc_len, s[1] + arc_len)                # fin de l'arc
    arc = ((s[0] + k * math.cos(t0), s[1] + k * math.sin(t0)),
           (e[0] - k * math.cos(t1), e[1] - k * math.sin(t1)), e)
    # Coin « haut droit » dans son repère local : x le long du côté, y vers l'intérieur,
    # origine au point où le coin commence sur le côté.
    segs = [
        ((a, 0), (a + b, 0), (a + b + c, d)),
        arc,
        ((e[0] + d, e[1] + c), (e[0] + d, e[1] + b + c), (e[0] + d, e[1] + a + b + c)),
    ]

    x0, y0, x1, y1 = rect.left(), rect.top(), rect.right(), rect.bottom()
    # (point de départ du coin, vecteur le long du côté, vecteur vers l'intérieur)
    corners = [
        ((x1 - p, y0), (1, 0), (0, 1)),      # haut droit
        ((x1, y1 - p), (0, 1), (-1, 0)),     # bas droit
        ((x0 + p, y1), (-1, 0), (0, -1)),    # bas gauche
        ((x0, y0 + p), (0, -1), (1, 0)),     # haut gauche
    ]
    path.moveTo(x0 + p, y0)
    for (sx, sy), u, v in corners:
        path.lineTo(sx, sy)
        for cp1, cp2, end in segs:
            def m(pt):
                return QPointF(sx + pt[0] * u[0] + pt[1] * v[0], sy + pt[0] * u[1] + pt[1] * v[1])
            path.cubicTo(m(cp1), m(cp2), m(end))
    path.closeSubpath()
    return path


# ── Feuilles de style ────────────────────────────────────────────────────────────────────────

_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_COMMENT = re.compile(r"/\*.*?\*/", re.S)
# Éléments que le filtre peint lui-même (cartes, pastilles, groupes, boutons, champs, listes).
_SEL = re.compile(r"^\s*(QFrame#card|QLabel#badge|QWidget#segGroup|QPushButton|QLineEdit|QSpinBox"
                  r"|QDoubleSpinBox|QComboBox|QListWidget)\b")
_RADIUS = re.compile(r"border-radius\s*:\s*[^;]+;?")
_BG = re.compile(r"(?<![-\w])background\s*:\s*[^;]+;")
_BORDER = re.compile(r"(?<![-\w])border(?:-color)?\s*:\s*(?:1px solid )?[^;]+;")


def squircle_qss(css: str) -> str:
    """Rend transparents fond, bord et rayon des règles que le filtre repeint ; le texte, les
    marges et l'épaisseur du bord (1 px) restent ceux de la feuille."""
    css = _COMMENT.sub("", css)

    def fix(m):
        sels, body = m.group(1), m.group(2)
        if "::" in sels or "QAbstractItemView" in sels:
            return m.group(0)
        if not all(_SEL.match(x) for x in sels.split(",") if x.strip()):
            return m.group(0)
        body = _RADIUS.sub("border-radius:0;", body)
        body = _BG.sub("background:transparent;", body)
        body = _BORDER.sub(lambda b: "border-color:transparent;" if "border-color" in b.group(0)
                           else ("border:1px solid transparent;" if "1px solid" in b.group(0)
                                 else b.group(0)), body)
        return f"{sels}{{{body}}}"

    return _RULE.sub(fix, css)


# ── Couleurs par état (miroir des règles de main_window._apply_styles) ───────────────────────

def _box_colors(name: str):
    """(fond, bord) des cartes, groupes segmentés et pastilles, selon le thème actif."""
    from pongedit.ui.style import UI, is_marble
    if name == "card":
        return UI["surface"], UI["border"]
    if name == "segGroup":
        return (UI["field"] if is_marble() else UI["raised"]), UI["border"]
    return UI["raised"], UI["border"]       # badge


def _button_colors(w: QPushButton):
    """(fond, bord) d'un bouton selon sa variante et son état ; None = rien à peindre."""
    from pongedit.ui.style import UI, is_marble
    m = is_marble()
    v = w.property("variant")
    off, hov, down, chk = (not w.isEnabled()), w.underMouse(), w.isDown(), w.isChecked()
    if v == "primary":
        if off:
            return UI["accent_dis_bg"], (UI["border"] if m else None)
        if down:
            return UI["accent_pressed"], ("#8E6E33" if m else None)
        if m:
            return (("#F2DDA6", "#C9A45C") if hov else ("#E8CF92", "#B8914A")), "#8E6E33"
        return (UI["accent_hover"] if hov else UI["accent"]), None
    if v == "danger":
        edge = UI["danger_edge"] if m else UI["danger_bg"]
        if down:
            return UI["danger_pressed"], edge
        return (UI["danger_bg"] if hov else None), edge
    if v == "ghost":
        if down:
            return UI["surface"], UI["border"]
        return ((UI["hover"] if m else UI["raised"]) if hov else None), UI["border"]
    if v == "toolbar":
        if chk and w.objectName() == "hlBtn":
            return UI["success_bg"], UI["success_edge"]
        if chk:
            return UI["danger_bg"], UI["danger_edge"]
        if hov and m:
            return UI["hover"], UI["border"]
        return UI["raised"], UI["border"]
    if v == "seg":
        if chk:
            return UI["accent"], None
        return (UI["hover"] if hov else None), None
    if w.objectName().startswith("section"):
        return None, None
    if off:
        return UI["surface"], UI["border"]
    if down:
        return UI["surface"], UI["border"]
    return (UI["hover"], UI["border_hover"]) if hov else (UI["raised"], UI["border"])


def _field_colors(w):
    from pongedit.ui.style import UI, is_marble
    fill = UI["field"] if is_marble() else UI["raised"]
    if w.hasFocus() and not isinstance(w, QComboBox):
        return fill, UI["accent"]
    if isinstance(w, QLineEdit) and w.underMouse():
        return fill, UI["border_hover"]
    if isinstance(w, QComboBox) and w.underMouse():
        return fill, UI["border_hover"]
    return fill, UI["border"]


# ── Filtre d'événements ──────────────────────────────────────────────────────────────────────

class SquircleFilter(QObject):
    """Peint, sous le contenu de chaque boîte, un fond et un bord à coins continus."""

    def eventFilter(self, obj, ev):
        if ev.type() != QEvent.Paint or not isinstance(obj, QWidget):
            return False
        name = obj.objectName()
        if name in ("card", "segGroup", "badge"):
            fill, edge = _box_colors(name)
        elif isinstance(obj, (QPushButton, QLineEdit, QAbstractSpinBox, QComboBox, QListWidget)):
            # Seuls les widgets habillés par la feuille de l'appli ; un style local reste le sien.
            if name.startswith("qt_") or obj.styleSheet():
                return False
            if isinstance(obj, QPushButton):
                fill, edge = _button_colors(obj)
            elif isinstance(obj, QListWidget):
                from pongedit.ui.style import UI, is_marble
                fill, edge = (UI["field"] if is_marble() else UI["bg"]), UI["border"]
            else:
                fill, edge = _field_colors(obj)
        else:
            return False
        if fill is None and edge is None:
            return False
        self._paint(obj, name, fill, edge)
        return False                          # le contenu se peint ensuite normalement

    @staticmethod
    def _radius(w: QWidget, name: str) -> float:
        if isinstance(w, QListWidget):
            return R_CONTROL
        if name == "card":
            return R_CARD
        if name == "segGroup":
            return R_GROUP
        if isinstance(w, QPushButton) and w.property("variant") == "seg":
            return R_SEG
        return R_CONTROL

    def _paint(self, w: QWidget, name: str, fill, edge):
        rect = QRectF(w.rect())
        r = self._radius(w, name)
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if fill is not None:
            if isinstance(fill, tuple):
                g = QLinearGradient(0, 0, 0, rect.height())
                g.setColorAt(0, QColor(fill[0])); g.setColorAt(1, QColor(fill[1]))
                p.setBrush(g)
            else:
                p.setBrush(QColor(fill))
            p.drawPath(squircle_path(rect, r))
        if edge is not None:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(edge), 1))
            p.drawPath(squircle_path(rect.adjusted(.5, .5, -.5, -.5), r - .5))
        p.end()


_filter = None


def install(app: QApplication | None = None):
    """Installe le filtre sur l'application (une seule fois)."""
    global _filter
    app = app or QApplication.instance()
    if app is None or _filter is not None:
        return
    _filter = SquircleFilter(app)
    app.installEventFilter(_filter)
