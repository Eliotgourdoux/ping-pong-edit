"""Moniteur : l'écran et sa barre de lecture sur une seule plaque sombre.

- Plaque opaque à coins continus (rayon 14), filet de 1 px ; sombre dans les trois thèmes.
- Image inscrite à 8 px de la plaque, coins concentriques de rayon 6 (peints par la vue
  elle-même, dans `drawForeground`, avec la couleur pleine de la plaque).
- Plus aucun voile sur l'image : un point fait vibrer le filet dans la couleur du joueur
  (380 ms puis retour en 180 ms), la coupe en cours passe le filet en rouge.
- Sans vidéo : bouton « Ouvrir une vidéo… », dépôt de fichier, trois récents.
"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QTransform
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import QFrame, QGraphicsScene, QGraphicsView, QSizePolicy, QWidget

from pongedit import keymap
from pongedit.ui.controls import FlatButton, mix, qc, ui_font
from pongedit.ui.squircle import R_CONTROL, R_IMAGE, R_PANEL, R_SEG, squircle_path
from pongedit.ui.style import UI, is_marble
from pongedit.ui.transport import TransportBar


# ── Écran (vue graphique : elle sait pivoter l'image comme l'export) ──────────────────────────

class _Screen(QGraphicsView):
    def __init__(self, parent):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QGraphicsView{background:transparent;border:none;}")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setRenderHints(QPainter.SmoothPixmapTransform)
        self.setAlignment(Qt.AlignCenter)
        # Repeindre tout le viewport : sinon l'image animée laisse des traînées.
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        # Ni focus ni clics : raccourcis et souris restent à la fenêtre.
        self.setFocusPolicy(Qt.NoFocus)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.has_frame = False
        self._mask_key = None
        self._mask = QPainterPath()

    def image_rect(self) -> QRectF:
        """Cadre de l'image dans le viewport, calé sur les pixels (pas de liseré)."""
        r = self.viewportTransform().mapRect(self.sceneRect())
        left, top = round(r.left()), round(r.top())
        return QRectF(left, top, round(r.right()) - left, round(r.bottom()) - top)

    def drawBackground(self, p: QPainter, rect: QRectF):
        p.fillRect(rect, qc("plate"))
        if self.has_frame:
            p.fillRect(self.sceneRect().intersected(rect), QColor(0, 0, 0))

    def drawForeground(self, p: QPainter, rect: QRectF):
        if not self.has_frame:
            return
        vr = QRectF(self.viewport().rect())
        img = self.image_rect()
        key = (vr.width(), vr.height(), img.x(), img.y(), img.width(), img.height())
        if key != self._mask_key:
            outer = QPainterPath()
            outer.addRect(vr.adjusted(-2, -2, 2, 2))
            self._mask = outer.subtracted(squircle_path(img, R_IMAGE))
            self._mask_key = key
        p.save()
        p.resetTransform()
        p.setRenderHint(QPainter.Antialiasing)
        p.fillPath(self._mask, qc("plate"))
        p.restore()

    def fit(self):
        """Ajuste l'image au plus juste (fitInView garde une marge de 2 px)."""
        sr = self.sceneRect()
        vw, vh = self.viewport().width(), self.viewport().height()
        if sr.isEmpty() or vw <= 0 or vh <= 0:
            return
        s = min(vw / sr.width(), vh / sr.height())
        self.setTransform(QTransform.fromScale(s, s))
        self.centerOn(sr.center())


# ── État vide ─────────────────────────────────────────────────────────────────────────────────

