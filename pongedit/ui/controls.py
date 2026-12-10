"""Commandes peintes du moniteur : icônes, boutons plats, segment de mode, puce document, menus.

Tout est peint à la main (aucune feuille de style) : couleurs tirées des jetons `UI` à chaque
peinture, donc un changement de thème se voit au prochain `update()`, sans réglage. Les coins
sont continus (`squircle_path`), les rayons viennent du jeu commun de `squircle.py`. Aucun de
ces boutons ne prend le focus : le clavier reste aux raccourcis de la fenêtre.
"""
from __future__ import annotations

from PySide6.QtCore import (QAbstractAnimation, QEasingCurve, QPoint, QPointF, QRectF, QSize, Qt,
                            QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QGuiApplication, QLinearGradient,
                           QPainter, QPainterPath, QPen)
from PySide6.QtWidgets import QAbstractButton, QWidget

from pongedit.ui.squircle import R_BTN, R_CARD, R_CONTROL, R_GROUP, R_ITEM, R_SEG, squircle_path
from pongedit.ui.style import UI, is_marble


# ── Couleurs et polices ──────────────────────────────────────────────────────────────────────

def qc(key_or_hex: str) -> QColor:
    """Jeton `UI` ou couleur (#RRGGBB / #AARRGGBB)."""
    return QColor(UI.get(key_or_hex, key_or_hex))


def with_alpha(c, a: float) -> QColor:
    c = QColor(c)
    c.setAlphaF(max(0.0, min(1.0, c.alphaF() * a)))
    return c


def mix(a, b, t: float) -> QColor:
    a, b = QColor(a), QColor(b)
    t = max(0.0, min(1.0, t))
    return QColor.fromRgbF(a.redF() + (b.redF() - a.redF()) * t,
                           a.greenF() + (b.greenF() - a.greenF()) * t,
                           a.blueF() + (b.blueF() - a.blueF()) * t,
                           a.alphaF() + (b.alphaF() - a.alphaF()) * t)


def _families(css: str) -> list[str]:
    out = []
    for part in css.split(","):
        name = part.strip().strip('"').strip("'")
        if name and name not in ("serif", "sans-serif", "monospace"):
            out.append(name)
    return out


def ui_font(px: int, weight=QFont.Weight.Normal, *, serif: bool = False,
            tnum: bool = False) -> QFont:
    """Police système (SF sur Mac) ; `serif=True` : la serif des titres en thème marbre.
    `tnum` : chiffres à chasse fixe (un temps qui défile ne doit pas trembler)."""
    f = QFont()
    if serif and UI.get("serif"):
        fams = _families(UI["serif"])
        if fams:
            f.setFamilies(fams)
    f.setPixelSize(px)
    f.setWeight(weight)
    if tnum:
        try:
            f.setFeature(QFont.Tag("tnum"), 1)
        except Exception:
            pass
    return f


# ── Icônes (grille de 24, peintes au trait comme l'icône de thème) ──────────────────────────

