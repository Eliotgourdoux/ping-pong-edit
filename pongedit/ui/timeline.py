"""Timeline : une plaque (rayon 14) avec une règle graduée et une piste arrondie.

Piste : points J1 dans la moitié haute, J2 dans la moitié basse, coupes hachurées, rotations en
filet de 3 px, changements de service en trait discret ; séquences highlights seulement en mode
Highlights. Tête de lecture avec languette sur la règle ; bulle de temps au survol.
La partie statique (plaque, règle, repères) est peinte une fois dans un pixmap mémorisé.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from pongedit.match.actions import Action, CutAction, PointAction, RotateAction, ServeSwapAction
from pongedit.ui.controls import qc, ui_font, with_alpha
from pongedit.ui.squircle import R_ITEM, R_PANEL, squircle_path
from pongedit.ui.style import UI

_MINOR = (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600)


def _fmt_label(t: float) -> str:
    t = int(round(t))
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _hatch(p: QPainter, rect: QRectF, color, step: float = 5.0, width: float = 1.0):
    """Hachures à 45° dans `rect` (le peintre doit déjà être découpé à la piste)."""
    p.save()
    p.setClipRect(rect, Qt.IntersectClip)
    p.setPen(QPen(QColor(color), width))
    x = rect.left() - rect.height()
    while x < rect.right():
        p.drawLine(QPointF(x, rect.bottom()), QPointF(x + rect.height(), rect.top()))
        x += step
    p.restore()


class TimelineWidget(QWidget):
    seek_requested = Signal(float)  # emits timecode in seconds

    H = 68
    PAD_X = 12
    RULER_TOP = 6
    RULER_H = 18
    LANE_H = 36

    def __init__(self):
        super().__init__()
        self.setFixedHeight(self.H)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Cliquer ou glisser pour se déplacer")
        self.setMouseTracking(True)
        self._hover_x: float | None = None
        self.actions: list[Action] = []
        self.duration = 0.0
        self.current_time = 0.0
        self.live_cut_start: float | None = None
        self.highlights: list[tuple[float, float, bool]] = []   # (start, end, gardé ?)
        self.review_span: tuple[float, float] | None = None     # séquence en cours de revue
        self._bg_cache: QPixmap | None = None
        self._bg_sig = None

    # ── Géométrie ───────────────────────────────────────────────────────────────────────────

    def _lane(self) -> QRectF:
        top = self.RULER_TOP + self.RULER_H
        return QRectF(self.PAD_X, top, max(1.0, self.width() - 2 * self.PAD_X), self.LANE_H)

    def _x(self, t: float) -> float:
        lane = self._lane()
        if not self.duration:
            return lane.left()
        return lane.left() + max(0.0, min(1.0, t / self.duration)) * lane.width()

    def _t_from_x(self, x: float) -> float:
        if not self.duration:
            return 0.0
        lane = self._lane()
        return max(0.0, min(self.duration, (x - lane.left()) / lane.width() * self.duration))

    # ── Souris ──────────────────────────────────────────────────────────────────────────────

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.seek_requested.emit(self._t_from_x(e.position().x()))

    def mouseMoveEvent(self, e):
        self._hover_x = e.position().x()
        if e.buttons() & Qt.LeftButton:
            self.seek_requested.emit(self._t_from_x(e.position().x()))
        else:
            self.update()

    def leaveEvent(self, e):
        self._hover_x = None
        self.update()
        super().leaveEvent(e)

    # ── Données ─────────────────────────────────────────────────────────────────────────────

    def refresh(self, actions, duration, current_time, live_cut_start=None,
                highlights=None, review_span=None):
        # Le fond (règle, coupes, points) ne change QUE si les actions ou la durée changent,
        # pas à chaque image de lecture : son cache n'est invalidé que sur signature.
        highlights = list(highlights or [])
        sig = (len(actions), duration,
               tuple((a.start, a.end) for a in actions if isinstance(a, CutAction)),
               tuple((a.start, a.end, a.angle) for a in actions if isinstance(a, RotateAction)),
               tuple((a.timecode, a.player) for a in actions if isinstance(a, PointAction)),
               tuple(a.timecode for a in actions if isinstance(a, ServeSwapAction)),
               tuple(highlights))
        if sig != self._bg_sig:
            self._bg_sig = sig
            self._bg_cache = None
        self.actions = actions
        self.duration = duration
        self.current_time = current_time
        self.live_cut_start = live_cut_start
        self.highlights = highlights
        self.review_span = review_span
        self.update()

    def theme_changed(self):
        self._bg_cache = None
        self.update()

    def resizeEvent(self, e):
        self._bg_cache = None
        super().resizeEvent(e)

    # ── Graduations ─────────────────────────────────────────────────────────────────────────

    def _steps(self) -> tuple[float, float]:
        """(pas fin, pas des libellés) : graduation fine ≥ 6 px, libellés ≥ 56 px."""
        pps = self._lane().width() / self.duration
        minor = next((s for s in _MINOR if s * pps >= 6), _MINOR[-1])
        major = next((s for s in _MINOR if s >= minor * 2 and s % minor == 0 and s * pps >= 56),
                     _MINOR[-1])
        return float(minor), float(major)

    # ── Fond statique ───────────────────────────────────────────────────────────────────────

    def _build_bg(self) -> QPixmap:
        w, h = max(1, self.width()), max(1, self.height())
        # Pixmap en pixels PHYSIQUES (× ratio Retina) marqué de son ratio, sinon il ne couvre
        # que la moitié gauche sur un écran Retina.
        dpr = self.devicePixelRatioF()
        pm = QPixmap(max(1, int(w * dpr)), max(1, int(h * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        plate = squircle_path(QRectF(.5, .5, w - 1, h - 1), R_PANEL - .5)
        p.fillPath(plate, qc("panel"))
        p.setPen(QPen(qc("panel_line"), 1)); p.drawPath(plate)

        lane = self._lane()
        lane_path = squircle_path(lane, R_ITEM)
        p.fillPath(lane_path, qc("lane"))

        if self.duration > 0:
            self._paint_ruler(p, lane)
            p.save()
            p.setClipPath(lane_path)
            self._paint_marks(p, lane)
            p.restore()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(qc("lane_line"), 1)); p.setBrush(Qt.NoBrush)
        p.drawPath(squircle_path(lane.adjusted(.5, .5, -.5, -.5), R_ITEM - .5))
        p.end()
        return pm

    def _paint_ruler(self, p: QPainter, lane: QRectF):
        minor, major = self._steps()
        base = lane.top() - 1
        f = ui_font(10, QFont.Weight.Medium, tnum=True)
        fm = QFontMetricsF(f)
        p.setFont(f)
        n = int(self.duration // minor) + 1
        last_label_r = -1e9
        for i in range(n):
            t = i * minor
            x = round(self._x(t)) + .5
            is_major = abs((t / major) - round(t / major)) < 1e-6
            if is_major:
                p.setPen(QPen(qc("tl_tick_major"), 1))
                p.drawLine(QPointF(x, base - 7), QPointF(x, base))
                label = _fmt_label(t)
                lw = fm.horizontalAdvance(label)
                if x + 4 + lw <= lane.right() and x + 4 > last_label_r + 8:
                    p.setPen(qc("tl_label"))
                    p.drawText(QPointF(x + 4, base - 6), label)
                    last_label_r = x + 4 + lw
            else:
                p.setPen(QPen(qc("tl_tick"), 1))
                p.drawLine(QPointF(x, base - 3), QPointF(x, base))

    def _paint_marks(self, p: QPainter, lane: QRectF):
        top, bot, mid = lane.top(), lane.bottom(), lane.center().y()
        # Coupes : la matière retirée, hachurée.
        for a in self.actions:
            if isinstance(a, CutAction):
                x1, x2 = self._x(a.start), self._x(a.end)
                r = QRectF(x1, top, max(2.0, x2 - x1), lane.height())
                p.fillRect(r, qc("tl_reject"))
                _hatch(p, r, qc("tl_cut_hatch"))
        # Highlights (mode Highlights seulement) : rejetée = voile hachuré, gardée = filet vert en bas.
        for s, e, keep in self.highlights:
            x1, x2 = self._x(s), self._x(e)
            bw = max(2.0, x2 - x1)
            if keep:
                p.fillRect(QRectF(x1, bot - 3, bw, 3), qc("success"))
            else:
                r = QRectF(x1, top, bw, lane.height())
                p.fillRect(r, qc("tl_reject"))
                _hatch(p, r, qc("tl_cut_hatch"))
        # Rotations : filet de 3 px en haut de la piste.
        for a in self.actions:
            if isinstance(a, RotateAction):
                x1, x2 = self._x(a.start), self._x(a.end)
                p.fillRect(QRectF(x1, top, max(2.0, x2 - x1), 3), qc("rot"))
        # Changements de service : trait discret.
        for a in self.actions:
            if isinstance(a, ServeSwapAction):
                x = round(self._x(a.timecode)) + .5
                p.setPen(QPen(with_alpha(qc("muted"), .7), 1))
                p.drawLine(QPointF(x, top + 3), QPointF(x, bot - 3))
        # Points : J1 en haut, J2 en bas.
        p.setPen(Qt.NoPen)
        for a in self.actions:
            if isinstance(a, PointAction):
                x = self._x(a.timecode)
                if a.player == 1:
                    r = QRectF(x - 1.25, top + 6, 2.5, mid - 2 - (top + 6))
                    p.setBrush(qc("p1"))
                else:
                    r = QRectF(x - 1.25, mid + 2, 2.5, bot - 6 - (mid + 2))
                    p.setBrush(qc("p2"))
                p.drawRoundedRect(r, 1.25, 1.25)

    # ── Peinture ────────────────────────────────────────────────────────────────────────────

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        dpr = self.devicePixelRatioF()
        if (self._bg_cache is None or self._bg_cache.devicePixelRatio() != dpr
                or self._bg_cache.width() != int(w * dpr)):
            self._bg_cache = self._build_bg()
        p.drawPixmap(0, 0, self._bg_cache)
        if not self.duration:
            return
        lane = self._lane()
        lane_path = squircle_path(lane, R_ITEM)
        cutting = self.live_cut_start is not None
        x_now = self._x(self.current_time)

        p.save()
        p.setClipPath(lane_path)
        # Partie déjà lue : légère teinte.
        p.fillRect(QRectF(lane.left(), lane.top(), x_now - lane.left(), lane.height()), qc("tl_played"))
        if cutting:
            x1 = self._x(self.live_cut_start)
            r = QRectF(x1, lane.top(), max(2.0, x_now - x1), lane.height())
            p.fillRect(r, qc("tl_live"))
            _hatch(p, r, with_alpha(qc("danger"), .55))
        p.restore()

        if self.review_span is not None:
            x1, x2 = self._x(self.review_span[0]), self._x(self.review_span[1])
            r = QRectF(x1 + .75, lane.top() + .75, max(2.0, x2 - x1) - 1.5, lane.height() - 1.5)
            p.setPen(QPen(qc("accent"), 1.5)); p.setBrush(Qt.NoBrush)
            p.drawPath(squircle_path(r, 4))

        if self._hover_x is not None and lane.left() <= self._hover_x <= lane.right():
            hx = round(self._hover_x) + .5
            p.setPen(QPen(qc("tl_hover"), 1))
            p.drawLine(QPointF(hx, lane.top()), QPointF(hx, lane.bottom()))
            self._paint_bubble(p, hx, _fmt_label(self._t_from_x(self._hover_x)))

        # Tête de lecture : trait + languette sur la règle.
        color = qc("danger") if cutting else qc("accent")
        p.setPen(QPen(color, 1.5)); p.setBrush(Qt.NoBrush)
        p.drawLine(QPointF(x_now, self.RULER_TOP + 8), QPointF(x_now, lane.bottom()))
        tab = QRectF(x_now - 5, self.RULER_TOP + 1, 10, 9)
        p.setPen(Qt.NoPen); p.setBrush(color)
        p.drawPath(squircle_path(tab, 3))

    def _paint_bubble(self, p: QPainter, x: float, text: str):
        f = ui_font(10, QFont.Weight.DemiBold, tnum=True)
        fm = QFontMetricsF(f)
        bw, bh = fm.horizontalAdvance(text) + 12, 16
        lane = self._lane()
        bx = max(lane.left(), min(x - bw / 2, lane.right() - bw))
        r = QRectF(bx, self.RULER_TOP, bw, bh)
        path = squircle_path(r, 5)
        p.fillPath(path, qc("popup"))
        p.setPen(QPen(qc("popup_line"), 1)); p.setBrush(Qt.NoBrush)
        p.drawPath(squircle_path(r.adjusted(.5, .5, -.5, -.5), 4.5))
        p.setFont(f); p.setPen(qc("text"))
        p.drawText(r, Qt.AlignCenter, text)
