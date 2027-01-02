import math

import pyqtgraph as pg
from PyQt6.QtCore import QPointF, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import (
    QFocusEvent,
    QFont,
    QFontMetrics,
    QKeyEvent,
    QKeySequence,
    QShowEvent,
)
from PyQt6.QtWidgets import QGraphicsSceneMouseEvent, QWidget

from res.constants import (
    LABEL_HEIGHT_RATIO,
    LEFT_AXIS_WIDTH,
    MIN_LABEL_FONT_SIZE,
    NODE_H_MARGIN,
    NODE_V_MARGIN,
    SAME_NODE_PIXEL_THRESH,
)
from ui.annotation.annotation_view_model import AnnotationViewModel
from ui.annotation.component.label_view import LabelView
from ui.annotation.component.node_view import NodeView
from ui.annotation.component.tier_selection_indicator import TierSelectionIndicator
from ui.annotation.state.annotation_label_state import AnnotationLabelState
from ui.annotation.state.annotation_node_state import AnnotationNodeState
from ui.annotation.state.annotation_state import AnnotationState
from ui.base.state import State
from ui.common.context_menu_hint import ContextMenuHintAction
from ui.common.document_plot import DocumentPlot
from ui.common.loading_overlay import LoadingOverlay
from ui.document.state.load_progress_state import LoadProgressState