def draw_icon(p: QPainter, name: str, rect: QRectF, color) -> None:
    col = QColor(color)
    s = min(rect.width(), rect.height()) / 24.0
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.x() + (rect.width() - 24 * s) / 2, rect.y() + (rect.height() - 24 * s) / 2)
    p.scale(s, s)
    pen = QPen(col, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    def tri(pts):
        path = QPainterPath(QPointF(*pts[0]))
        for pt in pts[1:]:
            path.lineTo(QPointF(*pt))
        path.closeSubpath()
        return path

    def number(txt):
        f = QFont(); f.setPixelSize(8); f.setWeight(QFont.Weight.Bold)
        tp = QPainterPath(); tp.addText(0, 0, f, txt)
        br = tp.boundingRect()
        tp.translate(12 - br.center().x(), 13.4 - br.center().y())
        p.setPen(Qt.NoPen); p.setBrush(col); p.drawPath(tp)

    def circ_arrow(mirror: bool):
        p.save()
        if mirror:
            p.translate(24, 0); p.scale(-1, 1)
        c, r = QPointF(12, 13.2), 7.4
        box = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
        arc = QPainterPath(); arc.arcMoveTo(box, 90); arc.arcTo(box, 90, -292)
        head = QPainterPath(QPointF(14.1, 3.5)); head.lineTo(11.6, 5.8); head.lineTo(14.1, 8.1)
        p.setPen(QPen(col, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(Qt.NoBrush)
        p.drawPath(arc); p.drawPath(head)
        p.restore()

    def speaker():
        cone = tri([(4.4, 9.7), (7.8, 9.7), (11.8, 6.0), (11.8, 18.0), (7.8, 14.3), (4.4, 14.3)])
        p.setPen(QPen(col, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(col)
        p.drawPath(cone)

    if name == "play":
        p.setPen(QPen(col, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(col)
        p.drawPath(tri([(8.6, 5.9), (18.4, 12.0), (8.6, 18.1)]))
    elif name == "pause":
        p.setPen(Qt.NoPen); p.setBrush(col)
        p.drawRoundedRect(QRectF(7.0, 5.8, 3.6, 12.4), 1.2, 1.2)
        p.drawRoundedRect(QRectF(13.4, 5.8, 3.6, 12.4), 1.2, 1.2)
    elif name in ("back5", "fwd5", "replay"):
        circ_arrow(mirror=(name == "fwd5"))
        if name != "replay":
            number("5")
    elif name == "sound":
        speaker()
        p.setPen(QPen(col, 1.6, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush)
        for r in (3.4, 6.8):
            box = QRectF(12 - r, 12 - r, 2 * r, 2 * r)
            arc = QPainterPath(); arc.arcMoveTo(box, -44); arc.arcTo(box, -44, 88)
            p.drawPath(arc)
    elif name == "mute":
        speaker()
        p.setPen(QPen(col, 1.7, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(15.0, 9.4), QPointF(20.2, 14.6))
        p.drawLine(QPointF(20.2, 9.4), QPointF(15.0, 14.6))
    elif name in ("prev", "next"):
        if name == "next":
            p.translate(24, 0); p.scale(-1, 1)
        p.setPen(Qt.NoPen); p.setBrush(col)
        p.drawRoundedRect(QRectF(5.6, 6.2, 2.2, 11.6), 1.1, 1.1)
        p.setPen(QPen(col, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(tri([(18.2, 6.6), (10.0, 12.0), (18.2, 17.4)]))
    elif name == "chevron":
        p.setPen(pen); p.setBrush(Qt.NoBrush)
        path = QPainterPath(QPointF(7.5, 9.8)); path.lineTo(12, 14.3); path.lineTo(16.5, 9.8)
        p.drawPath(path)
    elif name == "dots":
        p.setPen(Qt.NoPen); p.setBrush(col)
        for x in (6.0, 12.0, 18.0):
            p.drawEllipse(QPointF(x, 12.0), 1.7, 1.7)
    p.restore()


# ── Survol animé (120 ms, ease-out) ───────────────────────────────────────────────────────────

class _HoverMixin:
    def _init_hover(self):
        self._h = 0.0
        self._hanim = QVariantAnimation(self)
        self._hanim.setDuration(120)
        self._hanim.setEasingCurve(QEasingCurve.OutCubic)
        self._hanim.valueChanged.connect(self._on_h)

    def _on_h(self, v):
        self._h = float(v)
        self.update()

    def _hover_to(self, target: float):
        self._hanim.stop()
        self._hanim.setStartValue(self._h)
        self._hanim.setEndValue(float(target))
        self._hanim.start()

    def enterEvent(self, e):
        if self.isEnabled():
            self._hover_to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover_to(0.0)
        super().leaveEvent(e)


def draw_key(p: QPainter, rect: QRectF, text: str, *, fill, line, color, px: int = 10):
    """Touche de clavier : petite plaque à coins continus, texte centré."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    path = squircle_path(rect.adjusted(.5, .5, -.5, -.5), 4.5)
    p.setPen(QPen(QColor(line), 1)); p.setBrush(QColor(fill))
    p.drawPath(path)
    p.setPen(QColor(color))
    p.setFont(ui_font(px, QFont.Weight.DemiBold))
    p.drawText(rect, Qt.AlignCenter, text)
    p.restore()


def key_width(text: str, px: int = 10) -> float:
    return max(18.0, QFontMetricsF(ui_font(px, QFont.Weight.DemiBold)).horizontalAdvance(text) + 10)


# ── Bouton plat ───────────────────────────────────────────────────────────────────────────────

class FlatButton(_HoverMixin, QAbstractButton):
    """Bouton peint. `where` : « plate » (sur la plaque sombre du moniteur) ou « page ».
    `variant` : ghost (fond au survol), solid (plaque + filet), keep / drop (teinte vert /
    rouge), primary (bouton principal : or en marbre, accent ailleurs)."""

    def __init__(self, text: str = "", icon: str | None = None, *, key: str | None = None,
                 variant: str = "ghost", where: str = "plate", parent=None,
                 height: int = 32, radius: float = R_BTN, px: int = 13):
        super().__init__(parent)
        self.setText(text)
        self._icon_name = icon
        self._key = key
        self._variant = variant
        self._where = where
        self._radius = radius
        self._px = px
        self._tone: str | None = None
        self._open = False
        self._compact = False
        self._init_hover()
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(height)

    # réglages
    def set_icon_name(self, name: str | None):
        if name != self._icon_name:
            self._icon_name = name
            self.update()

    def set_key(self, key: str | None):
        self._key = key
        self.update()

    def set_tone(self, tone: str | None):
        if tone != self._tone:
            self._tone = tone
            self.update()

    def set_open(self, on: bool):
        self._open = on
        self.update()

    def set_compact(self, on: bool):
        """Compact : la touche de rappel s'efface (place étroite)."""
        if on != self._compact:
            self._compact = on
            self.update()

    def _font(self) -> QFont:
        weight = QFont.Weight.DemiBold if self._variant in ("primary", "keep", "drop") else QFont.Weight.Medium
        return ui_font(self._px, weight)

    def natural_width(self) -> int:
        has_icon = bool(self._icon_name) or not self.icon().isNull()
        if not self.text():
            return self.height() if self._variant != "solid" else max(self.height(), 40)
        w = 12 + (20 + 6 if has_icon else 0)
        w += QFontMetricsF(self._font()).horizontalAdvance(self.text())
        if self._key and not self._compact:
            w += 8 + key_width(self._key)
        return int(w + 12) + 2          # arrondi par excès : le texte n'est jamais élidé à sa taille

    def sizeHint(self):
        return QSize(self.natural_width(), self.height())

    def minimumSizeHint(self):
        return self.sizeHint()

    # couleurs
    def _colors(self):
        plate = self._where == "plate"
        h = 1.0 if self._open else self._h
        down = self.isDown()
        txt = qc("plate_text" if plate else "text")
        fill = line = None
        grad = None
        v = self._variant
        if v == "ghost":
            hov = qc("plate_btn_hover" if plate else ("hover" if is_marble() else "raised"))
            if not plate and is_marble():
                # Sur le marbre : toujours une plaque opaque (lisibilité), éclaircie au survol.
                fill = mix(qc("panel"), qc("seg_on"), h)
                line = mix(qc("panel_line"), qc("seg_on_line"), h)
            elif h > 0:
                fill = with_alpha(hov, h)
                if not plate:
                    line = with_alpha(qc("border"), h)
            if down:
                fill = qc("plate_btn" if plate else "surface")
        elif v == "solid":
            fill = mix(qc("plate_btn"), qc("plate_btn_hover"), h)
            line = qc("plate_btn_line")
            if down:
                fill = qc("plate_btn").darker(115)
        elif v in ("keep", "drop"):
            base = qc("plate_success" if v == "keep" else "plate_danger")
            txt = base
            fill = with_alpha(base, 0.13 + 0.09 * h)
            line = with_alpha(base, 0.42 + 0.25 * h)
            if down:
                fill = with_alpha(base, 0.30)
        elif v == "primary":
            if is_marble():
                top, bot = (("#F2DDA6", "#C9A45C") if h > .5 else ("#E3C887", "#B8914A"))
                if down:
                    top, bot = "#C9A45C", "#A9843F"
                grad = (QColor(top), QColor(bot))
                line = QColor("#8E6E33")
                txt = QColor("#1C1814")
            else:
                fill = mix(qc("accent"), qc("accent_hover"), h)
                if down:
                    fill = qc("accent_pressed")
                txt = qc("on_accent")
        if self._tone == "danger":
            txt = qc("plate_danger" if plate else "danger")
        elif self._tone == "accent":
            txt = qc("accent")
        if not self.isEnabled():
            txt = qc("plate_faint" if plate else "faint")
            if v in ("ghost",):
                fill = line = None
            elif v == "primary":
                grad = None
                fill, line = qc("accent_dis_bg"), None
                txt = qc("accent_dis_fg")
        return fill, grad, line, txt

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        fill, grad, line, txt = self._colors()
        if fill is not None or grad is not None or line is not None:
            path = squircle_path(r.adjusted(.5, .5, -.5, -.5), self._radius - .5)
            if grad is not None:
                g = QLinearGradient(0, 0, 0, r.height())
                g.setColorAt(0, grad[0]); g.setColorAt(1, grad[1])
                p.fillPath(path, g)
            elif fill is not None:
                p.fillPath(path, fill)
            if line is not None:
                p.setPen(QPen(line, 1)); p.setBrush(Qt.NoBrush)
                p.drawPath(path)
        has_icon = bool(self._icon_name) or not self.icon().isNull()
        isz = 20.0 if self.height() >= 30 else 16.0
        text = self.text()
        if not text:
            ir = QRectF((r.width() - isz) / 2, (r.height() - isz) / 2, isz, isz)
            self._draw_icon(p, ir, txt)
            return
        f = self._font()
        fm = QFontMetricsF(f)
        key_w = key_width(self._key) if (self._key and not self._compact) else 0
        content = (isz + 6 if has_icon else 0) + fm.horizontalAdvance(text) + (8 + key_w if key_w else 0)
        x = max(12.0, (r.width() - content) / 2)
        if has_icon:
            self._draw_icon(p, QRectF(x, (r.height() - isz) / 2, isz, isz), txt)
            x += isz + 6
        avail = r.width() - x - 12 - (8 + key_w if key_w else 0)
        p.setFont(f); p.setPen(txt)
        tw = fm.horizontalAdvance(text)
        shown = text if tw <= avail + 1 else fm.elidedText(text, Qt.ElideRight, max(10.0, avail))
        p.drawText(QRectF(x, 0, avail + 1, r.height()), Qt.AlignVCenter | Qt.AlignLeft, shown)
        x += fm.horizontalAdvance(shown)
        if key_w:
            kr = QRectF(x + 8, (r.height() - 17) / 2, key_w, 17)
            draw_key(p, kr, self._key, fill=Qt.transparent,
                     line=with_alpha(txt, .45), color=with_alpha(txt, .85))

    def _draw_icon(self, p: QPainter, rect: QRectF, color: QColor):
        if self._icon_name:
            draw_icon(p, self._icon_name, rect, color)
        elif not self.icon().isNull():
            sz = self.iconSize()
            ir = QRectF(rect.center().x() - sz.width() / 2, rect.center().y() - sz.height() / 2,
                        sz.width(), sz.height())
            self.icon().paint(p, ir.toRect())


# ── Segment Montage | Highlights ───────────────────────────────────────────────────────────────

class ModeSegment(QWidget):
    """Deux modes, une pastille qui glisse (180 ms). Le clic demande le changement ; la fenêtre
    confirme avec `set_highlight` (le mode Highlights peut être refusé : pas de séquence)."""

    mode_requested = Signal(bool)
    LABELS = ("Montage", "Highlights")
    PAD = 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hl = False
        self._pos = 0.0
        self._hover = -1
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_pos)
        self.setFixedHeight(32)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedWidth(self.sizeHint().width())

    def _font(self):
        return ui_font(13, QFont.Weight.DemiBold)

    def _seg_w(self) -> float:
        fm = QFontMetricsF(self._font())
        return max(fm.horizontalAdvance(t) for t in self.LABELS) + 2 * 18

    def sizeHint(self):
        return QSize(int(2 * self._seg_w() + 2 * self.PAD + .5), 32)

    def _on_pos(self, v):
        self._pos = float(v)
        self.update()

    def is_highlight(self) -> bool:
        return self._hl

    def set_highlight(self, on: bool, animate: bool = True):
        on = bool(on)
        target = 1.0 if on else 0.0
        running = self._anim.state() == QAbstractAnimation.State.Running
        if on == self._hl and not running and self._pos == target:
            return
        self._hl = on
        self._anim.stop()
        if animate and self.isVisible() and self._pos != target:
            self._anim.setStartValue(self._pos)
            self._anim.setEndValue(target)
            self._anim.start()
        else:
            self._pos = target
            self.update()

    def _index_at(self, x: float) -> int:
        return 0 if x < self.width() / 2 else 1

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            want = self._index_at(e.position().x()) == 1
            if want != self._hl:
                self.mode_requested.emit(want)

    def mouseMoveEvent(self, e):
        i = self._index_at(e.position().x())
        if i != self._hover:
            self._hover = i
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        track = squircle_path(r.adjusted(.5, .5, -.5, -.5), R_GROUP - .5)
        p.fillPath(track, qc("seg_track"))
        p.setPen(QPen(qc("panel_line"), 1)); p.drawPath(track)
        sw = self._seg_w()
        pill = QRectF(self.PAD + self._pos * sw, self.PAD, sw, r.height() - 2 * self.PAD)
        pp = squircle_path(pill.adjusted(.5, .5, -.5, -.5), R_SEG - .5)
        p.fillPath(pp, qc("seg_on"))
        p.setPen(QPen(qc("seg_on_line"), 1)); p.drawPath(pp)
        p.setFont(self._font())
        for i, label in enumerate(self.LABELS):
            sel = 1.0 - abs(self._pos - i)            # 1 = sous la pastille
            base = qc("text") if self._hover == i else qc("muted")
            p.setPen(mix(base, qc("seg_on_text"), sel))
            p.drawText(QRectF(self.PAD + i * sw, 0, sw, r.height()), Qt.AlignCenter, label)


# ── Puce document ─────────────────────────────────────────────────────────────────────────────

class DocChip(_HoverMixin, QAbstractButton):
    """Nom de la vidéo ouverte + chevron ; ouvre le menu document."""

    MAX_W = 340

    def __init__(self, parent=None):
        super().__init__(parent)
        self._name: str | None = None
        self._open = False
        self._init_hover()
        self.setFixedHeight(32)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)

    def set_name(self, name: str | None):
        self._name = name or None
        self.updateGeometry()
        self.update()

    def set_open(self, on: bool):
        self._open = on
        self.update()

    def _font(self) -> QFont:
        if is_marble():
            return ui_font(16, QFont.Weight.Medium, serif=True)
        return ui_font(14, QFont.Weight.DemiBold)

    def _label(self) -> str:
        return self._name or "Aucune vidéo"

    def sizeHint(self):
        w = 10 + QFontMetricsF(self._font()).horizontalAdvance(self._label()) + 6 + 14 + 8
        return QSize(int(min(self.MAX_W, w)) + 2, 32)  # arrondi par excès : jamais d'élision parasite

    def minimumSizeHint(self):
        return QSize(96, 32)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        h = 1.0 if self._open else self._h
        path = squircle_path(r.adjusted(.5, .5, -.5, -.5), R_BTN - .5)
        if is_marble():
            # Sur le marbre : plaque opaque permanente, éclaircie au survol.
            p.fillPath(path, mix(qc("panel"), qc("seg_on"), h))
            p.setPen(QPen(mix(qc("panel_line"), qc("seg_on_line"), h), 1)); p.drawPath(path)
        elif h > 0:
            p.fillPath(path, with_alpha(qc("panel"), h))
            p.setPen(QPen(with_alpha(qc("panel_line"), h), 1)); p.drawPath(path)
        f = self._font()
        fm = QFontMetricsF(f)
        avail = r.width() - 10 - 6 - 14 - 8
        label = self._label()
        text = label if fm.horizontalAdvance(label) <= avail + 1 else \
            fm.elidedText(label, Qt.ElideMiddle, max(20.0, avail))
        p.setFont(f)
        p.setPen(qc("text") if self._name else qc("muted"))
        p.drawText(QRectF(10, 0, avail + 1, r.height()), Qt.AlignVCenter | Qt.AlignLeft, text)
        cx = 10 + fm.horizontalAdvance(text) + 6
        draw_icon(p, "chevron", QRectF(cx, (r.height() - 14) / 2 + 1, 14, 14), qc("muted"))


# ── Menu (popover) ────────────────────────────────────────────────────────────────────────────

class Popover(QWidget):
    """Menu flottant à coins continus. Lignes : `add(texte, rappel, action)`, `add_label`,
    `add_sep`. Souris ou ↑ ↓ + Entrée ; Échap ou un clic dehors le ferme."""

    closed = Signal()
    ROW_H = 30
    PAD = 6

    def __init__(self, parent=None, min_w: int = 220, max_w: int = 440):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self._rows: list[dict] = []
        self._hover = -1
        self._min_w, self._max_w = min_w, max_w

    def add(self, text: str, hint: str = "", action=None, *, enabled: bool = True):
        self._rows.append({"kind": "item", "text": text, "hint": hint, "action": action,
                           "enabled": enabled and action is not None})
        return self

    def add_label(self, text: str):
        self._rows.append({"kind": "label", "text": text})
        return self

    def add_sep(self):
        if self._rows and self._rows[-1]["kind"] != "sep":
            self._rows.append({"kind": "sep"})
        return self

    @staticmethod
    def _row_h(row) -> int:
        return {"item": Popover.ROW_H, "label": 26, "sep": 9}[row["kind"]]

    def _layout(self):
        f_item = ui_font(13)
        f_hint = ui_font(12)
        fm, fh = QFontMetricsF(f_item), QFontMetricsF(f_hint)
        w = self._min_w
        for row in self._rows:
            if row["kind"] == "item":
                hw = fh.horizontalAdvance(row["hint"]) + 24 if row["hint"] else 0
                w = max(w, fm.horizontalAdvance(row["text"]) + hw + 2 * (self.PAD + 10))
        w = int(min(self._max_w, w))
        h = 2 * self.PAD + sum(self._row_h(r) for r in self._rows)
        self.resize(w, h)

    def _row_rects(self):
        y = self.PAD
        for row in self._rows:
            rh = self._row_h(row)
            yield row, QRectF(self.PAD, y, self.width() - 2 * self.PAD, rh)
            y += rh

    def popup_at(self, anchor: QWidget, align: str = "left", gap: int = 6):
        self._layout()
        g = anchor.mapToGlobal(QPoint(0, anchor.height() + gap))
        x = g.x() if align == "left" else anchor.mapToGlobal(QPoint(anchor.width(), 0)).x() - self.width()
        y = g.y()
        scr = (anchor.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        x = max(scr.left() + 4, min(x, scr.right() - self.width() - 4))
        if y + self.height() > scr.bottom() - 4:
            y = anchor.mapToGlobal(QPoint(0, -gap)).y() - self.height()
        self.move(x, y)
        self.show()

    def _index_at(self, pos: QPointF) -> int:
        for i, (row, rect) in enumerate(self._row_rects()):
            if row["kind"] == "item" and row["enabled"] and rect.contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._index_at(e.position())
        if i != self._hover:
            self._hover = i
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.rect().contains(e.position().toPoint()):
            self.close()
            return
        i = self._index_at(e.position())
        if i >= 0:
            self._trigger(i)

    def _trigger(self, i: int):
        action = self._rows[i]["action"]
        self.close()
        if action is not None:
            QTimer.singleShot(0, action)      # menu fermé avant d'ouvrir un dialogue

    def keyPressEvent(self, e):
        k = e.key()
        items = [i for i, r in enumerate(self._rows) if r["kind"] == "item" and r["enabled"]]
        if k == Qt.Key_Escape:
            self.close()
        elif k in (Qt.Key_Down, Qt.Key_Up) and items:
            if self._hover not in items:
                self._hover = items[0] if k == Qt.Key_Down else items[-1]
            else:
                j = items.index(self._hover) + (1 if k == Qt.Key_Down else -1)
                self._hover = items[j % len(items)]
            self.update()
        elif k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space) and self._hover in items:
            self._trigger(self._hover)
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        self.closed.emit()
        super().closeEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        bg = squircle_path(r.adjusted(.5, .5, -.5, -.5), R_CARD - .5)
        p.fillPath(bg, qc("popup"))
        p.setPen(QPen(qc("popup_line"), 1)); p.drawPath(bg)
        f_item, f_hint, f_label = ui_font(13), ui_font(12), ui_font(11, QFont.Weight.DemiBold)
        for i, (row, rect) in enumerate(self._row_rects()):
            kind = row["kind"]
            if kind == "sep":
                y = rect.center().y()
                p.fillRect(QRectF(rect.left() + 8, y, rect.width() - 16, 1), qc("popup_line"))
                continue
            if kind == "label":
                p.setFont(f_label); p.setPen(qc("muted"))
                p.drawText(rect.adjusted(10, 4, -10, 0), Qt.AlignVCenter | Qt.AlignLeft, row["text"])
                continue
            if i == self._hover:
                p.fillPath(squircle_path(rect, R_ITEM), qc("popup_hover"))
            hint = row["hint"]
            fh = QFontMetricsF(f_hint)
            hw = min(fh.horizontalAdvance(hint), rect.width() * .42) if hint else 0
            p.setFont(f_item)
            p.setPen(qc("text") if row["enabled"] else qc("faint"))
            tr = rect.adjusted(10, 0, -(10 + (hw + 16 if hint else 0)), 0)
            p.drawText(tr, Qt.AlignVCenter | Qt.AlignLeft,
                       QFontMetricsF(f_item).elidedText(row["text"], Qt.ElideMiddle, tr.width()))
            if hint:
                p.setFont(f_hint); p.setPen(qc("muted"))
                p.drawText(rect.adjusted(0, 0, -10, 0), Qt.AlignVCenter | Qt.AlignRight,
                           fh.elidedText(hint, Qt.ElideMiddle, hw + 1))


class Clear(QWidget):
    """Conteneur sans fond : la feuille globale ne peint le fond que des QWidget « nus »."""
