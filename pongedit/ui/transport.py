"""Barre de lecture du moniteur : 44 px sous l'image, sur la même plaque.

Trois groupes, jamais plus de quatre informations :
- Montage : temps · −5 s / lecture / +5 s · vitesse + son ;
- coupe en cours : « Coupe en cours » + durée · mêmes boutons · vitesse 2× en rouge ;
- Highlights : séquence n / N + état · précédente / Revoir / suivante · Jeter + Garder.
Les boutons ne prennent jamais le focus : Espace, ← → et les lettres restent à la fenêtre.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import QWidget

from pongedit import keymap
from pongedit.ui.controls import FlatButton, qc, ui_font
from pongedit.ui.squircle import R_CONTROL
from pongedit.ui.style import is_marble

KL = keymap.label


def split_time(t: float) -> tuple[str, str]:
    """(« 7:41 », « .40 ») ; au-delà d'une heure : « 1:07:41 »."""
    cs = int(round(max(0.0, t) * 100))
    s, cc = divmod(cs, 100)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    main = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
    return main, f".{cc:02d}"


def fmt_rate(rate: float) -> str:
    return f"{rate:g}".replace(".", ",") + "×"


class TransportBar(QWidget):
    play_clicked = Signal()
    seek_by = Signal(float)
    speed_clicked = Signal()
    mute_clicked = Signal()
    hl_prev = Signal()
    hl_next = Signal()
    hl_replay = Signal()
    hl_keep = Signal()
    hl_drop = Signal()

    H = 44
    GAP = 6
    LEFT = 16
    RIGHT = 10

    def __init__(self, parent=None, speed_presets=(1.0, 1.5, 2.0, 3.0)):
        super().__init__(parent)
        self.setFixedHeight(self.H)
        self._t = 0.0
        self._dur = 0.0
        self._cutting = False
        self._cut_elapsed = 0.0
        self._hl = False
        self._hl_idx = -1
        self._hl_n = 0
        self._hl_state: bool | None = None
        self._speed = 1.0
        self._center_l = 0.0
        self._fixed: dict[FlatButton, int] = {}

        def mk(text, icon, tip, width=None, **kw):
            b = FlatButton(text, icon, parent=self, **kw)
            b.setToolTip(tip)
            if width:
                self._fixed[b] = width
            return b

        self.back_btn = mk("", "back5", "Reculer de 5 s  (←)", 36)
        self.play_btn = mk("", "play", "Lecture / pause  (Espace)", 46,
                           variant="solid", radius=R_CONTROL)
        self.fwd_btn = mk("", "fwd5", "Avancer de 5 s  (→)", 36)
        self.speed_btn = mk("1×", None, "Vitesse de lecture : clic pour changer  (↑ ↓)", height=30)
        self._fixed[self.speed_btn] = max(
            FlatButton(fmt_rate(r)).natural_width() for r in (*speed_presets, 2.0)) + 4
        self.mute_btn = mk("", "sound", f"Couper le son  ({KL('M')})", 36)

        self.prev_btn = mk("", "prev", "Séquence précédente  (←)", 36)
        self.replay_btn = mk("Revoir", "replay", "Revoir la séquence  (Espace)",
                             variant="solid", radius=R_CONTROL)
        self.next_btn = mk("", "next", "Séquence suivante  (→)", 36)
        self.drop_btn = mk("Jeter", None, "Jeter la séquence", key=KL("N"), variant="drop", height=30)
        self.keep_btn = mk("Garder", None, "Garder la séquence", key=KL("I"), variant="keep", height=30)

        self.back_btn.clicked.connect(lambda: self.seek_by.emit(-5.0))
        self.fwd_btn.clicked.connect(lambda: self.seek_by.emit(5.0))
        self.play_btn.clicked.connect(self.play_clicked)
        self.speed_btn.clicked.connect(self.speed_clicked)
        self.mute_btn.clicked.connect(self.mute_clicked)
        self.prev_btn.clicked.connect(self.hl_prev)
        self.next_btn.clicked.connect(self.hl_next)
        self.replay_btn.clicked.connect(self.hl_replay)
        self.keep_btn.clicked.connect(self.hl_keep)
        self.drop_btn.clicked.connect(self.hl_drop)
        self._relayout()

    # ── Groupes ─────────────────────────────────────────────────────────────────────────────

    def _groups(self):
        if self._hl:
            return [self.prev_btn, self.replay_btn, self.next_btn], [self.drop_btn, self.keep_btn]
        return [self.back_btn, self.play_btn, self.fwd_btn], [self.speed_btn, self.mute_btn]

    def _bw(self, b: FlatButton) -> int:
        return self._fixed.get(b) or b.natural_width()

    def _relayout(self):
        center, right = self._groups()
        shown = set(center) | set(right)
        for b in (self.back_btn, self.play_btn, self.fwd_btn, self.speed_btn, self.mute_btn,
                  self.prev_btn, self.replay_btn, self.next_btn, self.drop_btn, self.keep_btn):
            b.setVisible(b in shown)
        w, h = self.width(), self.H
        cw = sum(self._bw(b) for b in center) + self.GAP * (len(center) - 1)
        x = (w - cw) / 2
        self._center_l = x
        for b in center:
            b.setGeometry(int(x), (h - b.height()) // 2, self._bw(b), b.height())
            x += self._bw(b) + self.GAP
        center_r = x - self.GAP
        for b in right:
            b.set_compact(False)
        rw = sum(self._bw(b) for b in right) + self.GAP * (len(right) - 1)
        if w - self.RIGHT - rw < center_r + 12:
            for b in right:
                b.set_compact(True)
            rw = sum(self._bw(b) for b in right) + self.GAP * (len(right) - 1)
        x = w - self.RIGHT - rw
        for b in right:
            b.setGeometry(int(x), (h - b.height()) // 2, self._bw(b), b.height())
            x += self._bw(b) + self.GAP
        self.update()

    def resizeEvent(self, e):
        self._relayout()
        super().resizeEvent(e)

    def _left_rect(self) -> QRect:
        return QRect(0, 0, max(0, int(self._center_l)), self.H)

    # ── Réglages ────────────────────────────────────────────────────────────────────────────

    def set_time(self, t: float, dur: float):
        if abs(t - self._t) < 0.005 and dur == self._dur:
            return
        self._t, self._dur = t, dur
        self.update(self._left_rect())

    def set_playing(self, playing: bool):
        self.play_btn.set_icon_name("pause" if playing else "play")

    def set_speed(self, rate: float):
        self._speed = rate
        if not self._cutting:
            self.speed_btn.setText(fmt_rate(rate))
            self.speed_btn.set_tone(None if rate == 1.0 else "accent")

    def set_muted(self, muted: bool):
        self.mute_btn.set_icon_name("mute" if muted else "sound")
        self.mute_btn.setToolTip(("Rétablir le son" if muted else "Couper le son") + f"  ({KL('M')})")

    def set_cutting(self, cutting: bool, elapsed: float = 0.0):
        self._cutting = cutting
        self._cut_elapsed = elapsed
        if cutting:
            self.speed_btn.setText(fmt_rate(2.0))
            self.speed_btn.set_tone("danger")
        else:
            self.set_speed(self._speed)
        self.update()

    def set_cut_elapsed(self, seconds: float):
        self._cut_elapsed = max(0.0, seconds)
        self.update(self._left_rect())

    def set_hl(self, active: bool, idx: int = -1, total: int = 0, state: bool | None = None):
        changed = active != self._hl
        self._hl, self._hl_idx, self._hl_n, self._hl_state = active, idx, total, state
        if changed:
            self._relayout()
        self.update()

    # ── Peinture ────────────────────────────────────────────────────────────────────────────

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        avail = self._center_l - 12 - self.LEFT
        if avail < 30:
            return
        if self._hl:
            self._paint_hl(p, avail)
        elif self._cutting:
            self._paint_cut(p, avail)
        else:
            self._paint_time(p, avail)

    def _baseline(self, fm: QFontMetricsF) -> float:
        return (self.H + fm.ascent() - fm.descent()) / 2

    def _paint_time(self, p: QPainter, avail: float):
        serif = is_marble()
        f_main = ui_font(17 if serif else 16, QFont.Weight.Medium if serif else QFont.Weight.DemiBold,
                         serif=serif, tnum=True)
        f_small = ui_font(12, QFont.Weight.Medium, serif=serif, tnum=True)
        f_dur = ui_font(13, QFont.Weight.Normal, serif=serif, tnum=True)
        main, cc = split_time(self._t)
        dur = "  /  " + split_time(self._dur)[0]
        fm_m, fm_s, fm_d = QFontMetricsF(f_main), QFontMetricsF(f_small), QFontMetricsF(f_dur)
        w_main, w_cc, w_dur = fm_m.horizontalAdvance(main), fm_s.horizontalAdvance(cc), fm_d.horizontalAdvance(dur)
        show_cc = w_main + w_cc <= avail
        show_dur = w_main + (w_cc if show_cc else 0) + w_dur <= avail
        base = self._baseline(fm_m)
        x = float(self.LEFT)
        p.setFont(f_main); p.setPen(qc("plate_text"))
        p.drawText(QPointF(x, base), main)
        x += w_main
        if show_cc:
            p.setFont(f_small); p.setPen(qc("plate_muted"))
            p.drawText(QPointF(x, base), cc)
            x += w_cc
        if show_dur:
            p.setFont(f_dur); p.setPen(qc("plate_muted"))
            p.drawText(QPointF(x, base), dur)

    def _paint_cut(self, p: QPainter, avail: float):
        red = qc("plate_danger")
        f = ui_font(13, QFont.Weight.DemiBold)
        f_t = ui_font(13, QFont.Weight.Medium, tnum=True)
        fm = QFontMetricsF(f)
        base = self._baseline(fm)
        x = float(self.LEFT)
        p.setPen(Qt.NoPen); p.setBrush(red)
        p.drawEllipse(QRectF(x, self.H / 2 - 4, 8, 8))
        x += 8 + 8
        label = "Coupe en cours"
        main, cc = split_time(self._cut_elapsed)
        elapsed = f"{main}{cc[:2]}"
        w_label = fm.horizontalAdvance(label)
        p.setFont(f); p.setPen(red)
        if x + w_label > self.LEFT + avail:
            label = "Coupe"
            w_label = fm.horizontalAdvance(label)
        p.drawText(QPointF(x, base), label)
        x += w_label + 10
        if x + QFontMetricsF(f_t).horizontalAdvance(elapsed) <= self.LEFT + avail:
            p.setFont(f_t); p.setPen(qc("plate_text"))
            p.drawText(QPointF(x, base), elapsed)

    def _paint_hl(self, p: QPainter, avail: float):
        f = ui_font(13, QFont.Weight.DemiBold, tnum=True)
        f_s = ui_font(13, QFont.Weight.Medium)
        fm, fm_s = QFontMetricsF(f), QFontMetricsF(f_s)
        base = self._baseline(fm)
        x = float(self.LEFT)
        if not (0 <= self._hl_idx < self._hl_n):
            p.setFont(f_s); p.setPen(qc("plate_muted"))
            p.drawText(QPointF(x, base), fm_s.elidedText("Choisissez une séquence sur la timeline",
                                                Qt.ElideRight, avail))
            return
        head = f"Séquence {self._hl_idx + 1} / {self._hl_n}"
        p.setFont(f); p.setPen(qc("plate_text"))
        p.drawText(QPointF(x, base), fm.elidedText(head, Qt.ElideRight, avail))
        x += fm.horizontalAdvance(head) + 10
        state, color = {True: ("Gardée", "plate_success"),
                        False: ("Rejetée", "plate_danger")}.get(self._hl_state, ("À trier", "plate_muted"))
        if x + 13 + fm_s.horizontalAdvance(state) <= self.LEFT + avail:
            p.setPen(Qt.NoPen); p.setBrush(qc(color))
            p.drawEllipse(QRectF(x, self.H / 2 - 3, 6, 6))
            x += 6 + 7
            p.setFont(f_s); p.setPen(qc(color))
            p.drawText(QPointF(x, base), state)
