"""
test_map_window.py — Карта испытаний v5

Новое в v5:
  • Полная поддержка групп испытаний (test_groups / test_group_members)
  • Кнопки на карте: Добавить/Удалить испытание, Добавить/Удалить связь
  • Узлы без рёбер отмечаются оранжевой обводкой
  • При добавлении теста с собственной группой — автоматическое слияние
  • Таблица "Связанные испытания" в detail_window остаётся read-only
"""

from __future__ import annotations
import json
import math
from typing import Optional, Dict, List, Tuple, Set, TYPE_CHECKING

if TYPE_CHECKING:
    from database import Database

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsPathItem,
    QApplication, QFrame, QMessageBox, QGraphicsLineItem,
    QListWidget, QListWidgetItem, QSplitter, QAbstractItemView,
    QLineEdit, QFileDialog
)
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QPoint
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPainterPath,
    QPainterPathStroker, QFontMetrics
)

# ──────────────────────────────────────────────────────
STATUS_PALETTE: Dict[str, str] = {
    "Запланировано":  "#5B8CFF",
    "В работе":       "#F0A500",
    "Пройдено":       "#3DBE7A",
    "Не пройдено":    "#E05555",
    "Приостановлено": "#9B59B6",
    "Отменено":       "#888888",
}
DEFAULT_COLOR = "#607080"

NODE_W    = 260
NODE_PAD  = 8
HEADER_H  = 38
LINE_H    = 18
ACCENT_W  = 5    # ширина цветной полосы статуса слева
ARROW_SZ  = 10
GRID      = 20
EDGE_CLR  = "#90A4AE"
EDGE_SEL  = "#FF6B6B"
ORPHAN_COLOR = "#FF9800"


# ──────────────────────────────────────────────────────
#  Данные узла
# ──────────────────────────────────────────────────────
class NodeData:
    def __init__(self, test_id: int, test_number: str, dn: str, pn: str,
                 test_name: str, status: str, construction: str = "",
                 date_end: str = "", result: str = "",
                 x: float = 0.0, y: float = 0.0):
        self.test_id      = test_id
        self.test_number  = test_number
        self.dn           = dn
        self.pn           = pn
        self.test_name    = test_name
        self.status       = status
        self.construction = construction
        self.date_end     = date_end
        self.result       = result
        self.x            = x
        self.y            = y



def _node_h(data: NodeData) -> float:
    """Точная высота карточки через QFontMetrics — совпадает с paint."""
    tw  = int(NODE_W - ACCENT_W - 16)   # ширина текстовой области
    WW  = int(Qt.TextFlag.TextWordWrap)

    def _th(text: str, pt: int, bold: bool = False) -> float:
        if not text:
            return 0.0
        f = QFont("Segoe UI", pt)
        if bold:
            f.setBold(True)
        return float(QFontMetrics(f).boundingRect(0, 0, tw, 10000, WW, text).height())

    h  = float(HEADER_H)
    h += NODE_PAD + _th(data.test_name, 9, True) + NODE_PAD
    if data.construction:
        h += 1 + NODE_PAD
        h += _th("Конструктивные особенности", 7) + 3
        h += _th(data.construction, 8) + NODE_PAD
    if data.result:
        h += 1 + NODE_PAD
        h += _th("Результат", 7) + 3
        h += _th(data.result, 8) + NODE_PAD
    if data.date_end:
        h += 1 + 5 + _th(f"Дата окончания: {data.date_end}", 8) + NODE_PAD
    else:
        h += 4
    return h