class EmptyState(QWidget):
    open_requested = Signal()
    recent_requested = Signal(str)

    ROW_H = 34
    COL_W = 380

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self._recents: list[tuple[str, str, str]] = []     # (chemin, nom, nom d'export)
        self._hover = -1
        self.open_btn = FlatButton("Ouvrir une vidéo…", None, variant="primary", parent=self,
                                   height=38, radius=R_CONTROL, px=14)
        self.open_btn.setToolTip(f"Choisir le fichier vidéo du match  ({keymap.cmd('O')})")
        self.open_btn.clicked.connect(self.open_requested)

    def set_recents(self, items: list[tuple[str, str, str]]):
        self._recents = list(items)[:3]
        self._hover = -1
        self._relayout()
        self.update()

    def _block_h(self) -> int:
        h = 38 + 10 + 16
        if self._recents:
            h += 30 + 22 + len(self._recents) * self.ROW_H
        return h

    def _top(self) -> int:
        return max(16, (self.height() - self._block_h()) // 2)

    def _col_x(self) -> int:
        return (self.width() - min(self.COL_W, self.width() - 32)) // 2

    def _relayout(self):
        bw = self.open_btn.natural_width() + 16
        self.open_btn.setGeometry((self.width() - bw) // 2, self._top(), bw, 38)

    def resizeEvent(self, e):
        self._relayout()
        super().resizeEvent(e)

    def _row_rects(self):
        cw = min(self.COL_W, self.width() - 32)
        y = self._top() + 38 + 10 + 16 + 30 + 22
        for i in range(len(self._recents)):
            yield i, QRectF(self._col_x(), y + i * self.ROW_H, cw, self.ROW_H - 2)

    def _index_at(self, pos) -> int:
        for i, r in self._row_rects():
            if r.contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._index_at(e.position())
        if i != self._hover:
            self._hover = i
            self.setCursor(Qt.PointingHandCursor if i >= 0 else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mouseReleaseEvent(self, e):
        i = self._index_at(e.position())
        if i >= 0 and e.button() == Qt.LeftButton:
            self.recent_requested.emit(self._recents[i][0])

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        y = self._top() + 38 + 10
        f = ui_font(12)
        p.setFont(f); p.setPen(qc("plate_muted"))
        p.drawText(QRectF(0, y, w, 16), Qt.AlignCenter, "ou glissez un fichier vidéo ici")
        if not self._recents:
            return
        y += 16 + 30
        cw = min(self.COL_W, w - 32)
        x0 = self._col_x()
        p.setFont(ui_font(11, QFont.Weight.DemiBold)); p.setPen(qc("plate_faint"))
        p.drawText(QRectF(x0 + 10, y, cw, 16), Qt.AlignVCenter | Qt.AlignLeft, "Récents")
        p.fillRect(QRectF(x0 + 10, y + 19, cw - 20, 1), qc("plate_sep"))
        f_name, f_exp = ui_font(13, QFont.Weight.Medium), ui_font(12)
        fm_n, fm_e = QFontMetricsF(f_name), QFontMetricsF(f_exp)
        for i, r in self._row_rects():
            path, name, export = self._recents[i]
            if i == self._hover:
                p.fillPath(squircle_path(r, R_SEG), qc("plate_btn_hover"))
            ew = min(fm_e.horizontalAdvance(export), r.width() * .42)
            p.setFont(f_name); p.setPen(qc("plate_text"))
            nr = r.adjusted(10, 0, -(ew + 26), 0)
            p.drawText(nr, Qt.AlignVCenter | Qt.AlignLeft, fm_n.elidedText(name, Qt.ElideMiddle, nr.width()))
            p.setFont(f_exp); p.setPen(qc("plate_muted"))
            p.drawText(r.adjusted(0, 0, -10, 0), Qt.AlignVCenter | Qt.AlignRight,
                       fm_e.elidedText(export, Qt.ElideMiddle, ew + 1))


# ── Moniteur ──────────────────────────────────────────────────────────────────────────────────

class VideoContainer(QWidget):
    open_requested = Signal()
    recent_requested = Signal(str)

    M = 8                        # marge image / plaque (14 − 8 = 6 : coins concentriques)
    BAR = TransportBar.H

    def __init__(self):
        super().__init__()
        self.setMinimumSize(480, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.video_view = _Screen(self)
        self.video_item = QGraphicsVideoItem()
        self.video_view.scene().addItem(self.video_item)
        self.video_widget = self.video_view      # ancien nom, conservé
        self._preview_rotation = 0
        self.video_item.nativeSizeChanged.connect(lambda *_: self._layout_video())

        self.transport = TransportBar(self)
        self.empty = EmptyState(self)
        self.empty.open_requested.connect(self.open_requested)
        self.empty.recent_requested.connect(self.recent_requested)

        self._has_video = False
        self._cutting = False
        self._drop = False
        # Point marqué : le filet prend la couleur du joueur (2,5 px), tenu 380 ms puis 180 ms de retour.
        self._pulse = 0.0
        self._pulse_color = QColor()
        self._pulse_anim = QVariantAnimation(self)
        self._pulse_anim.setDuration(180)
        self._pulse_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._pulse_anim.setStartValue(1.0)
        self._pulse_anim.setEndValue(0.0)
        self._pulse_anim.valueChanged.connect(self._on_pulse)
        self._pulse_hold = QTimer(self)
        self._pulse_hold.setSingleShot(True)
        self._pulse_hold.timeout.connect(self._pulse_anim.start)
        self.set_empty(True)

    # ── État ────────────────────────────────────────────────────────────────────────────────

    def set_empty(self, empty: bool, recents: list[tuple[str, str, str]] | None = None):
        self._has_video = not empty
        if recents is not None:
            self.empty.set_recents(recents)
        self.empty.setVisible(empty)
        self.transport.setVisible(not empty)
        self.video_view.setVisible(not empty)
        self._relayout()
        self.update()

    def set_drop_hint(self, on: bool):
        if on != self._drop:
            self._drop = on
            self.update()

    def set_preview_rotation(self, angle: int):
        """Fait pivoter l'aperçu, dans le cadre d'origine, comme le fera l'export."""
        angle = int(angle) % 360
        if angle == self._preview_rotation:
            return
        self._preview_rotation = angle
        self._layout_video()

    def show_flash(self, player: int):
        key = "p1" if player == 1 else "p2"
        c = qc(f"{key}_text") if is_marble() else qc(key)
        if not is_marble() and c.lightnessF() < .55:
            c = c.lighter(125)
        self._pulse_color = c
        self._pulse_anim.stop()
        self._on_pulse(1.0)
        self._pulse_hold.start(380)

    def _on_pulse(self, v):
        self._pulse = float(v)
        self.update()

    def set_cutting(self, cutting: bool):
        self._cutting = cutting
        self.transport.set_cutting(cutting)
        self.update()

    def update_score(self, *_):
        """Ancien bandeau de score sur l'image : retiré (le score vit dans le panneau)."""

    # ── Géométrie ───────────────────────────────────────────────────────────────────────────

    def _relayout(self):
        w, h = self.width(), self.height()
        if self._has_video:
            bar_y = h - self.BAR
            self.transport.setGeometry(0, bar_y, w, self.BAR)
            self.video_view.setGeometry(self.M, self.M, max(1, w - 2 * self.M),
                                        max(1, bar_y - 2 * self.M))
        self.empty.setGeometry(0, 0, w, h)
        self._layout_video()

    def resizeEvent(self, event):
        self._relayout()

    def _layout_video(self):
        nat = self.video_item.nativeSize()
        if nat.isEmpty():
            return
        w, h = nat.width(), nat.height()
        self.video_item.setSize(nat)
        self.video_item.setPos(-w / 2, -h / 2)
        self.video_item.setTransformOriginPoint(w / 2, h / 2)
        self.video_item.setRotation(self._preview_rotation)
        # Le cadre de sortie ne change pas de format : un morceau pivoté est remis
        # à l'échelle dedans, bandes noires comprises, comme dans le filtre ffmpeg.
        self.video_item.setScale(min(w / h, h / w) if self._preview_rotation % 180 else 1.0)
        self.video_view.scene().setSceneRect(QRectF(-w / 2, -h / 2, w, h))
        self.video_view.has_frame = True
        self.video_view.fit()
        self.video_view.viewport().update()

    # ── Peinture de la plaque ───────────────────────────────────────────────────────────────

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.fillPath(squircle_path(r, R_PANEL), qc("plate"))
        if self._has_video:
            y = r.height() - self.BAR
            p.fillRect(QRectF(self.M, y, r.width() - 2 * self.M, 1), qc("plate_sep"))
        if self._drop:
            color, width = qc("accent"), 2.0
        elif self._cutting:
            color, width = qc("plate_danger"), 2.0
        elif self._pulse > 0:
            color = mix(qc("plate_line"), self._pulse_color, self._pulse)
            width = 1.0 + 1.5 * self._pulse
        else:
            color, width = qc("plate_line"), 1.0
        half = width / 2
        p.setPen(QPen(color, width)); p.setBrush(Qt.NoBrush)
        p.drawPath(squircle_path(r.adjusted(half, half, -half, -half), R_PANEL - half))
