"""Aide clavier : une ligne de quatre touches (celles du mode en cours) et la feuille « ? ».

La ligne ne montre que l'essentiel du moment : Montage (A, S, C, Z), Highlights (I, N, Espace,
← →), coupe en cours (« relâchez C »), sans vidéo (⌘O). Le reste est dans la feuille, trois
colonnes de quatre lignes au plus, ouverte par « ? » et fermée par Échap ou un clic dehors.
Les lettres passent par `keymap.label` : sur un clavier AZERTY, la touche affichée est la bonne.
"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QWidget

from pongedit import keymap
from pongedit.ui.controls import draw_key, key_width, qc, ui_font
from pongedit.ui.squircle import R_GROUP, R_SHEET, squircle_path
from pongedit.ui.style import is_marble


def _KL(k: str) -> str:
    return keymap.label(k)


def line_items(mode: str) -> list[tuple[str, str]]:
    if mode == "hl":
        return [(_KL("I"), "Garder"), (_KL("N"), "Jeter"), ("Espace", "Revoir"), ("← →", "Séquence")]
    if mode == "cut":
        return [(_KL("C"), "Relâchez pour terminer la coupe")]
    if mode == "empty":
        return [(keymap.cmd("O"), "Ouvrir une vidéo")]
    return [(_KL("A"), "Point J1"), (_KL("S"), "Point J2"), (_KL("C"), "Couper (maintenir)"),
            (_KL("Z"), "Annuler")]


def sheet_columns(mode: str) -> list[tuple[str, list[tuple[str, str]]]]:
    if mode == "hl":
        return [
            ("Décider", [(_KL("I"), "Garder la séquence"), (_KL("N"), "Jeter la séquence")]),
            ("Naviguer", [("← →", "Séquence"), ("⇧ ← →", "±5 s"), ("Espace", "Revoir")]),
            ("Général", [(_KL("Z"), "Annuler"), ("↑ ↓", "Vitesse"), (_KL("M"), "Muet"),
                         ("Échap", "Quitter le mode")]),
        ]
    return [
        ("Marquer", [(_KL("A"), "Point joueur 1"), (_KL("S"), "Point joueur 2"),
                     (_KL("F"), "Changer de service"), (_KL("R"), "Rotation")]),
        ("Couper et corriger", [(_KL("C"), "Couper (maintenir)"), (_KL("Z"), "Annuler"),
                                ("⇧ " + _KL("Z"), "Rétablir")]),
        ("Lecture", [("Espace", "Lecture / pause"), ("← →", "±5 s"), ("↑ ↓", "Vitesse"),
                     (_KL("M"), "Muet")]),
    ]


class HintBar(QWidget):
    sheet_requested = Signal()

    H = 34
    INSET = 12          # aligné sur la piste de la timeline

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(self.H)
        self.setMouseTracking(True)
        self._mode = "empty"
        self._link_hover = False

    def set_mode(self, mode: str):
        if mode != self._mode:
            self._mode = mode
            self.update()

    def _link_rect(self) -> QRectF:
        f = ui_font(12)
        tw = QFontMetricsF(f).horizontalAdvance("Tous les raccourcis")
        kw = key_width("?")
        w = kw + 8 + tw
        return QRectF(self.width() - self.INSET - w, 0, w, self.H)

    def mouseMoveEvent(self, e):
        on = self._link_rect().contains(e.position())
        if on != self._link_hover:
            self._link_hover = on
            self.setCursor(Qt.PointingHandCursor if on else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self._link_hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._link_rect().contains(e.position()):
            self.sheet_requested.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        f = ui_font(12)
        fm = QFontMetricsF(f)
        cy = self.H / 2
        link = self._link_rect()
        if is_marble():
            # Sur le marbre, le texte ne se lit bien que sur une plaque opaque.
            plate = squircle_path(QRectF(self.rect()).adjusted(.5, 3.5, -.5, -.5), R_GROUP - .5)
            p.fillPath(plate, qc("panel"))
            p.setPen(QPen(qc("panel_line"), 1)); p.drawPath(plate)
            cy += 1.5
        x = float(self.INSET)
        limit = link.left() - 16
        for key, label in line_items(self._mode):
            kw = key_width(key)
            need = kw + 7 + fm.horizontalAdvance(label)
            if x + need > limit:
                break
            draw_key(p, QRectF(x, cy - 9, kw, 18), key, fill=qc("key_bg"), line=qc("key_line"),
                     color=qc("text"))
            x += kw + 7
            p.setFont(f); p.setPen(qc("muted"))
            p.drawText(QRectF(x, 0, fm.horizontalAdvance(label) + 2, self.H),
                       Qt.AlignVCenter | Qt.AlignLeft, label)
            x += fm.horizontalAdvance(label) + 18
        kw = key_width("?")
        draw_key(p, QRectF(link.left(), cy - 9, kw, 18), "?", fill=qc("key_bg"), line=qc("key_line"),
                 color=qc("text"))
        p.setFont(f)
        p.setPen(qc("text") if self._link_hover else qc("muted"))
        p.drawText(QRectF(link.left() + kw + 8, 0, link.width() - kw - 8 + 1, self.H),
                   Qt.AlignVCenter | Qt.AlignLeft, "Tous les raccourcis")


class ShortcutSheet(QWidget):
    """Feuille posée sur la fenêtre : voile, plaque opaque (rayon 16), trois colonnes."""

    W = 660
    ROW_H = 27

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._mode = "edit"
        self._t = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_t)
        self.hide()

    def _on_t(self, v):
        self._t = float(v)
        self.update()

    def is_open(self) -> bool:
        return self.isVisible()

    def open(self, mode: str):
        self._mode = "hl" if mode == "hl" else "edit"
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def close_sheet(self):
        self._anim.stop()
        self.hide()

    def toggle(self, mode: str):
        if self.is_open():
            self.close_sheet()
        else:
            self.open(mode)

    def _sheet_rect(self) -> QRectF:
        cols = sheet_columns(self._mode)
        rows = max(len(items) for _, items in cols)
        h = 26 + 28 + 6 + 16 + 24 + 22 + rows * self.ROW_H + 18 + 1 + 14 + 16 + 22
        w = min(self.W, self.width() - 48)
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def mousePressEvent(self, e):
        if not self._sheet_rect().contains(e.position()):
            self.close_sheet()
        e.accept()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._t)
        p.fillRect(self.rect(), qc("scrim"))
        r = self._sheet_rect()
        r.translate(0, (1 - self._t) * 8)
        sheet = squircle_path(r.adjusted(.5, .5, -.5, -.5), R_SHEET - .5)
        p.fillPath(sheet, qc("popup"))
        p.setPen(QPen(qc("popup_line"), 1)); p.drawPath(sheet)

        pad = 28.0
        x0, y = r.left() + pad, r.top() + 26
        serif = is_marble()
        p.setFont(ui_font(20 if serif else 18, QFont.Weight.Medium if serif else QFont.Weight.DemiBold,
                          serif=serif))
        p.setPen(qc("text"))
        p.drawText(QRectF(x0, y, r.width() - 2 * pad, 28), Qt.AlignVCenter | Qt.AlignLeft,
                   "Raccourcis clavier")
        y += 28 + 6
        p.setFont(ui_font(12)); p.setPen(qc("muted"))
        p.drawText(QRectF(x0, y, r.width() - 2 * pad, 16), Qt.AlignVCenter | Qt.AlignLeft,
                   "Mode Highlights" if self._mode == "hl" else "Mode Montage")
        y += 16 + 24

        cols = sheet_columns(self._mode)
        gap = 24.0
        cw = (r.width() - 2 * pad - gap * (len(cols) - 1)) / len(cols)
        f_head, f_row = ui_font(11, QFont.Weight.DemiBold), ui_font(13)
        fm_row = QFontMetricsF(f_row)
        for ci, (title, items) in enumerate(cols):
            cx = x0 + ci * (cw + gap)
            p.setFont(f_head); p.setPen(qc("accent") if serif else qc("muted"))
            p.drawText(QRectF(cx, y, cw, 16), Qt.AlignVCenter | Qt.AlignLeft, title)
            ky = y + 22
            kcol = max(key_width(k) for k, _ in items)
            for key, label in items:
                kw = key_width(key)
                draw_key(p, QRectF(cx, ky + (self.ROW_H - 18) / 2, kw, 18), key,
                         fill=qc("key_bg"), line=qc("key_line"), color=qc("text"))
                lx = cx + max(kcol, 34) + 10
                p.setFont(f_row); p.setPen(qc("text"))
                p.drawText(QRectF(lx, ky, cx + cw - lx, self.ROW_H), Qt.AlignVCenter | Qt.AlignLeft,
                           fm_row.elidedText(label, Qt.ElideRight, cx + cw - lx))
                ky += self.ROW_H
        rows = max(len(items) for _, items in cols)
        y += 22 + rows * self.ROW_H + 18
        p.fillRect(QRectF(x0, y, r.width() - 2 * pad, 1), qc("popup_line"))
        y += 1 + 14
        p.setFont(ui_font(11)); p.setPen(qc("muted"))
        p.drawText(QRectF(x0, y, r.width() - 2 * pad, 16), Qt.AlignVCenter | Qt.AlignLeft,
                   "« ? » ouvre et ferme cette feuille  ·  Échap la ferme")