# ──────────────────────────────────────────────────────
#  Узел
# ──────────────────────────────────────────────────────
class NodeItem(QGraphicsItem):

    def __init__(self, nd: NodeData, scene: 'MapScene'):
        super().__init__()
        self._nd         = nd
        self._mscene     = scene
        self._hovered    = False
        self._connecting = False
        self._h          = _node_h(nd)
        self.has_edges   = True  # флаг: есть ли у узла рёбра

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setPos(nd.x, nd.y)
        self.setZValue(2)

    @property
    def data(self) -> NodeData:
        return self._nd

    def boundingRect(self) -> QRectF:
        return QRectF(-4, -4, NODE_W + 8, self._h + 8)

    def shape(self) -> QPainterPath:
        p = QPainterPath()
        p.addRoundedRect(QRectF(0, 0, NODE_W, self._h), 10, 10)
        return p

    def paint(self, painter: QPainter, option, widget=None):
        d    = self._nd
        clr  = QColor(STATUS_PALETTE.get(d.status, DEFAULT_COLOR))
        r    = QRectF(0, 0, NODE_W, self._h)
        x0   = float(ACCENT_W + 8)
        tw   = NODE_W - x0 - 8
        WW   = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft
        SEP  = QColor("#143050")
        LBL  = QColor("#8AACBB")    # подписи секций
        W    = QColor("#FFFFFF")    # основной текст белый

        # ── Тень ─────────────────────────────────────────
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 60))
        painter.drawRoundedRect(r.adjusted(3, 4, 3, 4), 10, 10)

        # ── Фон карточки ─────────────────────────────────
        if self._connecting:
            body_clr   = clr.darker(180)
            border_pen = QPen(QColor("#FFD700"), 2.5, Qt.PenStyle.DashLine)
        elif self.isSelected():
            body_clr   = clr.darker(190)
            border_pen = QPen(QColor("#FFFFFF"), 2.5)
        elif self._hovered:
            body_clr   = clr.darker(210)
            border_pen = QPen(QColor("#FFFFFF"), 1.5)
        else:
            body_clr   = clr.darker(230)
            border_pen = QPen(clr.darker(160), 1)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(body_clr)
        painter.drawRoundedRect(r, 10, 10)

        # ── Клиппинг + внутренние заливки ────────────────
        painter.save()
        clip = QPainterPath()
        clip.addRoundedRect(r, 10, 10)
        painter.setClipPath(clip)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(clr)
        painter.drawRect(QRectF(0, 0, ACCENT_W, self._h))   # цветная полоса
        painter.setBrush(clr.darker(340))
        painter.drawRect(QRectF(0, 0, NODE_W, HEADER_H))    # шапка
        painter.restore()

        # ── Граница ──────────────────────────────────────
        painter.setPen(border_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(r, 10, 10)

        # ── Шапка: строка 1 — № (лево) и Статус (право) ─
        h1 = HEADER_H // 2 + 1
        h2 = HEADER_H - h1
        hdr = QRectF(x0, 1, tw, h1)

        painter.setPen(W)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(hdr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         f"№ {d.test_number}")

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(hdr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                         d.status)

        # ── Шапка: строка 2 — DN / PN ────────────────────
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(QRectF(x0, h1, tw, h2),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         f"DN{d.dn}   PN{d.pn}")

        # ── Наименование (жирный белый, 9pt) ─────────────
        y = float(HEADER_H + NODE_PAD)
        painter.setPen(W)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        nr = painter.boundingRect(QRectF(x0, y, tw, 2000), WW, d.test_name)
        painter.drawText(nr, WW, d.test_name)
        y = nr.bottom() + NODE_PAD

        # ── Конструктивные особенности ────────────────────
        if d.construction:
            painter.setPen(QPen(SEP, 1))
            painter.drawLine(int(x0), int(y), NODE_W - 8, int(y))
            y += NODE_PAD

            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(LBL)
            lr = painter.boundingRect(QRectF(x0, y, tw, 200),
                                      Qt.TextFlag.TextWordWrap, "Конструктивные особенности")
            painter.drawText(lr, Qt.TextFlag.TextWordWrap, "Конструктивные особенности")
            y = lr.bottom() + 3

            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(W)
            cr = painter.boundingRect(QRectF(x0, y, tw, 2000), WW, d.construction)
            painter.drawText(cr, WW, d.construction)
            y = cr.bottom() + NODE_PAD

        # ── Результат ─────────────────────────────────────
        if d.result:
            painter.setPen(QPen(SEP, 1))
            painter.drawLine(int(x0), int(y), NODE_W - 8, int(y))
            y += NODE_PAD

            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(LBL)
            lr = painter.boundingRect(QRectF(x0, y, tw, 200),
                                      Qt.TextFlag.TextWordWrap, "Результат")
            painter.drawText(lr, Qt.TextFlag.TextWordWrap, "Результат")
            y = lr.bottom() + 3

            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(W)
            rr = painter.boundingRect(QRectF(x0, y, tw, 2000), WW, d.result)
            painter.drawText(rr, WW, d.result)
            y = rr.bottom() + NODE_PAD

        # ── Дата окончания ────────────────────────────────
        if d.date_end:
            painter.setPen(QPen(SEP, 1))
            painter.drawLine(int(x0), int(y), NODE_W - 8, int(y))
            y += 5
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(W)
            dr = painter.boundingRect(QRectF(x0, y, tw, 200),
                                      WW, f"Дата окончания: {d.date_end}")
            painter.drawText(dr, WW, f"Дата окончания: {d.date_end}")

        # ── Обводка для узлов без связей ─────────────────
        if not self.has_edges:
            painter.setPen(QPen(QColor(ORPHAN_COLOR), 2.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(r, 10, 10)

    def hoverEnterEvent(self, e):
        self._hovered = True
        self.update()
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def hoverLeaveEvent(self, e):
        self._hovered = False
        self.update()
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self._nd.x = round(value.x() / GRID) * GRID
            self._nd.y = round(value.y() / GRID) * GRID
            self._mscene.update_edges_for_node(self)
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            src = self._mscene.connect_src
            if src is not None:
                if src is not self:
                    self._mscene.finish_connect(src, self)
                else:
                    self._mscene.cancel_connect()
                event.accept()
                return
            if self._mscene.waiting_first_node:
                self._mscene.start_connect(self)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._mscene.request_save()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self._mscene.sig_open_test.emit(self._nd.test_id)
        event.accept()

    def center_pt(self) -> QPointF:
        return self.scenePos() + QPointF(NODE_W / 2, self._h / 2)

    def edge_pt(self, toward: QPointF) -> QPointF:
        cx = self.scenePos().x() + NODE_W / 2
        cy = self.scenePos().y() + self._h / 2
        dx, dy = toward.x() - cx, toward.y() - cy
        if dx == 0 and dy == 0:
            return QPointF(cx, cy)
        hw, hh = NODE_W / 2, self._h / 2
        if abs(dx) * hh > abs(dy) * hw:
            sx = hw if dx > 0 else -hw
            sy = dy * sx / dx
        else:
            sy = hh if dy > 0 else -hh
            sx = dx * sy / dy if dy != 0 else 0.0
        return QPointF(cx + sx, cy + sy)


# ──────────────────────────────────────────────────────
#  Ребро с кубическим Безье
# ──────────────────────────────────────────────────────
class EdgeItem(QGraphicsPathItem):

    def __init__(self, src: NodeItem, dst: NodeItem, side: int = 0):
        super().__init__()
        self.src  = src
        self.dst  = dst
        self.side = side
        self._hov = False
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setZValue(1)
        self._rebuild()

    def _rebuild(self):
        p1 = self.src.center_pt()
        p2 = self.dst.center_pt()
        e1 = self.src.edge_pt(p2)
        e2 = self.dst.edge_pt(p1)

        dx = e2.x() - e1.x()
        dy = e2.y() - e1.y()
        dist = math.hypot(dx, dy) or 1

        bend = min(dist * 0.10, 120)
        nx, ny = -dy / dist, dx / dist
        sign = 1.0 if self.side == 0 else -1.0

        c1 = QPointF(e1.x() + dx * 0.25 + nx * bend * sign,
                     e1.y() + dy * 0.25 + ny * bend * sign)
        c2 = QPointF(e1.x() + dx * 0.75 + nx * bend * sign,
                     e1.y() + dy * 0.75 + ny * bend * sign)

        path = QPainterPath(e1)
        path.cubicTo(c1, c2, e2)

        ang = math.atan2(e2.y() - c2.y(), e2.x() - c2.x())
        for sign_arr in (+1, -1):
            ap = QPointF(
                e2.x() - ARROW_SZ * math.cos(ang - sign_arr * math.pi / 7),
                e2.y() - ARROW_SZ * math.sin(ang - sign_arr * math.pi / 7)
            )
            path.moveTo(e2)
            path.lineTo(ap)
        self.setPath(path)

    def update_path(self):
        self._rebuild()
        self.update()

    def paint(self, painter, option, widget=None):
        active = self._hov or self.isSelected()
        painter.setPen(QPen(
            QColor(EDGE_SEL if active else EDGE_CLR),
            2.5 if active else 1.8,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin
        ))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path())

    def shape(self):
        st = QPainterPathStroker()
        st.setWidth(14)
        return st.createStroke(self.path())

    def hoverEnterEvent(self, e):
        self._hov = True
        self.update()
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hoverLeaveEvent(self, e):
        self._hov = False
        self.update()


# ──────────────────────────────────────────────────────
#  Сцена
# ──────────────────────────────────────────────────────
class MapScene(QGraphicsScene):
    sig_open_test      = Signal(int)
    sig_save           = Signal()
    sig_link_added     = Signal(int, int)
    sig_link_removed   = Signal(int, int)
    sig_group_changed  = Signal()  # Новый сигнал при изменении группы

    def __init__(self):
        super().__init__()
        self.nodes: Dict[int, NodeItem] = {}
        self.edges: List[EdgeItem]      = []
        self.connect_src: Optional[NodeItem] = None
        self.waiting_first_node: bool        = False
        self._tmp_line: Optional[QGraphicsLineItem] = None
        self.group_id: Optional[int] = None
        self.viewer_mode: bool = False

    def add_node(self, nd: NodeData) -> NodeItem:
        item = NodeItem(nd, self)
        self.addItem(item)
        self.nodes[nd.test_id] = item
        return item

    def add_edge(self, id1: int, id2: int) -> Optional[EdgeItem]:
        if id1 not in self.nodes or id2 not in self.nodes:
            return None
        for e in self.edges:
            if {e.src.data.test_id, e.dst.data.test_id} == {id1, id2}:
                return None

        side = 0
        for e in self.edges:
            if (e.src.data.test_id == id2 and e.dst.data.test_id == id1):
                if e.side != 1:
                    e.side = 1
                    e.update_path()
                side = 0
                break

        edge = EdgeItem(self.nodes[id1], self.nodes[id2], side=side)
        self.addItem(edge)
        self.edges.append(edge)
        return edge

    def remove_selected_edges(self):
        removed: List[Tuple[int, int]] = []
        for item in list(self.selectedItems()):
            if isinstance(item, EdgeItem):
                removed.append((item.src.data.test_id, item.dst.data.test_id))
                self.edges.remove(item)
                self.removeItem(item)
        for id1, id2 in removed:
            self.sig_link_removed.emit(id1, id2)
        if removed:
            self.sig_save.emit()
            self._update_orphan_status()

    def update_edges_for_node(self, node: NodeItem):
        for e in self.edges:
            if e.src is node or e.dst is node:
                e.update_path()

    def _update_orphan_status(self):
        """Обновляет флаг has_edges для узлов: нет рёбер → оранжевая обводка."""
        for node in self.nodes.values():
            has_edges = any(e.src is node or e.dst is node for e in self.edges)
            node.has_edges = has_edges
            node.update()

    def request_save(self):
        self.sig_save.emit()

    def enter_connect_mode(self):
        if self.viewer_mode:
            return
        self.waiting_first_node = True
        self.connect_src = None

    def start_connect(self, node: NodeItem):
        self.waiting_first_node = False
        self.connect_src = node
        node._connecting = True
        node.update()
        self._tmp_line = QGraphicsLineItem()
        self._tmp_line.setPen(QPen(QColor("#FFD700"), 2, Qt.PenStyle.DashLine))
        self._tmp_line.setZValue(20)
        self.addItem(self._tmp_line)

    def finish_connect(self, src: NodeItem, dst: NodeItem):
        self._clear_connect_ui()
        self.sig_link_added.emit(src.data.test_id, dst.data.test_id)
        self._update_orphan_status()

    def cancel_connect(self):
        self._clear_connect_ui()
        self.sig_link_added.emit(-1, -1)

    def _clear_connect_ui(self):
        self.waiting_first_node = False
        if self.connect_src:
            self.connect_src._connecting = False
            self.connect_src.update()
            self.connect_src = None
        if self._tmp_line:
            self.removeItem(self._tmp_line)
            self._tmp_line = None

    def mouseMoveEvent(self, event):
        if self._tmp_line and self.connect_src:
            sp = self.connect_src.center_pt()
            ep = event.scenePos()
            self._tmp_line.setLine(sp.x(), sp.y(), ep.x(), ep.y())
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_connect()
        elif event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            if not self.viewer_mode:
                self.remove_selected_edges()
        super().keyPressEvent(event)


# ──────────────────────────────────────────────────────
#  View
# ──────────────────────────────────────────────────────
class MapView(QGraphicsView):
    def __init__(self, scene: MapScene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QBrush(QColor("#1E2329")))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._zoom       = 1.0
        self._panning    = False
        self._pan_origin = QPoint()
        # Большой scene rect гарантирует, что скроллбары всегда имеют диапазон,
        # иначе при маленьком масштабе пан блокируется (диапазон = 0).
        scene.setSceneRect(QRectF(-5000, -5000, 10000, 10000))

    def fit_all(self):
        r = self.scene().itemsBoundingRect()
        if r.isNull():
            self.scene().setSceneRect(QRectF(-5000, -5000, 10000, 10000))
            return
        padded = r.adjusted(-80, -80, 80, 80)
        self.fitInView(padded, Qt.AspectRatioMode.KeepAspectRatio)
        current_scale = self.transform().m11()
        max_scale = 1.2
        if current_scale > max_scale:
            factor = max_scale / current_scale
            self.scale(factor, factor)
            self._zoom = max_scale
        # Восстанавливаем большой scene rect — иначе пан заблокирован
        # при маленьком масштабе (скроллбары имеют диапазон 0).
        self.scene().setSceneRect(r.adjusted(-3000, -3000, 3000, 3000))

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self._zoom = max(0.1, min(self._zoom * factor, 5.0))
        self.scale(factor, factor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.pos())
            if item is None:
                self._panning = True
                self._pan_origin = event.pos()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._panning:
            delta = event.pos() - self._pan_origin
            self._pan_origin = event.pos()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._panning and event.button() == Qt.MouseButton.LeftButton:
            self._panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        super().drawBackground(painter, rect)
        painter.setPen(QPen(QColor("#252C38"), 1))
        l = int(rect.left())  - (int(rect.left())  % GRID)
        t = int(rect.top())   - (int(rect.top())   % GRID)
        x = l
        while x < rect.right():
            painter.drawLine(x, int(rect.top()), x, int(rect.bottom()))
            x += GRID
        y = t
        while y < rect.bottom():
            painter.drawLine(int(rect.left()), y, int(rect.right()), y)
            y += GRID


# ──────────────────────────────────────────────────────
#  Главное окно карты
# ──────────────────────────────────────────────────────
class TestMapWindow(QDialog):

    def __init__(self, parent=None, focus_id: Optional[int] = None, viewer: bool = False):
        super().__init__(parent)
        self._main    = parent
        self.focus_id = focus_id
        self._group_id: Optional[int] = None
        self._viewer  = viewer

        self.setWindowTitle("Карта испытаний")
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowMaximizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width() * 0.88), int(screen.height() * 0.88))

        self._scene = MapScene()
        self._scene.sig_open_test.connect(self._open_test_view)
        self._scene.sig_save.connect(self._save_layout)
        self._scene.sig_link_added.connect(self._on_link_added)
        self._scene.sig_link_removed.connect(self._on_link_removed)

        self._build_ui()
        self._load_tree(focus_id)

    # ── UI ──────────────────────────────────────────
    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)
        splitter.setStyleSheet("QSplitter::handle{background:#2A3040;}")

        # ── левая панель ─────────────────────────────
        left = QFrame()
        left.setMinimumWidth(220)
        left.setStyleSheet("background:#16191F; border-right:1px solid #2A3040;")
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(0)

        hdr = QLabel("  Все испытания")
        hdr.setFixedHeight(40)
        hdr.setStyleSheet("color:#90A4AE;font:bold 13px 'Segoe UI';"
                          "background:#12151A;border-bottom:1px solid #2A3040;")
        lv.addWidget(hdr)

        self._list = QListWidget()
        self._list.setStyleSheet(
            "QListWidget{background:#16191F;color:#CBD5E0;font:12px 'Segoe UI';"
            "border:none;outline:none;}"
            "QListWidget::item{padding:10px 12px;border-bottom:1px solid #22293A;color:#CBD5E0;}"
            "QListWidget::item:selected{background:#2A3D5A;color:#FFF;}"
            "QListWidget::item:hover{background:#1E2840;}"
        )
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list.itemClicked.connect(self._list_click)
        self._list.itemDoubleClicked.connect(self._list_dbl)
        lv.addWidget(self._list)

        hint = QLabel("  1×клик → найти\n  2×клик → открыть")
        hint.setStyleSheet("color:#506070;font:9px 'Segoe UI';"
                           "background:#12151A;padding:6px;")
        hint.setFixedHeight(36)
        lv.addWidget(hint)

        splitter.addWidget(left)

        # ── правая часть ─────────────────────────────
        right = QFrame()
        right.setStyleSheet("background:#1E2329;")
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)

        # тулбар
        toolbar = QFrame()
        toolbar.setFixedHeight(138)
        toolbar.setStyleSheet("background:#16191F;border-bottom:1px solid #2A3040;")
        tb = QVBoxLayout(toolbar)
        tb.setContentsMargins(12, 4, 12, 4)
        tb.setSpacing(4)

        # Строка 0: серия испытаний (центрировано)
        self._series_lbl = QLabel("")
        self._series_lbl.setFixedHeight(22)
        self._series_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._series_lbl.setStyleSheet(
            "color:#FFD580;font:bold 12px 'Segoe UI';background:transparent;"
        )
        tb.addWidget(self._series_lbl)

        # Строка 1: название и кнопки управления тестами
        row1 = QHBoxLayout()
        self._title_lbl = QLabel("Карта испытаний")
        self._title_lbl.setStyleSheet(
            "color:#FFF;font:bold 14px 'Segoe UI';background:transparent;")
        row1.addWidget(self._title_lbl)
        row1.addStretch()

        def mkbtn(text, tip, color="#2A3040"):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setFixedHeight(36)
            b.setMinimumWidth(120)
            b.setStyleSheet(
                f"QPushButton{{background:{color};color:#FFF;border:1px solid #3D4F60;"
                f"border-radius:6px;padding:0 12px;font:12px 'Segoe UI';}}"
                f"QPushButton:hover{{background:#3D4F60;}}"
                f"QPushButton:pressed{{background:#111820;}}"
            )
            return b

        self._btn_add_test = mkbtn("➕ Добавить испытание", "Добавить испытание в группу", "#1A3A5C")
        self._btn_add_test.clicked.connect(self._add_test_to_group)

        self._btn_del_test = mkbtn("❌ Удалить испытание", "Удалить испытание из группы", "#5C1A1A")
        self._btn_del_test.clicked.connect(self._remove_test_from_group)

        btn_close = mkbtn("✕ Закрыть", "Закрыть карту", "#5C1A1A")
        btn_close.clicked.connect(self.close)

        if self._viewer:
            viewer_badge = QLabel("  🔒 Режим просмотра  ")
            viewer_badge.setStyleSheet(
                "color:#FFE4B0;font:bold 10px 'Segoe UI';"
                "background:#7A3500;border-radius:4px;padding:2px 6px;"
                "border:1px solid #A0520A;"
            )
            row1.addWidget(viewer_badge)

        row1.addWidget(self._btn_add_test)
        row1.addWidget(self._btn_del_test)
        row1.addWidget(btn_close)
        tb.addLayout(row1)

        # Строка 2: управление связями и другое
        row2 = QHBoxLayout()

        self._btn_conn = mkbtn("╱ Добавить связь", "Соедините два узла", "#1A3A5C")
        self._btn_conn.setCheckable(True)
        self._btn_conn.toggled.connect(self._toggle_connect)

        self._btn_del_link = mkbtn("⌫ Удалить связь", "Выделите связь → Delete", "#5C1A1A")
        self._btn_del_link.clicked.connect(self._scene.remove_selected_edges)

        btn_fit = mkbtn("🔍 Вписать", "Вписать в экран")
        btn_fit.clicked.connect(lambda: self._view.fit_all())

        btn_reload = mkbtn("↺ Обновить", "Перечитать из БД")
        btn_reload.clicked.connect(lambda: self._load_tree(self.focus_id))

        self._btn_series_report = mkbtn("📄 Отчёт по серии",
                                        "Сформировать PDF-отчёт по текущей серии испытаний", "#1A4C2E")
        self._btn_series_report.clicked.connect(self._export_series_report)

        row2.addWidget(self._btn_conn)
        row2.addWidget(self._btn_del_link)
        row2.addWidget(btn_fit)
        row2.addWidget(btn_reload)
        row2.addWidget(self._btn_series_report)
        row2.addStretch()

        if self._viewer:
            for btn in (self._btn_add_test, self._btn_del_test,
                        self._btn_conn, self._btn_del_link):
                btn.setEnabled(False)
                btn.setToolTip("Недоступно в режиме просмотра")
        tb.addLayout(row2)

        rv.addWidget(toolbar)

        self._view = MapView(self._scene)
        rv.addWidget(self._view)

        # легенда
        leg = QFrame()
        leg.setFixedHeight(28)
        leg.setStyleSheet("background:#12151A;border-top:1px solid #2A3040;")
        ll = QHBoxLayout(leg)
        ll.setContentsMargins(10, 2, 10, 2)
        ll.setSpacing(10)
        for st, clr in STATUS_PALETTE.items():
            d = QLabel("●")
            d.setStyleSheet(f"color:{clr};font:13px;background:transparent;")
            lb = QLabel(st)
            lb.setStyleSheet("color:#607080;font:10px 'Segoe UI';background:transparent;")
            ll.addWidget(d)
            ll.addWidget(lb)
        ll.addStretch()
        hint2 = QLabel("Кол-во = масштаб  |  ЛКМ на пусто = пан  |  Del = удалить связь")
        hint2.setStyleSheet("color:#384858;font:9px 'Segoe UI';background:transparent;")
        ll.addWidget(hint2)
        rv.addWidget(leg)

        splitter.addWidget(right)
        splitter.setSizes([320, self.width() - 320])
        root.addWidget(splitter)

    # ── Загрузка дерева/группы ────────────────────────
    def _load_tree(self, focus_id: Optional[int]):
        """Загружает группу испытаний на карту.
        
        v5: Загружает явную группу из test_group_members, не BFS по рёбрам.
        Если тест одинокий (без группы), создаёт новую группу и показывает его узел.
        """
        self._scene.clear()
        self._scene.nodes.clear()
        self._scene.edges.clear()
        self._fill_list()

        if focus_id is None:
            return

        db = self._get_db()
        if db is None:
            self._demo_data()
            return

        # Определяем группу: либо по focus_id, либо создаём новую
        group_id = db.get_group_id_for_test(focus_id)
        if group_id is None:
            # focus_id не в группе — создаём новую
            group_id = db.get_or_create_group()
            # И добавляем focus_id в неё
            db.add_test_to_group(focus_id, group_id)
        
        self._group_id = group_id
        self._scene.group_id = group_id

        # Загружаем всех членов группы (теперь гарантировано есть хотя бы focus_id)
        member_ids = db.get_group_members(group_id)
        
        if not member_ids:
            # На случай если что-то пошло не так — показываем пустую карту
            self._title_lbl.setText("Группа пуста")
            return

        # Загружаем данные испытаний
        all_tests = db.get_all_tests_for_map()
        tests_map = {t[0]: t for t in all_tests}

        # Загружаем рёбра только для членов этой группы
        all_links = db.get_all_links()
        group_links = [(a, b) for a, b in all_links if a in member_ids and b in member_ids]

        auto_pos  = self._hlayout([tests_map[mid] for mid in member_ids if mid in tests_map], group_links)
        layout    = db.get_map_layout() or {}

        # Добавляем узлы
        for member_id in member_ids:
            if member_id not in tests_map:
                continue
            t = tests_map[member_id]
            tid = t[0]
            key = str(tid)
            x, y = layout[key] if key in layout else auto_pos.get(tid, (0.0, 0.0))
            nd = NodeData(
                test_id=int(tid),
                test_number=str(t[1]),
                dn=str(t[2]),
                pn=str(t[3]),
                test_name=str(t[4]),
                status=str(t[5]),
                construction=str(t[6]) if len(t) > 6 and t[6] else "",
                date_end=str(t[7]) if len(t) > 7 and t[7] else "",
                result=str(t[8]) if len(t) > 8 and t[8] else "",
                x=float(x), y=float(y)
            )
            self._scene.add_node(nd)

        # Добавляем рёбра
        for a, b in group_links:
            self._scene.add_edge(a, b)

        self._scene._update_orphan_status()

        # В режиме просмотра — запрещаем перемещение узлов
        self._scene.viewer_mode = self._viewer
        if self._viewer:
            for node in self._scene.nodes.values():
                node.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)

        QApplication.processEvents()
        self._view.fit_all()

        if focus_id in self._scene.nodes:
            self._view.centerOn(self._scene.nodes[focus_id])

        # Обновляем заголовок — всегда показываем текущее (focus) испытание
        focus_test = tests_map.get(focus_id)
        if focus_test:
            focus_number = focus_test[1]
            other_members = [mid for mid in member_ids if mid != focus_id]
            if not other_members:
                self._title_lbl.setText(f"№{focus_number} (одиночное)")
            else:
                other_numbers = [str(tests_map[mid][1]) for mid in other_members if mid in tests_map]
                count = len(other_numbers)
                nums_str = ", ".join(other_numbers)
                self._title_lbl.setText(f"№{focus_number} (связан с {count} шт: {nums_str})")
        else:
            self._title_lbl.setText(f"Карта испытаний  —  {len(member_ids)} шт.")

        # Автоназначаем серию (ретроактивно для старых данных: если есть связи, но нет серии)
        if group_links and not db.get_series_number(self._group_id):
            from datetime import datetime
            db.assign_series_number(self._group_id, datetime.now().year)

        self._update_series_label()

    def _update_series_label(self):
        """Обновляет строку серии испытаний в заголовке карты."""
        db = self._get_db()
        if db is None or self._group_id is None:
            self._series_lbl.setText("")
            return
        series_num = db.get_series_number(self._group_id)
        if series_num:
            self._series_lbl.setText(f"Серия испытаний  №{series_num}")
        else:
            self._series_lbl.setText("")

    def _fill_list(self):
        self._list.clear()
        db = self._get_db()
        if db is None:
            return
        for t in db.get_all_tests_for_map():
            tid, num, dn, pn, name, status = t[0], t[1], t[2], t[3], t[4], t[5]
            item = QListWidgetItem(f"№{num}  DN{dn} PN{pn}\n{name}")
            item.setData(Qt.ItemDataRole.UserRole, int(tid))
            self._list.addItem(item)

    def _hlayout(self, tests, links) -> Dict[int, Tuple[float, float]]:
        ids = {t[0] for t in tests}
        children: Dict[int, Set[int]] = {tid: set() for tid in ids}
        parents: Dict[int, Set[int]] = {tid: set() for tid in ids}
        for a, b in links:
            if a in ids and b in ids:
                children[a].add(b)
                parents[b].add(a)

        roots = [t for t in ids if not parents[t]] or [next(iter(ids), None)]
        roots = [r for r in roots if r is not None]
        
        level: Dict[int, int] = {r: 0 for r in roots}
        q = list(roots)
        while q:
            cur = q.pop(0)
            for ch in children[cur]:
                if ch not in level:
                    level[ch] = level[cur] + 1
                    q.append(ch)
        for tid in ids:
            if tid not in level:
                level[tid] = max((level.values() if level else [0])) + 1

        levels: Dict[int, List[int]] = {}
        for tid, lv in level.items():
            levels.setdefault(lv, []).append(tid)

        pos: Dict[int, Tuple[float, float]] = {}
        for lv, ns in sorted(levels.items()):
            for i, tid in enumerate(ns):
                pos[tid] = (lv * (NODE_W + 80),
                            (i - (len(ns) - 1) / 2.0) * 160)
        return pos

    def _demo_data(self):
        demo = [
            NodeData(1, "26-105", "200", "160", "Ресурсное испытание A",
                     "Пройдено", "Фторопласт", "15.03.2025",
                     "Соответствует требованиям ТУ", x=-360, y=-80),
            NodeData(2, "26-130", "200", "160", "Испытание C",
                     "Не пройдено", "FTT", "20.05.2025",
                     "Не соответствует по герметичности", x=0, y=-160),
            NodeData(3, "26-134", "200", "160", "Испытание D",
                     "В работе", "Фторопласт V2", "", x=0, y=80),
        ]
        for d in demo:
            self._scene.add_node(d)
        for a, b in [(1, 2), (2, 3)]:
            self._scene.add_edge(a, b)
        self._scene._update_orphan_status()
        QApplication.processEvents()
        self._view.fit_all()

    # ── действия ───────────────────────────────────────
    def _list_click(self, item: QListWidgetItem):
        tid = item.data(Qt.ItemDataRole.UserRole)
        self._scene.clearSelection()
        if tid in self._scene.nodes:
            node = self._scene.nodes[tid]
            node.setSelected(True)
            self._view.centerOn(node)

    def _list_dbl(self, item: QListWidgetItem):
        tid = item.data(Qt.ItemDataRole.UserRole)
        self._load_tree(tid)

    def _add_test_to_group(self):
        """Добавить испытание в текущую группу."""
        db = self._get_db()
        if db is None:
            QMessageBox.warning(self, "Ошибка", "БД не доступна")
            return
        if self._group_id is None:
            QMessageBox.warning(self, "Ошибка", "Группа не выбрана")
            return

        all_tests = db.get_all_tests_for_map()
        current_members = set(db.get_group_members(self._group_id))

        def _sort_key(t):
            parts = str(t[1]).split('-')
            try:
                return (-int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
            except (ValueError, IndexError):
                return (0, 0)

        available = sorted(
            [t for t in all_tests if t[0] not in current_members],
            key=_sort_key
        )

        if not available:
            QMessageBox.information(self, "Информация", "Все испытания уже добавлены в группу")
            return

        # ── Стилизованный диалог ─────────────────────
        dialog = QDialog(self)
        dialog.setWindowTitle("Добавить испытание")
        dialog.setMinimumSize(600, 580)
        dialog.setStyleSheet("""
            QDialog { background: #343c46; }
            QLabel { color: #90A4AE; font: 11px 'Segoe UI'; background: transparent; }
            QLineEdit {
                background: #12151A; color: #CBD5E0; font: 12px 'Segoe UI';
                border: 1px solid #3D4F60; border-radius: 6px; padding: 6px 10px;
            }
            QLineEdit:focus { border: 1px solid #5B8CFF; }
            QListWidget {
                background: #16191F; color: #CBD5E0; font: 12px 'Segoe UI';
                border: 1px solid #2A3040; border-radius: 6px; outline: none;
            }
            QListWidget::item { padding: 8px 12px; border-bottom: 1px solid #22293A; }
            QListWidget::item:selected { background: #2A3D5A; color: #FFF; }
            QListWidget::item:hover { background: #1E2840; }
            QPushButton {
                background: #2A3040; color: #CBD5E0; border: 1px solid #3D4F60;
                border-radius: 6px; padding: 6px 20px; font: 12px 'Segoe UI';
            }
            QPushButton:hover { background: #3D4F60; color: #FFF; }
            QPushButton:pressed { background: #111820; }
        """)

        dlayout = QVBoxLayout(dialog)
        dlayout.setContentsMargins(16, 16, 16, 16)
        dlayout.setSpacing(10)

        title_lbl = QLabel("Добавить испытание в группу")
        title_lbl.setStyleSheet("color:#FFF;font:bold 14px 'Segoe UI';")
        dlayout.addWidget(title_lbl)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background:#2A3040;border:none;max-height:1px;")
        dlayout.addWidget(sep)

        search_lbl = QLabel("Поиск по номеру, DN/PN или названию:")
        dlayout.addWidget(search_lbl)

        search = QLineEdit()
        search.setPlaceholderText("Например: 25-003  или  DN200  или  ресурсное...")
        search.setFixedHeight(36)
        search.setClearButtonEnabled(True)
        dlayout.addWidget(search)

        count_lbl = QLabel(f"Доступно: {len(available)}")
        count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        dlayout.addWidget(count_lbl)

        lst = QListWidget()
        lst.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        dlayout.addWidget(lst)

        def _populate(filter_text: str = ""):
            lst.clear()
            ft = filter_text.lower().strip()
            shown = 0
            for t in available:
                num = str(t[1]); dn = str(t[2]); pn = str(t[3])
                name = str(t[4]); status = str(t[5])
                haystack = f"{num} {dn} {pn} {name} {status}".lower()
                if ft and ft not in haystack:
                    continue
                item = QListWidgetItem()
                item.setText(f"№{num}   DN{dn}  PN{pn}   {status}\n{name}")
                item.setData(Qt.ItemDataRole.UserRole, int(t[0]))
                lst.addItem(item)
                shown += 1
            count_lbl.setText(
                f"Показано: {shown} из {len(available)}" if ft
                else f"Доступно: {len(available)}"
            )
            if lst.count():
                lst.setCurrentRow(0)

        _populate()
        search.textChanged.connect(_populate)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("background:#2A3040;border:none;max-height:1px;")
        dlayout.addWidget(sep2)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Отмена")
        btn_add = QPushButton("➕  Добавить")
        btn_add.setStyleSheet(
            "QPushButton{background:#1A3A5C;color:#FFF;border:1px solid #3D4F60;"
            "border-radius:6px;padding:6px 20px;font:bold 12px 'Segoe UI';}"
            "QPushButton:hover{background:#2A5A8C;}"
            "QPushButton:pressed{background:#111820;}"
        )
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_add)
        dlayout.addLayout(btn_row)

        selected_test_id = None

        def on_ok():
            nonlocal selected_test_id
            cur = lst.currentItem()
            if cur:
                selected_test_id = cur.data(Qt.ItemDataRole.UserRole)
                dialog.accept()

        btn_add.clicked.connect(on_ok)
        lst.itemActivated.connect(lambda _: on_ok())
        btn_cancel.clicked.connect(dialog.reject)
        search.returnPressed.connect(on_ok)

        if dialog.exec() == QDialog.DialogCode.Accepted and selected_test_id:
            other_group = db.get_group_id_for_test(selected_test_id)
            if other_group and other_group != self._group_id:
                reply = QMessageBox.warning(
                    self, "Слияние групп",
                    "Это испытание уже принадлежит другой группе.\nОбъединить группы?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    db.merge_groups(other_group, self._group_id)
                else:
                    return
            db.add_test_to_group(selected_test_id, self._group_id)
            self._load_tree(self.focus_id)
            self._scene.sig_group_changed.emit()

    def _remove_test_from_group(self):
        """Удалить выбранное испытание из группы."""
        db = self._get_db()
        if db is None:
            return

        # Ищем выбранный узел на карте
        selected_nodes = [item for item in self._scene.selectedItems()
                         if isinstance(item, NodeItem)]
        if not selected_nodes:
            QMessageBox.information(self, "Информация", "Выделите испытание на карте")
            return

        node = selected_nodes[0]
        test_id = node.data.test_id

        reply = QMessageBox.warning(
            self, "Удаление испытания",
            f"Удалить испытание {node.data.test_number} из группы?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Удаляем все рёбра, связанные с этим узлом
        edges_to_remove = [e for e in self._scene.edges
                          if e.src.data.test_id == test_id or e.dst.data.test_id == test_id]
        for e in edges_to_remove:
            db.remove_link(e.src.data.test_id, e.dst.data.test_id)
            self._scene.edges.remove(e)
            self._scene.removeItem(e)

        # Удаляем из группы
        db.remove_test_from_group(test_id)
        self._scene.removeItem(node)
        del self._scene.nodes[test_id]

        self._scene.sig_group_changed.emit()
        self._save_layout()
        self._load_tree(self.focus_id)

    def _toggle_connect(self, checked: bool):
        if not checked:
            self._scene.cancel_connect()
            self._btn_conn.setText("╱ Добавить связь")
            return
        self._scene.enter_connect_mode()
        self._btn_conn.setText("╱ Кликните первый узел…")

    def _on_link_added(self, id1: int, id2: int):
        if id1 == -1:
            self._btn_conn.setChecked(False)
            self._btn_conn.setText("╱ Добавить связь")
            return

        self._btn_conn.setChecked(False)
        self._btn_conn.setText("╱ Добавить связь")

        db = self._get_db()
        if db is None:
            self._scene.add_edge(id1, id2)
            return

        existing = {r[0] for r in db.get_links(id1)}
        if id2 in existing:
            QMessageBox.information(self, "Связь", "Такая связь уже существует.")
            return

        db.add_link(id1, id2)
        self._scene.add_edge(id1, id2)
        self._save_layout()

        # Первая связь в группе — порождает серию испытаний
        if self._group_id and not db.get_series_number(self._group_id):
            from datetime import datetime
            db.assign_series_number(self._group_id, datetime.now().year)
        self._update_series_label()

    def _on_link_removed(self, id1: int, id2: int):
        db = self._get_db()
        if db is None:
            return
        try:
            db.remove_link(id1, id2)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось удалить связь:\n{e}")

    def _open_test_view(self, test_id: int):
        if self._main and hasattr(self._main, 'view_test_by_id'):
            dlg = self._main.view_test_by_id(test_id)

    def _save_layout(self):
        db = self._get_db()
        if db is None:
            return
        new_pos = {str(tid): [node.data.x, node.data.y]
                   for tid, node in self._scene.nodes.items()}
        existing = db.get_map_layout() or {}
        existing.update(new_pos)
        db.save_map_layout(existing)

    def _export_series_report(self):
        """Формирует PDF «Отчёт по результатам испытаний...» по текущей серии.

        Отчёт — хронология событий серии (одна строка = одно испытание).
        Данные собираются напрямую из БД (series_report_data), верстаются
        альбомным PDF (series_report) в фоновом потоке (report_worker)."""
        db = self._get_db()
        if db is None:
            QMessageBox.warning(self, "Ошибка", "База данных недоступна")
            return
        if self._group_id is None:
            QMessageBox.information(self, "Отчёт по серии",
                                    "Серия не выбрана. Откройте испытание на карте.")
            return

        series_num = db.get_series_number(self._group_id)
        if not series_num:
            QMessageBox.information(
                self, "Отчёт по серии",
                "Для этой группы ещё не сформирована серия.\n\n"
                "Серия появляется, когда между испытаниями добавлена хотя бы одна связь.")
            return

        try:
            from series_report_data import collect_series
            data = collect_series(db, self._group_id)
        except Exception as e:
            QMessageBox.critical(self, "Отчёт по серии", f"Не удалось собрать данные серии:\n{e}")
            return

        if not data or not data.get("rows"):
            QMessageBox.information(self, "Отчёт по серии", "В серии нет данных для отчёта.")
            return

        default_name = f"Отчёт_по_серии_{str(series_num).replace(' ', '_')}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт по серии", default_name, "PDF файлы (*.pdf)")
        if not path:
            return

        from series_report import generate_series_pdf
        from report_worker import generate_report_async
        generate_report_async(self, data, path, generate_fn=generate_series_pdf)

    def _get_db(self) -> Optional["Database"]:
        """Возвращает объект Database из главного окна (если доступен).
        Тип Database импортирован только для проверки типов (TYPE_CHECKING),
        чтобы избежать циклического импорта во время выполнения."""
        if self._main is not None and hasattr(self._main, 'db'):
            return self._main.db
        return None