class AnnotationPlot(DocumentPlot):
    minimum_height_changed = pyqtSignal()

    def __init__(
        self,
        view_model: AnnotationViewModel,
        linked_plot: pg.PlotItem | None = None,
        is_bottom_plot: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(parent, linked_plot, is_bottom_plot)

        self.view_model = view_model
        self.view_model.subscribe(self.on_state_change)

        self.showAxis("top", True)
        self.getAxis("top").setTicks([])

        self.getViewBox().menu.clear()
        self.set_up_menu()
        self.ctrlMenu.menuAction().setVisible(False)

        self.loading_overlay = LoadingOverlay(self)

        self.context_pos: QPointF | None = None

        self.visible_nodes: list[AnnotationNodeState] = []
        self.visible_labels: list[AnnotationLabelState] = []
        self.label_view: LabelView | None = None

        self.dragging_node: AnnotationNodeState | None = None
        self.selected_node: int | None = None

        self.selected_type: int | None = None

        self.tier_selection = TierSelectionIndicator(self)

        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.shortcuts_active = True
        # What the plot shows, for the status bar
        self.annotation_state = AnnotationState()
        self.update_create_label_enabled()

        self.min_height = 0
        # Labels are sized in pixels, so are remade when the plot changes size
        self.getViewBox().sigResized.connect(self.on_view_resized)

        self.toggle_loading_overlay(self.view_model.loading_state.is_loading)

    def set_up_menu(self):
        shortcut = QKeySequence("Ctrl+L")
        self.create_label_action = ContextMenuHintAction(
            self.tr("Create Label"),
            shortcut.toString(QKeySequence.SequenceFormat.NativeText),
            parent=self,
        )
        self.create_label_action.setShortcut(shortcut)
        self.create_label_action.triggered.connect(self.create_label_from_selection)

        self.addAction(self.create_label_action)
        self.getViewBox().menu.addAction(self.create_label_action)

        self.split_label_action = ContextMenuHintAction(
            self.tr("Split Label"), parent=self
        )
        self.split_label_action.triggered.connect(self.split_label)

        self.addAction(self.split_label_action)
        self.getViewBox().menu.addAction(self.split_label_action)

        self.search_tier_action = ContextMenuHintAction(
            self.tr("Search in Tier..."),
            parent=self,
        )
        self.search_tier_action.triggered.connect(self.search_in_tier)

        self.addAction(self.search_tier_action)
        self.getViewBox().menu.addAction(self.search_tier_action)

        self.add_tiers_action = ContextMenuHintAction(
            self.tr("Add Tiers..."),
            parent=self,
        )
        self.add_tiers_action.triggered.connect(
            self.view_model.trigger_add_tiers_dialog
        )

        self.addAction(self.add_tiers_action)
        self.getViewBox().menu.addAction(self.add_tiers_action)

        self.arrange_tiers_action = ContextMenuHintAction(
            self.tr("Show and Order Tiers..."),
            parent=self,
        )
        self.arrange_tiers_action.triggered.connect(
            self.view_model.trigger_arrange_tiers
        )

        self.addAction(self.arrange_tiers_action)
        self.getViewBox().menu.addAction(self.arrange_tiers_action)

        self.getViewBox().menu.aboutToHide.connect(self.on_context_menu_about_to_close)

    def set_shortcuts_active(self, active: bool):
        """Prevent ambiguous shortcuts when multiple tabs are open"""
        self.shortcuts_active = active
        self.update_create_label_enabled()

    def update_create_label_enabled(self):
        """A label is made from the selection, so there is nothing to create
        without one"""
        self.create_label_action.setEnabled(
            self.shortcuts_active and self.selection_region.isVisible()
        )

    def update_selection_region(self, box_left: float, xrange: float):
        super().update_selection_region(box_left, xrange)
        self.update_create_label_enabled()

    @pyqtSlot()
    def on_context_menu_about_to_close(self):
        QTimer.singleShot(0, self.on_context_menu_close)

    @pyqtSlot()
    def on_context_menu_close(self):
        self.context_pos = None

    @pyqtSlot(object)
    def on_state_change(self, model: State):
        if isinstance(model, AnnotationState):
            self.populate(model)
        if isinstance(model, LoadProgressState):
            self.toggle_loading_overlay(model.is_loading)

    def show_time_axis(self, show: bool):
        if show:
            self.setLabel("bottom", self.tr("Time"), units="s")
            self.getAxis("bottom").enableAutoSIPrefix(False)

    def showEvent(self, a0: QShowEvent):
        super().showEvent(a0)
        self.populate(self.view_model.annotation_view_state)

    def toggle_loading_overlay(self, is_loading: bool):
        if is_loading:
            self.loading_overlay.show()
        else:
            self.loading_overlay.hide()

    def clear_annotations(self):
        for item in self.allChildItems():
            if isinstance(item, (LabelView, NodeView)):
                self.removeItem(item)

    def populate(self, annotation_state: AnnotationState):
        self.clear_annotations()
        self.label_view = None

        self.annotation_state = annotation_state
        nodes = annotation_state.nodes
        types = annotation_state.types

        self.setYRange(-0.1, len(types), padding=0)

        font = self.getAxis("left").style.get("tickFont") or QFont()
        metrics = QFontMetrics(font)
        ticks = [
            (
                i + 0.5,
                metrics.elidedText(
                    type.type, Qt.TextElideMode.ElideRight, LEFT_AXIS_WIDTH
                ),
            )
            for i, type in enumerate(types)
        ]
        self.getAxis("left").setTicks([ticks])

        self.visible_nodes = []
        self.visible_labels = []
        self.update_minimum_height()
        if len(types) == 0:
            return

        for type in types:
            self.visible_labels += [label for label in type.labels if label.is_visible]

        self.label_view = LabelView(self, self.visible_labels, self.on_label_edit)
        self.label_view.setPos(0, 0)
        self.addItem(self.label_view)

        self.visible_nodes = [node for node in nodes.values() if node.is_visible]

        node_view = NodeView(self, self.visible_nodes, self.selected_node)
        node_view.setPos(0, 0)
        self.addItem(node_view)

    def update_minimum_height(self):
        """The height at which every tier still holds a line of the smallest font"""
        types = self.annotation_state.types
        min_height = 0
        if types:
            families = {label.font for type in types for label in type.labels}
            line_height = max(
                (
                    QFontMetrics(QFont(family, MIN_LABEL_FONT_SIZE)).lineSpacing()
                    for family in families
                ),
                default=0,
            )
            # The y range is a tier per row and the 0.1 margin below them
            tiers_height = (len(types) + 0.1) * line_height / LABEL_HEIGHT_RATIO
            min_height = math.ceil(tiers_height + self.getAxis("top").height())
        if min_height != self.min_height:
            self.min_height = min_height
            self.minimum_height_changed.emit()

    @pyqtSlot()
    def on_view_resized(self):
        # Remaking the labels would throw away an edit in progress
        editing = self.label_view is not None and any(
            item.text_at_edit_start is not None for item in self.label_view.label_items
        )
        if self.annotation_state.types and not editing:
            self.populate(self.annotation_state)

    def unselect_node(self):
        self.selected_node = None
        node_view = next(
            item for item in self.allChildItems() if isinstance(item, NodeView)
        )
        node_view.set_selected_node(None)

    def mousePressEvent(self, a0: QGraphicsSceneMouseEvent | None):
        if a0 is None:
            return

        pos = self.getViewBox().mapSceneToView(a0.scenePos())

        if a0.button() == Qt.MouseButton.RightButton:
            self.context_pos = pos
            a0.ignore()
            return

        pixel_size = self.getViewBox().viewPixelSize()
        h_margin = NODE_H_MARGIN * pixel_size[0]
        v_margin = NODE_V_MARGIN * pixel_size[1]

        for node_view_state in self.visible_nodes:
            node_x = node_view_state.x
            node_y = node_view_state.extents[0].tier
            if abs(pos.x() - node_x) < h_margin and abs(pos.y() - node_y) < v_margin:
                self.dragging_node = node_view_state
                a0.accept()
                return

        a0.ignore()

    def mouseReleaseEvent(self, a0: QGraphicsSceneMouseEvent | None):
        if a0 is None:
            return
        if self.dragging_node is not None:
            self.selected_node = self.dragging_node.id
            self.dragging_node = None
            self.populate(self.view_model.annotation_view_state)
            a0.accept()
        else:
            a0.ignore()

    def focusOutEvent(self, a0: QFocusEvent | None):
        if a0 is not None:
            if self.selected_node is not None:
                self.unselect_node()
            a0.ignore()

    def label_at(self, scene_pos: QPointF) -> AnnotationLabelState | None:
        pos = self.getViewBox().mapSceneToView(scene_pos)
        for label_view_state in self.visible_labels:
            label_pos, label_size = label_view_state.pos, label_view_state.size
            if (
                abs(pos.x() - label_pos[0]) < label_size[0] / 2
                and abs(pos.y() - label_pos[1]) < label_size[1] / 2
            ):
                return label_view_state
        return None

    def status_text(self, view_point: QPointF) -> str:
        """The tier under the mouse, and the text of its label at that time"""
        types = self.annotation_state.types
        y = view_point.y()
        if not 0 <= y < len(types):
            return ""
        tier = types[int(y)]
        nodes = self.annotation_state.nodes
        for label in tier.labels:
            start, end = nodes.get(label.s_node), nodes.get(label.e_node)
            if (
                start is not None
                and end is not None
                and start.x <= view_point.x() < end.x
            ):
                return self.tr("{}: “{}”").format(tier.type, label.label)
        return tier.type

    def handle_single_click(self, scene_pos: QPointF) -> bool:
        """A click on a label edits its text. Returns whether it was on a label"""
        label = self.label_at(scene_pos)
        if label is None:
            return False

        if self.label_view is not None:
            self.label_view.edit_label(label)
        return True

    def handle_shift_click(self, scene_pos: QPointF) -> bool:
        """A Shift+click on a label plays the audio between its nodes. Returns
        whether it was on a label"""
        label = self.label_at(scene_pos)
        if label is None:
            return False

        self.view_model.play_label(label)
        return True

    def keyPressEvent(self, a0: QKeyEvent | None):
        if a0 is None:
            return
        if (
            a0.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
            and self.selected_node is not None
        ):
            self.view_model.delete_node(self.selected_node)
            a0.accept()
        else:
            a0.ignore()

    @pyqtSlot(int, str)
    def on_label_edit(self, label: AnnotationLabelState, text: str):
        self.view_model.change_label_text(label, text)

    @pyqtSlot(object)
    def on_mouse_moved(self, pos: QPointF):
        scene_pos = self.getViewBox().mapSceneToView(pos)
        x, y = scene_pos.x(), scene_pos.y()

        if self.dragging_node is not None:
            self.view_model.change_node_state(self.dragging_node, x)

        if not self.viewRect().contains(scene_pos):
            self.selected_type = None
        else:
            self.selected_type = int(y)

        self.update_selected_type()

        super().on_mouse_moved(pos)

    def update_selected_type(self):
        if self.selected_type is None:
            self.tier_selection.set_visible(False)
        elif self.selection_region.isVisible():
            start, end = self.selection_region.getRegion()
            self.tier_selection.set_boundaries(self.selected_type, start, end)

    def create_label_from_selection(self):
        if not self.selection_region.isVisible():
            return

        if self.context_pos is not None:
            type_idx = int(self.context_pos.y())
        elif self.selected_type is not None:
            type_idx = self.selected_type
        else:
            return

        pixel_width = self.getViewBox().viewPixelSize()[0]

        start, end = self.selection_region.getRegion()
        self.view_model.create_label_from_selection(
            type_idx, start, end, pixel_width * SAME_NODE_PIXEL_THRESH
        )

    def split_label(self):
        if self.context_pos is None:
            raise RuntimeError("Right click position not captured")
        type_idx, time = int(self.context_pos.y()), self.context_pos.x()
        self.view_model.split_label(type_idx, time)

    def search_in_tier(self):
        if self.context_pos is not None:
            tier_idx = int(self.context_pos.y())
        elif self.selected_type is not None:
            tier_idx = self.selected_type
        else:
            tier_idx = -1

        self.view_model.trigger_tier_search(tier_idx)
