# -*- coding: utf-8 -*-
# utilities/plot_controller.py
"""
Created on Tue Jun 13 13:52:23 2025

@author: Scott

"""
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib import patches
import pandas as pd

from PyQt5 import QtCore
from PyQt5.QtCore import QSignalBlocker
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QVBoxLayout


class PlotController:
    def __init__(self, parent=None, container=None, main_window=None):

        self.parent = parent
        self.main_window = main_window
        # self.mw = main_window

        fig = Figure(figsize=(5, 4))
        self.ax = fig.add_subplot(111)

        self.canvas = FigureCanvas(fig)
        self.canvas.setParent(container)

        # Create toolbar with same container as parent
        self.toolbar = NavigationToolbar(self.canvas, container)

        if container.layout() is None:
            layout = QVBoxLayout(container)
            layout.addWidget(self.toolbar)
            layout.addWidget(self.canvas)
        else:
            container.layout().addWidget(self.toolbar)
            container.layout().addWidget(self.canvas)

        self.canvas.setVisible(False)
        self.toolbar.setVisible(False)
        self.overlays = []
        # self.x_min, self.x_max = self.ax.get_xlim()

        self.init_arrow_defaults()

        self.mot_data = None
        self.top_arrow = None
        self.bottom_arrow = None
        self.initial_x_limits = None
        self.initial_y_limits = None

        # self.rdaa_initialized = False  ADD THIS BACK IN AT SOME POINT
        self.user_modified_rdaa_min = False

    @property
    def mw(self):
        return self.main_window


# %% CORE PLOTTING AND DROPDOWNS

    def bind_ui_controls(self):
        mw = self.mw  # shorthand

        # ▼ Dropdown change triggers replot
        mw.cbx_imported_mot_y.currentTextChanged.connect(
            self.plot_spinbox_changed)

        # ▼ Title + Legend Text and Size
        mw.led_titulo_text.textEdited.connect(lambda: self.set_title(
            mw.led_titulo_text.text(), mw.spb_titulo_text_size.value()))
        mw.spb_titulo_text_size.valueChanged.connect(lambda: self.set_title(
            mw.led_titulo_text.text(), mw.spb_titulo_text_size.value()))
        mw.led_legend_text.textEdited.connect(lambda: self.set_legend(
            mw.led_legend_text.text(), mw.spb_legend_text_size.value()))
        mw.spb_legend_text_size.valueChanged.connect(lambda: self.set_legend(
            mw.led_legend_text.text(), mw.spb_legend_text_size.value()))

        # ▼ Styling Controls
        mw.spb_thickness_of_line.valueChanged.connect(
            lambda: self.set_line_thickness(mw.spb_thickness_of_line.value()))
        mw.spb_label_size.valueChanged.connect(
            lambda: self.set_label_font_size(mw.spb_label_size.value()))
        mw.spb_tick_size.valueChanged.connect(
            lambda: self.set_tick_font_size(mw.spb_tick_size.value()))

        # ▼ Axis Limits
        mw.dsb_x_axis_min.valueChanged.connect(self.apply_x_limits)
        mw.dsb_x_axis_max.valueChanged.connect(self.apply_x_limits)
        mw.dsb_y_axis_min.valueChanged.connect(self.apply_y_limits)
        mw.dsb_y_axis_max.valueChanged.connect(self.apply_y_limits)

        # ▼ Reset Axis
        mw.btn_reset_x_axis.clicked.connect(self.reset_x_axis)
        mw.btn_reset_y_axis.clicked.connect(self.reset_y_axis)

        # ▼ RdAa Articulation Limits
        # mw.RdAa_min.valueChanged.connect(self.update_y_axis_min_only)#1

        mw.RdAa_max.valueChanged.connect(self.update_y_axis_max_only)
        # mw.RdAa_min.valueChanged.connect(self.update_RdAa_limite_bounds)  # 2
        mw.RdAa_min.valueChanged.connect(self.on_rdaa_min_changed)
        mw.RdAa_max.valueChanged.connect(self.update_RdAa_limite_bounds)
        mw.RdAa_limite.valueChanged.connect(
            self.rango_de_articulacion_arriba_limite)

        # ▼ Arrows – Top
        mw.led_flecha_arriba.textEdited.connect(self.x_text_arrow_change)
        mw.dsb_x_pos_arrow_top.valueChanged.connect(
            self.x_pos_arrow_top_change)
        mw.dsb_y_pos_arrow_top.valueChanged.connect(
            self.y_pos_arrow_top_change)
        mw.dsb_length_arrow_top.valueChanged.connect(
            self.length_arrow_top_change)
        mw.spb_size_top_arrow_text.valueChanged.connect(
            self.top_arrow_size_change)

        # ▼ Arrows – Bottom
        mw.led_flecha_abajo.textEdited.connect(self.x_text_arrow_change_abajo)
        mw.dsb_x_pos_arrow_bottom.valueChanged.connect(
            self.x_pos_arrow_bottom_change)
        mw.dsb_y_pos_arrow_bottom.valueChanged.connect(
            self.y_pos_arrow_bottom_change)
        mw.dsb_length_arrow_bottom.valueChanged.connect(
            self.length_arrow_bottom_change)
        mw.spb_size_bottom_arrow_text.valueChanged.connect(
            self.bottom_arrow_size_change)

        # ▼ Arrow visibility
        mw.cbx_show_flecha.stateChanged.connect(self.arrow_top_visibility)
        mw.cbx_show_flecha.stateChanged.connect(self.flechas_state_changed)

        # Coloured range rectangles
        mw.dsb_y_axis_max.valueChanged.connect(
            lambda val: mw.RdAa_max.setValue(val))
        mw.RdAa_max.valueChanged.connect(
            lambda val: mw.dsb_y_axis_max.setValue(val))

        self.mw.btn_reset_arriba.clicked.connect(self.reset_rdaa_defaults)

        # self.mw.tgl_arriba_rDa.toggled.connect(self.toggle_upper_overlay)
        # self.mw.tgl_arriba_rDa.toggled.connect(self.toggle_lower_overlay)

        # self.mw.tgl_abajo_rDa.toggled.connect(
        #     self.rango_de_articulacion_abajo_limite)

        self.mw.tgl_arriba_rDa.toggled.connect(self.toggle_upper_overlay)
        self.mw.tgl_abajo_rDa.toggled.connect(self.toggle_lower_overlay)
        self.mw.tgl_abajo_rDa.toggled.connect(
            self.rango_de_articulacion_abajo_limite)

        # ▼ Custom Buttons
        mw.btn_one_button.clicked.connect(mw.one_button_click)
        mw.btn_pmsystem.clicked.connect(mw.btn_pmsystem_click)

        mw.dsb_y_axis_min.valueChanged.connect(
            lambda v: mw.RdAaB_min.setValue(v))
        mw.RdAaB_min.valueChanged.connect(
            lambda v: mw.dsb_y_axis_min.setValue(v))

        mw.RdAaB_min.valueChanged.connect(self.update_RdAaB_limite_bounds)
        mw.RdAaB_max.valueChanged.connect(self.update_RdAaB_limite_bounds)

        mw.RdAaB_min.valueChanged.connect(
            self.rango_de_articulacion_abajo_limite)
        mw.RdAaB_max.valueChanged.connect(
            self.rango_de_articulacion_abajo_limite)
        mw.RdAaB_limite.valueChanged.connect(
            self.rango_de_articulacion_abajo_limite)


# %% UI METHODS


    def on_rdaa_min_changed(self):
        self.user_modified_rdaa_min = True
        self.update_RdAa_limite_bounds()

    def apply_x_limits(self):

        x_min = self.mw.dsb_x_axis_min.value()
        x_max = self.mw.dsb_x_axis_max.value()
        print(f"🛑 apply_x_limits() called with: ({x_min}, {x_max})")
        self.set_x_limits(x_min, x_max)
        # import traceback
        print("🧨 apply_x_limits() triggered:")
        # traceback.print_stack(limit=5)

    def apply_y_limits(self):
        y_min = self.mw.dsb_y_axis_min.value()
        y_max = self.mw.dsb_y_axis_max.value()
        self.set_y_limits(y_min, y_max)

    def arrow_top_visibility(self):
        if self.mw.cbx_show_flecha.isChecked():
            if hasattr(self, "top_arrow") and self.top_arrow and self.top_arrow.axes:
                self.top_arrow.remove()
            self.top_arrow = None  # optional reset

            # if hasattr(self, "top_arrow") and self.top_arrow:
            #     self.top_arrow.remove()

            self.top_arrow = self.ax.annotate(
                self.mw.led_flecha_arriba.text(),
                xy=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_y_pos_arrow_top.value()),
                xycoords='axes fraction',
                xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                        self.mw.dsb_length_arrow_top.value()),
                textcoords='axes fraction',
                fontsize=self.mw.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left',
                verticalalignment='top'
            )
        else:
            if hasattr(self, "top_arrow") and self.top_arrow:
                self.top_arrow.remove()
                self.top_arrow = None  # Prevent reuse

        self.canvas.draw()

    def bottom_arrow_size_change(self):
        if self.bottom_arrow and self.bottom_arrow.figure:
            self.bottom_arrow.remove()

        self.bottom_arrow = self.ax.annotate(
            self.mw.led_flecha_abajo.text(),
            xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                self.mw.dsb_y_pos_arrow_bottom.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_length_arrow_bottom.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_bottom_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    def arrow_bottom_visibility(self):
        if self.mw.cbx_show_flecha.isChecked():
            self.bottom_arrow = self.ax.annotate(
                self.mw.led_flecha_abajo.text(),
                xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_y_pos_arrow_bottom.value()),
                xycoords='axes fraction',
                xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                        self.mw.dsb_length_arrow_bottom.value()),
                textcoords='axes fraction',
                fontsize=self.mw.spb_size_bottom_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left',
                verticalalignment='top'
            )

            len_line = round(
                self.mw.dsb_y_pos_arrow_bottom.value() - self.mw.dsb_length_arrow_bottom.value(), 2)
            self.mw.led_arrow_size_bottom.setText(str(len_line))

        else:
            if self.bottom_arrow and self.bottom_arrow.figure:
                self.bottom_arrow.remove()
            self.bottom_arrow = None

        self.canvas.draw()

    # def bottom_arrow_size_change(self):
    #     if self.bottom_arrow:
    #         self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.mw.led_flecha_abajo.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #             self.mw.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #                 self.mw.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def bottom_arrow_size_change(self):
    #     self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(self.led_flecha_abajo.text(),
    #                                          xy=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
    #                                          xytext=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
    #                                          fontsize=self.spb_size_bottom_arrow_text.value(),
    #                                          arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')
    #     # self.myFigTop.draw()
    #     self.plot_controller.canvas.draw()

    # def arrow_top_visibility(self):
    #     if self.main_window.cbx_show_flecha.isChecked():
    #         self.mw.top_arrow = self.ax.annotate(
    #             self.mw.led_flecha_arriba.text(),
    #             xy=(self.mw.dsb_x_pos_arrow_top.value(),
    #                 self.mw.dsb_y_pos_arrow_top.value()),
    #             xycoords='axes fraction',
    #             xytext=(self.mw.dsb_x_pos_arrow_top.value(),
    #                     self.mw.dsb_length_arrow_top.value()),
    #             textcoords='axes fraction',
    #             fontsize=self.mw.spb_size_top_arrow_text.value(),
    #             arrowprops=dict(facecolor='black', shrink=0.05),
    #             horizontalalignment='left',
    #             verticalalignment='top'
    #         )
    #         len_line = round(
    #             self.mw.dsb_y_pos_arrow_top.value() - self.mw.dsb_length_arrow_top.value(), 2
    #         )
    #         self.mw.led_arrow_size_top.setText(str(len_line))
    #     else:
    #         if hasattr(self, "top_arrow") and self.top_arrow:
    #             self.top_arrow.remove()
    #     self.canvas.draw()

    # def arrow_top_visibility(self):
    #     if self.mw.cbx_show_flecha.isChecked():
    #         self.mw.top_arrow = self.ax.annotate(
    #             self.mw.led_flecha_arriba.text(),
    #             xy=(self.mw.dsb_x_pos_arrow_top.value(), self.mw.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
    #             xytext=(self.mw.dsb_x_pos_arrow_top.value(), self.mw.dsb_length_arrow_top.value()), textcoords='axes fraction',
    #             fontsize=self.mw.spb_size_top_arrow_text.value(),
    #             arrowprops=dict(
    #                 facecolor='black', shrink=0.05),
    #             horizontalalignment='left', verticalalignment='top')

    #         len_line = round(self.mw.dsb_y_pos_arrow_top.value(
    #         )-self.mw.dsb_length_arrow_top.value(), 2)
    #         self.mw.led_arrow_size_top.setText(str(len_line))

    #         self.mw.bottom_arrow = self.ax.annotate(self.mw.led_flecha_abajo.text(),
    #                                                 xy=(self.mw.dsb_x_pos_arrow_bottom.value(), self.mw.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
    #                                                 xytext=(self.mw.dsb_x_pos_arrow_bottom.value(), self.mw.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
    #                                                 fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #                                                 arrowprops=dict(
    #             facecolor='black', shrink=0.05),
    #             horizontalalignment='left', verticalalignment='top')

    #         len_line = round(self.mw.dsb_y_pos_arrow_bottom.value(
    #         )-self.mw.dsb_length_arrow_bottom.value(), 2)
    #         self.mw.led_arrow_size_bottom.setText(str(len_line))
    #     else:
    #         self.mw.top_arrow.remove()
    #         self.mw.bottom_arrow.remove()

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    def clear_limit_overlays(self, overlay_name=None):
        """
        Remove lines and patches with matching overlay_name.
        """
        def get_gid(obj):
            try:
                return obj.get_gid()
            except Exception:
                return getattr(obj, "gid", "")

        def matches_gid(obj, prefix):
            gid = get_gid(obj)
            return gid and gid.startswith(f"overlay_{prefix}_")

        for line in list(self.ax.lines):
            if matches_gid(line, overlay_name):
                line.remove()

        for patch in list(self.ax.patches):
            if matches_gid(patch, overlay_name):
                patch.remove()

        self.canvas.draw_idle()

    def draw_upper_boundary_overlay(self, *, x_start, x_width, y_upper, y_middle, y_lower, overlay_name="arriba"):
        """
        Draw a red line (middle), orange patch (above), and yellow patch (below),
        replacing existing overlays with the same name.
        """
        self.clear_limit_overlays(overlay_name)

        # 🔴 Red middle line
        red_line = self.ax.axhline(
            y=y_middle,
            color='r',
            linewidth=1.5,
            linestyle='-',
            zorder=0
        )
        # red_line.set_gid(f"{overlay_name}_range_middle")  # 🟢 Set GID
        red_line.set_gid(f"overlay_{overlay_name}_middle")

        current_y_max = self.ax.get_ylim()[1]
        # 🟧 Orange upper box
        upper_patch = patches.Rectangle(
            (x_start, y_middle),
            x_width,
            current_y_max - y_middle,
            facecolor='#ffa836',
            alpha=0.5,
            linewidth=0,
            zorder=0
        )
        # upper_patch.set_gid(f"{overlay_name}_range_upper")  # 🟢 Set GID
        upper_patch.set_gid(f"overlay_{overlay_name}_upper")

        # 🟨 Yellow lower box
        lower_patch = patches.Rectangle(
            (x_start, y_lower),
            x_width,
            y_middle - y_lower,
            facecolor='#ffe060',
            alpha=0.5,
            linewidth=0,
            zorder=0
        )
        # lower_patch.set_gid(f"{overlay_name}_range_lower")  # 🟢 Set GID
        lower_patch.set_gid(f"overlay_{overlay_name}_lower")

        self.ax.add_patch(upper_patch)
        self.ax.add_patch(lower_patch)
        self.canvas.draw_idle()

    def draw_upper_band_fill(self, *, x_start, x_width, overlay_name="arriba"):
        """
        Draws fixed orange and yellow bands in the top 2/5ths of the Y-axis.
        This is independent of the red line overlay.
        """
        self.clear_limit_overlays(overlay_name)

        y_min, y_max = self.ax.get_ylim()
        range_span = y_max - y_min
        band = range_span / 5

        # 🟧 Top 1/5 = orange
        orange_patch = patches.Rectangle(
            (x_start, y_max - band),
            x_width,
            band,
            facecolor='#ffa836',
            alpha=0.5,
            linewidth=0,
            zorder=0
        )
        orange_patch.set_gid(f"overlay_{overlay_name}_orange")
        self.ax.add_patch(orange_patch)

        # 🟨 Second 1/5 = yellow
        yellow_patch = patches.Rectangle(
            (x_start, y_max - 2 * band),
            x_width,
            band,
            facecolor='#ffe060',
            alpha=0.5,
            linewidth=0,
            zorder=0
        )
        yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")
        self.ax.add_patch(yellow_patch)

        # (Third 1/5 is left blank — no patch)

        self.canvas.draw_idle()

    # def draw_lower_band_fill(self, *, x_start, x_width, overlay_name="abajo_fill"):
    #     """
    #     Draws fixed orange and yellow bands in the bottom 2/5ths of the Y-axis.
    #     This is independent of the red line overlay.
    #     """
    #     self.clear_limit_overlays(overlay_name)

    #     y_min, y_max = self.ax.get_ylim()
    #     range_span = y_max - y_min
    #     band = range_span / 5

    #     # 🟧 Bottom 1/5 = orange
    #     orange_patch = patches.Rectangle(
    #         (x_start, y_min), x_width, band,
    #         facecolor='#ffa836', alpha=0.5, linewidth=0, zorder=0,
    #     )
    #     orange_patch.set_gid(f"overlay_{overlay_name}_orange")
    #     self.ax.add_patch(orange_patch)

    #     # 🟨 Second 1/5 = yellow
    #     yellow_patch = patches.Rectangle(
    #         (x_start, y_min + band), x_width, band,
    #         facecolor='#ffe060', alpha=0.5, linewidth=0, zorder=0,
    #     )
    #     yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")
    #     self.ax.add_patch(yellow_patch)

    #     self.canvas.draw_idle()

    # def draw_lower_boundary_overlay(self, *, y_min, limite, y_max, overlay_name="abajo"):
    #     """
    #     Draw the lower overlay: orange from y_min→limite, yellow from limite→y_max,
    #     with a red line at 'limite'. Uses RdAaB_* values.
    #     """
    #     if not (y_min < limite < y_max):
    #         return

    #     self.clear_limit_overlays(overlay_name)

    #     # 🟧 Orange up to the red line
    #     orange_patch = self.ax.axhspan(
    #         y_min, limite, facecolor="orange", alpha=0.3, zorder=0)
    #     orange_patch.set_gid(f"overlay_{overlay_name}_orange")

    #     # 🟨 Yellow above the red line up to RdAaB_max
    #     yellow_patch = self.ax.axhspan(
    #         limite, y_max, facecolor="yellow", alpha=0.3, zorder=0)
    #     yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")

    #     # 🔴 Red line
    #     red_line = self.ax.axhline(
    #         limite, color="red", linewidth=2.0, linestyle="-", zorder=0)
    #     red_line.set_gid(f"overlay_{overlay_name}_line")

    #     self.canvas.draw_idle()

    # def draw_lower_band_fill(self, *, x_start, x_width, overlay_name="abajo"):
    #     """
    #     Draws fixed orange and yellow bands in the bottom 2/5ths of the Y-axis.
    #     This is independent of the red line overlay.
    #     """
    #     self.clear_limit_overlays(overlay_name)

    #     y_min, y_max = self.ax.get_ylim()
    #     range_span = y_max - y_min
    #     band = range_span / 5

    #     # 🟧 Bottom 1/5 = orange
    #     orange_patch = patches.Rectangle(
    #         (x_start, y_min),
    #         x_width,
    #         band,
    #         facecolor='#ffa836',
    #         alpha=0.5,
    #         linewidth=0,
    #         zorder=0
    #     )
    #     orange_patch.set_gid(f"overlay_{overlay_name}_orange")
    #     self.ax.add_patch(orange_patch)

    #     # 🟨 Second 1/5 = yellow
    #     yellow_patch = patches.Rectangle(
    #         (x_start, y_min + band),
    #         x_width,
    #         band,
    #         facecolor='#ffe060',
    #         alpha=0.5,
    #         linewidth=0,
    #         zorder=0
    #     )
    #     yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")
    #     self.ax.add_patch(yellow_patch)

    #     self.canvas.draw_idle()

    # def draw_lower_boundary_overlay(self, *, y_min, limite, y_max, overlay_name="abajo"):

    #     if not (y_min < limite < y_max):
    #          # print(f"⚠ Invalid lower overlay values; skipping.")
    #          return

    #      self.clear_limit_overlays(overlay_name)

    #      # Define a small vertical span (5% of the plot height) for yellow band
    #      delta = (y_max - y_min) * 0.05
    #      yellow_top = limite + delta

    #      # Orange rectangle: from y_min to the red line (limite)
    #      orange_patch = self.ax.axhspan(
    #          y_min, limite, facecolor="orange", alpha=0.3, zorder=0)
    #      orange_patch.set_gid(f"overlay_{overlay_name}_orange")

    #      # Yellow rectangle: just above the red line
    #      # yellow_patch = self.ax.axhspan(
    #      #     limite, yellow_top, facecolor="yellow", alpha=0.3, zorder=0)
    #      # yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")

    #      yellow_patch = self.ax.axhspan(
    #          limite, y_max, facecolor="yellow", alpha=0.3, zorder=0
    #      )
    #      yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")

    #      #  Red limit line
    #      red_line = self.ax.axhline(
    #          limite, color="red", linewidth=2.0, linestyle="-", zorder=0)
    #      red_line.set_gid(f"overlay_{overlay_name}_line")

    #      self.canvas.draw_idle()

    def enforce_RdAa_limite_bounds(self):
        min_val = self.RdAa_min.value()
        max_val = self.RdAa_max.value()

        # Ensure RdAa_limite is within bounds
        current = self.RdAa_limite.value()
        if current < min_val:
            self.RdAa_limite.setValue(min_val)
        elif current > max_val:
            self.RdAa_limite.setValue(max_val)

        # Also update spinbox bounds visually
        self.RdAa_limite.setMinimum(min_val)
        self.RdAa_limite.setMaximum(max_val)

    def flechas_state_changed(self):
        if self.mw.cbx_show_flecha.isChecked():
            self.toggle_graficando_anotaciones(True)
            self.arrow_top_visibility()
            self.arrow_bottom_visibility()
        else:
            self.toggle_graficando_anotaciones(False)
            if self.top_arrow and self.top_arrow.figure:
                self.top_arrow.remove()
                self.top_arrow = None
            if self.bottom_arrow and self.bottom_arrow.figure:
                self.bottom_arrow.remove()
                self.bottom_arrow = None
            self.canvas.draw()

    def handle_toggle_rdaa_band(self, checked: bool):
        if not checked:
            return  # do nothing when turning off

        y_max = self.mw.dsb_y_axis_max.value()
        y_min = self.mw.dsb_y_axis_min.value()
        y_range = y_max - y_min

        top_band = y_max
        yellow_bottom = y_max - (2 / 5) * y_range
        red_line = (top_band + yellow_bottom) / 2

        self.mw.RdAa_max.setValue(top_band)
        self.mw.RdAa_min.setValue(yellow_bottom)
        self.mw.RdAa_limite.setValue(red_line)

        print(
            f"🟨 Initialized yellow band on toggle: max={top_band}, min={yellow_bottom}, lim={red_line}")

        self.rango_de_articulacion_arriba_limite()

    # def flechas_state_changed(self):
    #     # mw = self.main_window
    #     if self.mw.cbx_show_flecha.isChecked():
    #         self.toggle_graficando_anotaciones(True)
    #     else:
    #         self.toggle_graficando_anotaciones(False)

    def init_arrow_defaults(self):
        # Top arrow defaults
        self.mw.led_flecha_arriba.setText("Texto de flecha arriba")
        self.mw.dsb_x_pos_arrow_top.setValue(0.5)
        self.mw.dsb_y_pos_arrow_top.setValue(0.8)
        self.mw.dsb_length_arrow_top.setValue(0.6)
        self.mw.spb_size_top_arrow_text.setValue(12)

        # Bottom arrow defaults
        self.mw.led_flecha_abajo.setText("Texto de flecha abajo")
        self.mw.dsb_x_pos_arrow_bottom.setValue(0.5)
        self.mw.dsb_y_pos_arrow_bottom.setValue(0.2)
        self.mw.dsb_length_arrow_bottom.setValue(0.4)
        self.mw.spb_size_bottom_arrow_text.setValue(12)

    def initialize_graph(self):
        pass

    def initialize_graph_sizes(self):

        self.main_window.spb_thickness_of_line.setMaximum(6)
        self.main_window.spb_thickness_of_line.setMinimum(2)
        self.main_window.spb_thickness_of_line.setValue(2)
        # Set default number in item list
        self.main_window.cbx_imported_mot_y.setCurrentIndex(0)

    def initialize_plotting_widgets(self):

        # ENABLE ALL WIDGETS ON MOT IMPORT
        self.main_window._graficando_variables_.setEnabled(True)
        self.main_window._graficando_variables_.setStyleSheet(
            "QGroupBox::title{ color: black}")
        self.main_window._graficando_tab_.setEnabled(True)
        self.main_window._limites_de_eje_.setEnabled(True)
        self.main_window._limites_de_eje_.setStyleSheet(
            "QGroupBox::title{ color: black}")
        self.main_window._limites_de_rango_.setEnabled(True)
        self.main_window._limites_de_rango_.setStyleSheet(
            "QGroupBox::title{ color: black}")

    # def length_arrow_top_change(self):

    #     self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(self.led_flecha_arriba.text(),
    #                                       xy=(self.dsb_x_pos_arrow_top.value(), self.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
    #                                       xytext=(self.dsb_x_pos_arrow_top.value(), self.dsb_length_arrow_top.value()), textcoords='axes fraction',
    #                                       fontsize=self.spb_size_top_arrow_text.value(),
    #                                       arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     len_line = round(self.dsb_y_pos_arrow_top.value() -
    #                      self.dsb_length_arrow_top.value(), 2)
    #     self.led_arrow_size_top.setText(str(len_line))

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    def legend_text_change(self):
        self.ax.legend([self.led_legend_text.text(
        )], fontsize=self.spb_legend_text_size.value(), loc='upper right')
        # self.myFigTop.draw()
        self.canvas.draw()

    def length_arrow_bottom_change(self):
        if self.bottom_arrow and self.bottom_arrow.figure:
            self.bottom_arrow.remove()

        self.bottom_arrow = self.ax.annotate(
            self.mw.led_flecha_abajo.text(),
            xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                self.mw.dsb_y_pos_arrow_bottom.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_length_arrow_bottom.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_bottom_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )

        len_line = round(
            self.mw.dsb_y_pos_arrow_bottom.value() - self.mw.dsb_length_arrow_bottom.value(), 2)
        self.mw.led_arrow_size_bottom.setText(str(len_line))

        self.canvas.draw()

    # def length_arrow_bottom_change(self):
    #     if self.bottom_arrow:
    #         self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.mw.led_flecha_abajo.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #             self.mw.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #                 self.mw.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )

    #     len_line = round(
    #         self.mw.dsb_y_pos_arrow_bottom.value() - self.mw.dsb_length_arrow_bottom.value(), 2)
    #     self.mw.led_arrow_size_bottom.setText(str(len_line))
    #     self.canvas.draw()

    def line_thickness_change(self):
        # self.plot_mot()
        self.ax.lines[0].set_linewidth(
            self.spb_thickness_of_line.value())
        # self.myFigTop.draw()
        self.canvas.draw()

    def length_arrow_top_change(self):
        if self.top_arrow and self.top_arrow.figure:
            self.top_arrow.remove()

            self.top_arrow = self.ax.annotate(
                self.mw.led_flecha_arriba.text(),
                xy=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_y_pos_arrow_top.value()),
                xycoords='axes fraction',
                xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                        self.mw.dsb_length_arrow_top.value()),
                textcoords='axes fraction',
                fontsize=self.mw.spb_size_top_arrow_text.value(),
                arrowprops=dict(facecolor='black', shrink=0.05),
                horizontalalignment='left',
                verticalalignment='top'
            )

            len_line = round(
                self.mw.dsb_y_pos_arrow_top.value() - self.mw.dsb_length_arrow_top.value(), 2)
            self.mw.led_arrow_size_top.setText(str(len_line))

            self.canvas.draw()

    def load_dot_mot(self):
        # print(f"🚨 ENTERING load_dot_mot()")
        file_path, _ = QFileDialog.getOpenFileName(
            self.main_window, "Seleccionar archivo MOT", "", "Archivos MOT (*.mot)"
        )
        if file_path:
            self.load_and_prepare_mot_file(file_path)

    def load_and_prepare_mot_file(self, path):

        # print("🚨 ENTERING load_and_prepare_mot_file()")
        # print(
        #     f"Current X spinboxes: ({self.mw.dsb_x_axis_min.value()}, {self.mw.dsb_x_axis_max.value()})")

        try:
            df = pd.read_csv(path, skiprows=6, sep='\t')
        except Exception as e:
            QMessageBox.critical(self.main_window, "Error",
                                 f"No se pudo leer el archivo:\n{e}")
            return
        # Clear old arrows
        # if self.top_arrow:
        #     self.top_arrow.remove()
        #     self.top_arrow = None

        if hasattr(self, "top_arrow") and self.top_arrow:
            try:
                self.top_arrow.remove()
            except NotImplementedError:
                pass
            self.top_arrow = None

        if hasattr(self, "bottom_arrow") and self.bottom_arrow:
            try:
                self.bottom_arrow.remove()
            except NotImplementedError:
                pass
            self.bottom_arrow = None

        # if self.bottom_arrow:
        #     self.bottom_arrow.remove()
        #     self.bottom_arrow = None

        # Clear overlays
        self.clear_limit_overlays("arriba")
        self.clear_limit_overlays("abajo")

        # Clear plot axes
        self.ax.clear()

        self.mot_data = df

        self.initialize_graph_sizes()
        self.initialize_plotting_widgets()

        # 🔧 Ensure canvas is correctly embedded in layout
        layout = self.main_window.form_btm_graph.layout()
        if layout is not None:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.setParent(None)
        else:
            from PyQt5.QtWidgets import QVBoxLayout
            layout = QVBoxLayout()
            self.main_window.form_btm_graph.setLayout(layout)

        # layout.addWidget(self.main_window.canvas)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

        self.main_window.imported_MOT = df

        valid_columns = [
            col for col in df.columns
            if col != "time" and df[col].notna().sum() > 0
        ]

        if not valid_columns:
            QMessageBox.warning(
                self.main_window, "Archivo inválido",
                "El archivo MOT no contiene datos válidos para graficar.")
            return

        cbx = self.main_window.cbx_imported_mot_y
        cbx.blockSignals(True)
        cbx.clear()
        cbx.addItems(sorted(valid_columns))
        cbx.setCurrentIndex(0)
        cbx.blockSignals(False)

        self.plot_mot(df, valid_columns[0])

        # ✅ Ensure UI updates to match the selected column
        selected_y_col = self.mw.cbx_imported_mot_y.currentText()
        self.mw.led_titulo_text.setText(selected_y_col)
        self.mw.led_legend_text.setText(selected_y_col)

        # ✅ Plot with synced values
        self.plot_spinbox_changed()

        self.update_axis_limit_widgets()

    def main_reset_high_ranges(self):
        self.RdAa_max.setValue(self.arriba_range_max)
        self.RdAa_limite.setValue(self.arriba_range_limit)
        self.RdAa_min.setValue(self.arriba_range_min)

    def main_reset_low_ranges(self):
        self.RdAaB_max.setValue(self.abajo_range_max)
        self.RdAaB_limite.setValue(self.abajo_range_limit)
        self.RdAaB_min.setValue(self.abajo_range_min)

    # def plot_mot(self, df: pd.DataFrame, y_col: str):
    #     self.ax.clear()

    #     # Calculate and set X-axis boundaries
    #     x_min = df['time'].min()
    #     x_max = df['time'].max()
    #     x_width = x_max - x_min

    #     self.x_min = x_min
    #     self.x_max = x_max

    #     # Plot the data line
    #     df.plot(ax=self.ax, x='time', y=y_col,
    #             linewidth=self.parent.spb_thickness_of_line.value())

    #     print(f"1)  Directly after df.plot")

    #     # Get and apply Y-axis limits from actual data
    #     y_data = df[y_col].dropna()

    #     y_min = y_data.min()
    #     y_max = y_data.max()
    #     print(
    #         f"2)  AFTER seperate y_min: {y_min}, and y_max: {y_max} assignment")

    #     # Save for manual axis control
    #     self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX = self.ax.get_xlim()
    #     self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY = self.ax.get_ylim()
    #     self.mw.dsb_x_axis_min.setValue(self.SAVE_INITIAL_minnX)
    #     self.mw.dsb_x_axis_max.setValue(self.SAVE_INITIAL_maxxX)
    #     self.mw.dsb_y_axis_min.setValue(self.SAVE_INITIAL_minnY)
    #     self.mw.dsb_y_axis_max.setValue(self.SAVE_INITIAL_maxxY)

    #     self.ax.set_ylim(y_min, y_max)
    #     self.ax.relim()
    #     self.ax.autoscale_view()

    #     if self.mw.tgl_arriba_rDa.isChecked():
    #         self.draw_upper_band_fill(
    #             x_start=x_min, x_width=x_width, overlay_name="arriba")
    #         self.rango_de_articulacion_arriba_limite()

    #     self.draw_upper_boundary_overlay(
    #         x_start=x_min, x_width=x_width,
    #         y_upper=self.mw.RdAa_max.value(),
    #         y_middle=self.mw.RdAa_limite.value(),
    #         y_lower=self.mw.RdAa_min.value(),
    #         overlay_name="arriba"
    #     )
    #     self.draw_lower_boundary_overlay(
    #         y_min=self.mw.RdAaB_min.value(),
    #         limite=self.mw.RdAaB_limite.value(),
    #         y_max=self.mw.RdAaB_max.value(),
    #         overlay_name="abajo"
    #     )

    #     # Apply titles and refresh canvas
    #     self.mw.led_titulo_text.setText(y_col)
    #     self.mw.led_legend_text.setText(y_col)
    #     self.reapply_plot_settings()

    #     y_data = df[y_col].dropna()
    #     y_data_min = y_data.min()
    #     y_data_max = y_data.max()

    #     # Force y-limits
    #     self.ax.set_ylim(y_data_min, y_data_max)
    #     self.ax.relim()
    #     self.ax.autoscale_view()

    #     # Save to spinboxes (this is OK — just reflecting actual data range)
    #     self.mw.dsb_y_axis_min.setValue(y_data_min)
    #     self.mw.dsb_y_axis_max.setValue(y_data_max)

    #     # Now compute RdAa overlay values **independently**
    #     rdaa_min = y_data_max - (2 / 5) * (y_data_max - y_data_min)
    #     rdaa_lim = (y_data_max + rdaa_min) / 2

    #     self.mw.RdAa_max.setValue(y_data_max)
    #     # self.mw.RdAa_min.setValue(rdaa_min)
    #     self.mw.RdAa_limite.setValue(rdaa_lim)

    #     print("✅ Values before drawing overlay:",
    #           "RdAa_min =", self.mw.RdAa_min.value(),
    #           "RdAa_max =", self.mw.RdAa_max.value(),
    #           "Limite =", self.mw.RdAa_limite.value())

    #     self.user_modified_rdaa_min = False  # Reset flag on new load

    #     self.canvas.setVisible(True)
    #     self.toolbar.setVisible(True)
    #     self.canvas.draw()

    # def plot_mot(self, df: pd.DataFrame, y_col: str):
    #     self.ax.clear()

    #     # Calculate and set X-axis boundaries
    #     x_min = df['time'].min()
    #     x_max = df['time'].max()
    #     x_width = x_max - x_min
    #     self.x_min = x_min
    #     self.x_max = x_max

    #     # Plot the data line
    #     df.plot(ax=self.ax, x='time', y=y_col,
    #             linewidth=self.parent.spb_thickness_of_line.value())

    #     # Get and apply Y-axis limits from actual data
    #     y_data = df[y_col].dropna()
    #     y_min = y_data.min()
    #     y_max = y_data.max()
    #     self.ax.set_ylim(y_min, y_max)
    #     self.ax.relim()
    #     self.ax.autoscale_view()

    #     # Save for manual axis control
    #     self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX = self.ax.get_xlim()
    #     self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY = self.ax.get_ylim()
    #     self.mw.dsb_x_axis_min.setValue(self.SAVE_INITIAL_minnX)
    #     self.mw.dsb_x_axis_max.setValue(self.SAVE_INITIAL_maxxX)
    #     self.mw.dsb_y_axis_min.setValue(self.SAVE_INITIAL_minnY)
    #     self.mw.dsb_y_axis_max.setValue(self.SAVE_INITIAL_maxxY)

    #     # ✅ If arriba toggle is checked, compute and set RdAa values
    #     if self.mw.tgl_arriba_rDa.isChecked():
    #         y_range = y_max - y_min
    #         rdaa_min = y_max - (2 / 5) * y_range
    #         rdaa_lim = (y_max + rdaa_min) / 2

    #         self.mw.RdAa_max.setValue(y_max)
    #         self.mw.RdAa_min.setValue(rdaa_min)
    #         self.mw.RdAa_limite.setValue(rdaa_lim)

    #         self.draw_upper_band_fill(
    #             x_start=x_min, x_width=x_width, overlay_name="arriba"
    #         )
    #         self.rango_de_articulacion_arriba_limite()

    #     # ✅ Lower overlay (HD)
    #     self.draw_lower_boundary_overlay(
    #         y_min=self.mw.RdAaB_min.value(),
    #         limite=self.mw.RdAaB_limite.value(),
    #         y_max=self.mw.RdAaB_max.value(),
    #         overlay_name="abajo"
    #     )

    #     # Apply titles and refresh canvas
    #     self.mw.led_titulo_text.setText(y_col)
    #     self.mw.led_legend_text.setText(y_col)
    #     self.reapply_plot_settings()

    #     # Final hard Y-limit reset to ensure consistent bounds
    #     self.ax.set_ylim(y_min, y_max)
    #     self.ax.relim()
    #     self.ax.autoscale_view()

    #     # Update Y spinboxes again (for clarity)
    #     self.mw.dsb_y_axis_min.setValue(y_min)
    #     self.mw.dsb_y_axis_max.setValue(y_max)

    #     self.canvas.setVisible(True)
    #     self.toolbar.setVisible(True)
    #     self.canvas.draw()

    def plot_mot(self, df: pd.DataFrame, y_col: str):
        self.ax.clear()

        # X-axis limits
        x_min = df['time'].min()
        x_max = df['time'].max()
        x_width = x_max - x_min
        self.x_min = x_min
        self.x_max = x_max

        # Plot
        df.plot(ax=self.ax, x='time', y=y_col,
                linewidth=self.parent.spb_thickness_of_line.value())

        # Save for reset
        self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX = self.ax.get_xlim()
        self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY = self.ax.get_ylim()

        # Y-axis limits from data
        y_data = df[y_col].dropna()
        y_min = y_data.min()
        y_max = y_data.max()

        print(y_min, y_max)
        # self.ax.set_ylim(y_min, y_max)
        # self.ax.relim()
        # self.ax.autoscale_view()

        self.mw.dsb_x_axis_min.setValue(self.SAVE_INITIAL_minnX)
        self.mw.dsb_x_axis_max.setValue(self.SAVE_INITIAL_maxxX)

        self.mw.dsb_y_axis_min.setValue(self.SAVE_INITIAL_minnY)
        self.mw.dsb_y_axis_max.setValue(self.SAVE_INITIAL_maxxY)

        # ✅ SET INITIAL RdAa VALUES ON LOAD (ALWAYS)
        y_range = y_max - y_min
        rdaa_min = y_max - (2 / 5) * y_range
        rdaa_lim = (y_max + rdaa_min) / 2
        self.mw.RdAa_max.setValue(y_max)
        self.mw.RdAa_min.setValue(rdaa_min)
        self.mw.RdAa_limite.setValue(rdaa_lim)

        # Lower overlay
        self.draw_lower_boundary_overlay(
            y_min=self.mw.RdAaB_min.value(),
            limite=self.mw.RdAaB_limite.value(),
            y_max=self.mw.RdAaB_max.value(),
            overlay_name="abajo"
        )

        # Titles
        self.mw.led_titulo_text.setText(y_col)
        self.mw.led_legend_text.setText(y_col)
        self.reapply_plot_settings()

        # # Hard reapply limits
        # self.ax.set_ylim(y_min, y_max)
        # self.ax.relim()
        # self.ax.autoscale_view()
        # self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY = self.ax.get_ylim()

        self.mw.dsb_y_axis_min.setValue(y_min)
        self.mw.dsb_y_axis_max.setValue(y_max)

        self.canvas.setVisible(True)
        self.toolbar.setVisible(True)
        self.canvas.draw()

    def plot_spinbox_changed(self):
        selected_column = self.main_window.cbx_imported_mot_y.currentText()

        if not selected_column or self.mot_data is None:
            print("No column selected or data not loaded")
            return

        if selected_column not in self.mot_data.columns:
            print(f"Column '{selected_column}' not found in MOT data.")
            return

        # Clear axis and replot
        self.ax.clear()
        self.ax.plot(self.mot_data["time"], self.mot_data[selected_column],
                     linewidth=self.mw.spb_thickness_of_line.value())

        # ✅ Reapply full styling & behavior
        # self.ax.set_xlabel(
        #     "Tiempo (s)", fontsize=self.mw.spb_label_size.value())
        # self.ax.set_ylabel(
        #     "Grados (°)", fontsize=self.mw.spb_label_size.value())
        # self.ax.tick_params(
        #     axis='both', labelsize=self.mw.spb_tick_size.value())
        # self.ax.set_title(
        #     selected_column, fontsize=self.mw.spb_titulo_text_size.value())
        # self.ax.legend(
        #     [selected_column], fontsize=self.mw.spb_legend_text_size.value(), loc='upper right')
        # self.ax.grid(True)

        # Update internal x/y ranges
        self.x_min, self.x_max = self.ax.get_xlim()

        # Update linked UI widgets
        self.update_axis_limit_widgets()

        self.mw.led_titulo_text.setText(selected_column)

        #  Reapply overlays and arrows
        self.mw.led_legend_text.setText(selected_column)
        self.reapply_plot_settings()

        self.canvas.draw_idle()

    # def plot_spinbox_changed(self):
    #     selected_column = self.main_window.cbx_imported_mot_y.currentText()

    #     if not selected_column or self.mot_data is None:
    #         print("No column selected or data not loaded")
    #         return

    #     if selected_column not in self.mot_data.columns:
    #         print(f"Column '{selected_column}' not found in MOT data.")
    #         return

    #     y_values = self.mot_data[selected_column]
    #     x_values = self.mot_data["time"] if "time" in self.mot_data.columns else list(
    #         range(len(y_values)))

    #     self.ax.clear()
    #     self.ax.plot(x_values, y_values)
    #     self.ax.set_title(f"{selected_column}")

    #     self.reapply_plot_settings()
    #     self.update_axis_limit_widgets()
    #     self.update_axis_limit_widgets()

    #     self.canvas.draw_idle()

    def populate_plotting_dropdown(self, dataframe):
        pass

    def reapply_plot_settings(self):
        # ✅ Reapply axis labels and title

        selected_y_col = self.mw.cbx_imported_mot_y.currentText()
        print(f"reapply_plot_settings:           {selected_y_col}")

        self.ax.set_xlabel(
            "Tiempo (s)", fontsize=self.mw.spb_label_size.value())
        self.ax.set_ylabel(
            "Grados (°)", fontsize=self.mw.spb_label_size.value())
        self.ax.tick_params(
            axis='both', labelsize=self.mw.spb_tick_size.value())

        # ✅ Reapply legend (use selected Y variable if legend text is empty)
        legend_text = self.mw.led_legend_text.text().strip()
        if not legend_text:
            legend_text = self.mw.cbx_imported_mot_y.currentText()
        self.ax.legend([legend_text],
                       fontsize=self.mw.spb_legend_text_size.value(),
                       loc='upper right')

        if self.mw.tgl_arriba_rDa.isChecked():
            self.rango_de_articulacion_arriba_limite()
        else:
            self.remove_overlay_by_name("arriba")

        # ✅ Apply 'abajo' overlay if toggle is ON
        if self.mw.tgl_abajo_rDa.isChecked():
            self.rango_de_articulacion_abajo_limite()
        else:
            self.remove_overlay_by_name("abajo")

        # ✅ Title
        title_text = self.mw.led_titulo_text.text().strip()
        if not title_text:
            title_text = self.mw.cbx_imported_mot_y.currentText()
        self.ax.set_title(title_text,
                          fontsize=self.mw.spb_titulo_text_size.value())
        self.mw.led_titulo_text.setText(title_text)
        self.mw.led_legend_text.setText(title_text)

        # ✅ Line thickness (if line exists)
        if self.ax.lines:
            self.ax.lines[0].set_linewidth(
                self.mw.spb_thickness_of_line.value())

        # ✅ Grid
        self.ax.grid(True)

        self.canvas.draw_idle()

    # def remove_overlay_by_name(self, name: str):
    #     print('remove_overlay_by_name')
    #     to_remove = [artist for artist in self.ax.get_children()
    #                  if hasattr(artist, 'overlay_name') and artist.overlay_name == name]

    #     for artist in to_remove:
    #         artist.remove()

    #     self.canvas.draw_idle()

    # def reapply_plot_settings(self):
    #     self.set_title(self.mw.led_titulo_text.text(),
    #                    self.mw.spb_titulo_text_size.value())
    #     self.set_legend(self.mw.led_legend_text.text(),
    #                     self.mw.spb_legend_text_size.value())
    #     self.set_line_thickness(self.mw.spb_thickness_of_line.value())
    #     self.set_label_font_size(self.mw.spb_label_size.value())
    #     self.set_tick_font_size(self.mw.spb_tick_size.value())

    #     # self.update_RdAa_limite_bounds()
    #     # self.rango_de_articulacion_arriba_limite()
    #     # self.arrow_top_visibility()
    #     # self.arrow_bottom_visibility()

    #     self.canvas.draw()

    # def rDa_arriba_visibility(self):
    #     if     :
    #         self.RdAa_max.setEnabled(True)
    #         self.RdAa_limite.setEnabled(True)
    #         self.RdAa_min.setEnabled(True)
    #         self.btn_reset_arriba.setEnabled(True)

    #         self.update_overlay_from_ui(
    #             overlay_name="arriba",
    #             y_upper=self.RdAa_max.value(),
    #             y_middle=self.RdAa_limite.value(),
    #             y_lower=self.RdAa_min.value()
    #         )
    #     else:
    #         self.RdAa_max.setEnabled(False)
    #         self.RdAa_limite.setEnabled(False)
    #         self.RdAa_min.setEnabled(False)
    #         self.btn_reset_arriba.setEnabled(False)

    #         self.clear_limit_overlays("arriba")

    # def rDa_abajo_visibility(self):
    #     if self.tgl_abajo_rDa.isChecked():
    #         self.RdAaB_max.setEnabled(True)
    #         self.RdAaB_limite.setEnabled(True)
    #         self.RdAaB_min.setEnabled(True)
    #         self.btn_reset_abajo.setEnabled(True)

    #         self.draw_lower_boundary_overlay(
    #             y_min=self.RdAaB_min.value(),
    #             limite=self.RdAaB_limite.value(),
    #             y_max=self.RdAaB_max.value(),
    #             overlay_name="abajo"
    #         )
    #     else:
    #         self.RdAaB_max.setEnabled(False)
    #         self.RdAaB_limite.setEnabled(False)
    #         self.RdAaB_min.setEnabled(False)
    #         self.btn_reset_abajo.setEnabled(False)

    #         self.clear_limit_overlays("abajo")

    def rango_de_articulacion_arriba_limite(self):
        limite = self.mw.RdAa_limite.value()
        y_axis_min = self.mw.dsb_y_axis_min.value()
        y_axis_max = self.mw.dsb_y_axis_max.value()

        print(
            f"🔍 Requested overlay: y_axis_max={y_axis_max}, limite={limite}, y_axis_min={y_axis_min}")

        if y_axis_min > limite or limite > y_axis_max:
            print("⚠️ Invalid limit values; skipping overlay update.")
            return

        y_lower = self.mw.RdAa_min.value()

        self.draw_upper_boundary_overlay(
            x_start=self.x_min,
            x_width=self.x_max - self.x_min,
            y_upper=y_axis_max,
            y_middle=limite,
            y_lower=y_lower,
            overlay_name="arriba"
        )

    # def rango_de_articulacion_abajo_limite(self):
    #     # Use the three *bottom* controls, not the axis spinboxes
    #     y_min = self.mw.RdAaB_min.value()
    #     limite = self.mw.RdAaB_limite.value()
    #     y_max = self.mw.RdAaB_max.value()

    #     print(
    #         f"🔍 ABAJO overlay request: y_min={y_min}, limite={limite}, y_max={y_max}")

    #     # Validate order
    #     if not (y_min < limite < y_max):
    #         print("⚠️ Invalid lower overlay values; skipping overlay update.")
    #         return

    #     # Draw the bottom overlay (orange/yellow + red line)
    #     self.draw_lower_boundary_overlay(
    #         y_min=y_min,
    #         limite=limite,
    #         y_max=y_max,
    #         overlay_name="abajo"
    #     )

    # def rango_de_articulacion_abajo_limite(self):
    #     limite = self.mw.RdAaB_limite.value()
    #     y_axis_min = self.mw.dsb_y_axis_min.value()
    #     y_axis_max = self.mw.dsb_y_axis_max.value()

    #     print(
    #         f"🔍 Requested ABAJO overlay: y_axis_min={y_axis_min}, limite={limite}, y_axis_max={y_axis_max}")

    #     if y_axis_min > limite or limite > y_axis_max:
    #         print("⚠️ Invalid limit values for ABAJO; skipping overlay update.")
    #         return

    #     y_lower = self.mw.RdAaB_min.value()

    #     self.draw_lower_boundary_overlay(
    #         y_min=y_axis_min,
    #         limite=limite,
    #         y_max=y_axis_max,
    #         overlay_name="abajo"
    #     )

    # self.draw_lower_boundary_overlay(
    #     x_start=self.x_min,
    #     x_width=self.x_max - self.x_min,
    #     y_upper=limite,
    #     y_middle=y_lower,
    #     y_lower=y_axis_min,
    #     overlay_name="abajo"
    # )

    # def reset_x_axis(self, xmin: float, xmax: float):
    #     self.ax.set_xlim(left=xmin, right=xmax)
    #     self.canvas.draw()

    # def reset_y_axis(self, ymin: float, ymax: float):
    #     self.ax.set_ylim(bottom=ymin, top=ymax)
    #     self.canvas.draw()

    # def reset_x_axis(self):
    #     if self.initial_x_limits:
    #         x_min, x_max = self.initial_x_limits
    #         self.ax.set_xlim(x_min, x_max)
    #         self.mw.dsb_x_axis_min.setValue(x_min)
    #         self.mw.dsb_x_axis_max.setValue(x_max)
    #         self.canvas.draw()

    # def reset_x_axis(self):
    #     print("Resetting X axis")
    #     if self.initial_x_limits:
    #         x_min, x_max = self.initial_x_limits

    #         # 🛡️ Prevent triggering apply_x_limits
    #         with QSignalBlocker(self.mw.dsb_x_axis_min):
    #             self.mw.dsb_x_axis_min.setValue(x_min)
    #         with QSignalBlocker(self.mw.dsb_x_axis_max):
    #             self.mw.dsb_x_axis_max.setValue(x_max)

    #         self.ax.set_xlim(x_min, x_max)
    #         self.canvas.draw()

    # def reset_x_axis(self):
    #     print("🧠 reset_x_axis instance ID:", id(self))
    #     x_min, x_max = self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX
    #     print(f"✅ Resetting X-axis to ({x_min}, {x_max})")
    #     # print(self.SAVE_INITIAL_maxxX, self.SAVE_INITIAL_minnX)
    #     # print(f"plot_mot initial limits:   {self.initial_x_limits}")
    #     # self.ax.set_xlim(self.x_min, self.x_max)
    #     # self.mw.dsb_x_axis_min.setValue(self.x_min)
    #     # self.mw.dsb_x_axis_max.setValue(self.x_max)
    #     # self.canvas.draw_idle()

    #     # if self.initial_x_limits:
    #     #     print(self.initial_x_limits)
    #     #     x_min, x_max = self.initial_x_limits

    #     #     print(f"✅ Resetting spinboxes to X=({x_min}, {x_max})")

    #     #     # 🛡️ Suppress spinbox triggers
    #     #     blocker_min = QSignalBlocker(self.mw.dsb_x_axis_min)
    #     #     blocker_max = QSignalBlocker(self.mw.dsb_x_axis_max)
    #     #     self.mw.dsb_x_axis_min.setValue(x_min)
    #     #     self.mw.dsb_x_axis_max.setValue(x_max)
    #     #     del blocker_min
    #     #     del blocker_max

    # def reset_x_axis(self):
    #     if not hasattr(self, 'SAVE_INITIAL_minnX') or not hasattr(self, 'SAVE_INITIAL_maxxX'):
    #         print("⚠️ reset_x_axis called before SAVE_INITIAL_x is set")
    #         return
    #     print(self.SAVE_INITIAL_maxxX, self.SAVE_INITIAL_minnX)

    # def rango_de_articulacion_arriba_limite(self):
    #     limite = self.mw.RdAa_limite.value()
    #     y_axis_min = self.mw.dsb_y_axis_min.value()
    #     y_axis_max = self.mw.dsb_y_axis_max.value()
    #     y_upper = self.mw.RdAa_max.value()

    #     print(
    #         f"🔍 Requested overlay: y_axis_max={y_axis_max}, limite={limite}, y_axis_min={y_axis_min}")

    #     if y_axis_min > limite or limite > y_axis_max:
    #         print("⚠️ Invalid limit values; skipping overlay update.")
    #         return

    #     if not self.user_modified_rdaa_min:
    #         # Only recalculate if user hasn't manually changed RdAa_min
    #         y_range = y_axis_max - y_axis_min
    #         y_lower = y_axis_max - (2 / 5) * y_range
    #         self.mw.RdAa_min.setValue(y_lower)
    #     else:
    #         y_lower = self.mw.RdAa_min.value()

    #     self.draw_upper_boundary_overlay(
    #         x_start=self.x_min,
    #         x_width=self.x_max - self.x_min,
    #         y_upper=y_axis_max,
    #         y_middle=limite,
    #         y_lower=y_lower,
    #         overlay_name="arriba"
    #     )

    # def rango_de_articulacion_arriba_limite(self):
    #     limite = self.mw.RdAa_limite.value()
    #     y_axis_min = self.mw.dsb_y_axis_min.value()
    #     y_axis_max = self.mw.dsb_y_axis_max.value()
    #     y_upper = self.mw.RdAa_max.value()

    #     print(
    #         f"🔍 Requested overlay: y_axis_max={y_axis_max}, limite={limite}, y_axis_min={y_axis_min}")

    #     if y_axis_min > limite or limite > y_axis_max:
    #         print("⚠️ Invalid limit values; skipping overlay update.")
    #         return

    #     # Calculate fixed yellow box lower bound as 2/5 down from the top of the plot
    #     y_range = y_axis_max - y_axis_min
    #     y_lower = y_axis_max - (2 / 5) * y_range

    #     self.draw_upper_boundary_overlay(
    #         x_start=self.x_min,
    #         x_width=self.x_max - self.x_min,
    #         y_upper=y_axis_max,
    #         y_middle=limite,
    #         y_lower=y_lower,
    #         overlay_name="arriba"
    #     )

    # def rango_de_articulacion_arriba_limite(self):
    #     limite = self.mw.RdAa_limite.value()
    #     y_axis_min = self.mw.dsb_y_axis_min.value()  # Real lower bound of the plot
    #     y_axis_max = self.mw.dsb_y_axis_max.value()  # Real upper bound of the plot
    #     y_upper = self.mw.RdAa_max.value()           # Red line upper region
    #     y_lower = self.mw.RdAa_min.value()           # Red line lower region

    #     print(
    #         f"🔍 Requested overlay: y_axis_max={y_axis_max}, limite={limite}, y_axis_min={y_axis_min}")

    #     if y_axis_min > limite or limite > y_axis_max:
    #         print("⚠️ Invalid limit values; skipping overlay update.")
    #         return

    #     # ✅ Draw upper region overlay (above red line)
    #     self.draw_upper_boundary_overlay(
    #         x_start=self.x_min,
    #         x_width=self.x_max - self.x_min,
    #         y_upper=y_axis_max,
    #         y_middle=limite,
    #         y_lower=y_lower,  # This is just the bottom of the yellow bar
    #         overlay_name="arriba"
    #     )

    def remove_overlay_by_name(self, name: str):

        for artist in list(self.ax.get_children()):
            if hasattr(artist, 'get_gid'):
                gid = artist.get_gid()
                print(f"🗑️ Removed overlay with gid: {gid}")
                if gid and gid.startswith(f"overlay_{name}_"):
                    artist.remove()

    def reset_rdaa_defaults(self):
        y_axis_min = self.mw.dsb_y_axis_min.value()
        y_axis_max = self.mw.dsb_y_axis_max.value()
        y_range = y_axis_max - y_axis_min

        rdaa_max = y_axis_max
        rdaa_min = y_axis_max - (2 / 5) * y_range
        rdaa_lim = (rdaa_max + rdaa_min) / 2

        self.mw.RdAa_max.setValue(rdaa_max)
        self.mw.RdAa_min.setValue(rdaa_min)
        self.mw.RdAa_limite.setValue(rdaa_lim)

        self.rango_de_articulacion_arriba_limite()

    def reset_x_axis(self):
        if not hasattr(self, 'SAVE_INITIAL_minnX') or not hasattr(self, 'SAVE_INITIAL_maxxX'):
            print("⚠️ reset_x_axis called before SAVE_INITIAL_x is set")
            return

        x_min = min(self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX)
        x_max = max(self.SAVE_INITIAL_minnX, self.SAVE_INITIAL_maxxX)

        print(f"🔁 Restoring X limits: {x_min} → {x_max}")
        self.ax.set_xlim(x_min, x_max)
        self.mw.dsb_x_axis_min.setValue(x_min)
        self.mw.dsb_x_axis_max.setValue(x_max)
        self.canvas.draw_idle()

    def reset_y_axis(self):
        if not hasattr(self, 'SAVE_INITIAL_minnY') or not hasattr(self, 'SAVE_INITIAL_maxxY'):
            print("⚠️ reset_y_axis called before SAVE_INITIAL_y is set")
            return
        print(
            f"3)  In reset_y_axis and y_max assignment minnY: {self.SAVE_INITIAL_minnY} maxxY: {self.SAVE_INITIAL_maxxY}")
        y_min = min(self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY)
        y_max = max(self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY)

        print(f"🔁 Restoring Y limits: {y_min} → {y_max}")
        self.ax.set_ylim(self.SAVE_INITIAL_minnY, self.SAVE_INITIAL_maxxY)
        self.mw.dsb_y_axis_min.setValue(self.SAVE_INITIAL_minnY)
        self.mw.dsb_y_axis_max.setValue(self.SAVE_INITIAL_maxxY)

        # self.ax.set_ylim(self.y_min, self.y_max)
        # self.mw.dsb_y_axis_min.setValue(y_min)
        # self.mw.dsb_y_axis_max.setValue(y_max)

        self.user_modified_rdaa_min = False

        self.canvas.draw_idle()

    # def reset_y_axis(self):
    #     print(self.SAVE_INITIAL_maxxY, self.SAVE_INITIAL_minnY)

        # self.ax.set_ylim(self.y_min, self.y_max)
        # self.mw.dsb_y_axis_max.setValue(self.y_max)
        # self.mw.dsb_y_axis_min.setValue(self.y_min)
        # self.canvas.draw_idle()

        # if self.initial_y_limits:
        #     y_min, y_max = self.initial_y_limits
        #     self.ax.set_ylim(y_min, y_max)
        #     self.mw.dsb_y_axis_min.setValue(y_min)
        #     self.mw.dsb_y_axis_max.setValue(y_max)
        #     self.canvas.draw()

    def set_axis_labels(self, xlabel: str, ylabel: str, title: str):
        self.ax.set_xlabel(xlabel, fontsize=self.parent.spb_label_size.value())
        self.ax.set_ylabel(ylabel, fontsize=self.parent.spb_label_size.value())
        self.ax.set_title(
            title, fontsize=self.parent.spb_titulo_text_size.value())
        self.canvas.draw()

    def set_x_axis_min(self, value: float):
        _, xmax = self.ax.get_xlim()
        self.ax.set_xlim(left=value, right=xmax)
        self.canvas.draw()

    def set_x_axis_max(self, value: float):
        xmin, _ = self.ax.get_xlim()
        self.ax.set_xlim(left=xmin, right=value)
        self.canvas.draw()

    def set_y_axis_min(self, value: float):
        print("set_y_axis_min")
        _, ymax = self.ax.get_ylim()
        self.ax.set_ylim(bottom=value, top=ymax)
        self.canvas.draw_idle()

    def set_y_axis_max(self, value: float):
        print("set_y_axis_max")
        ymin, _ = self.ax.get_ylim()
        self.ax.set_ylim(bottom=ymin, top=value)
        self.canvas.draw_idle()

    def set_x_limits(self, x_min, x_max):
        self.ax.set_xlim(x_min, x_max)
        self.canvas.draw_idle()

    def set_y_limits(self, y_min, y_max):
        self.ax.set_ylim(y_min, y_max)
        self.canvas.draw_idle()

    def set_title(self, text: str, size: int):
        """Update the plot title and its font size."""
        self.ax.set_title(text, fontsize=size)
        self.canvas.draw_idle()

    def set_legend(self, text: str, size: int):
        """Update the legend text and size."""
        self.ax.legend([text], fontsize=size, loc='upper right')
        self.canvas.draw_idle()

    def set_line_thickness(self, thickness: float):
        """Update the thickness of the primary line."""
        if self.ax.lines:
            self.ax.lines[0].set_linewidth(thickness)
            self.canvas.draw_idle()

    def set_label_font_size(self, size):
        """Set the font size of axis labels (X and Y)."""
        self.ax.set_xlabel(self.ax.get_xlabel(), fontsize=size)
        self.ax.set_ylabel(self.ax.get_ylabel(), fontsize=size)
        self.canvas.draw_idle()

    def set_tick_font_size(self, size):
        """Set the font size of tick labels on both axes."""
        self.ax.tick_params(axis='both', labelsize=size)
        self.canvas.draw_idle()

    def titulo_size_change(self):
        self.ax.set_title(self.led_titulo_text.text(
        ), fontsize=self.spb_titulo_text_size.value())
        self.canvas.draw()

    def titulo_text_change(self):
        self.ax.set_title(self.led_titulo_text.text(
        ), fontsize=self.spb_titulo_text_size.value())
        self.canvas.draw()

    def toggle_graficando_anotaciones(self, toggleflag):

        self.mw.lbl_texto_de_flecha.setEnabled(toggleflag)
        self.mw.led_flecha_arriba.setEnabled(toggleflag)
        self.mw.lbl_text_size_top_arrow.setEnabled(toggleflag)
        self.mw.dsb_x_pos_arrow_top.setEnabled(toggleflag)
        self.mw.dsb_y_pos_arrow_top.setEnabled(toggleflag)
        self.mw.dsb_length_arrow_top.setEnabled(toggleflag)
        self.mw.spb_size_top_arrow_text.setEnabled(toggleflag)

        self.mw.led_flecha_abajo.setEnabled(toggleflag)
        self.mw.lbl_text_size_bottom_arrow.setEnabled(toggleflag)
        self.mw.dsb_x_pos_arrow_bottom.setEnabled(toggleflag)
        self.mw.dsb_y_pos_arrow_bottom.setEnabled(toggleflag)
        self.mw.dsb_length_arrow_bottom.setEnabled(toggleflag)
        self.mw.spb_size_bottom_arrow_text.setEnabled(toggleflag)

    # def toggle_upper_overlay(self, checked: bool):
    #     if checked:
    #         self.draw_upper_band_fill(
    #             x_start=self.x_min,
    #             x_width=self.x_max - self.x_min,
    #             overlay_name="arriba"
    #         )
    #         self.rango_de_articulacion_arriba_limite()
    #     else:
    #         self.remove_overlay_by_name("arriba")
    #         self.canvas.draw_idle()

    # def toggle_lower_overlay(self, checked: bool):
    #     if checked:
    #         self.draw_lower_band_fill(
    #             x_start=self.x_min,
    #             x_width=self.x_max - self.x_min,
    #             overlay_name="abajo"
    #         )
    #         self.rango_de_articulacion_abajo_limite()
    #     else:
    #         self.remove_overlay_by_name("abajo")
    #         self.canvas.draw_idle()

    def toggle_upper_overlay(self, checked: bool):
        if checked:
            self.draw_upper_band_fill(
                x_start=self.x_min,
                x_width=self.x_max - self.x_min,
                overlay_name="arriba"
            )
            self.rango_de_articulacion_arriba_limite()
        else:
            self.remove_overlay_by_name("arriba")
            self.canvas.draw_idle()

    def top_arrow_size_change(self):
        if hasattr(self, "top_arrow") and self.top_arrow:
            self.top_arrow.remove()

        self.top_arrow = self.ax.annotate(
            self.mw.led_flecha_arriba.text(),
            xy=(self.mw.dsb_x_pos_arrow_top.value(),
                self.mw.dsb_y_pos_arrow_top.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_length_arrow_top.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_top_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )

        self.canvas.draw()

    from PyQt5.QtCore import QSignalBlocker
    from matplotlib import patches

    def ensure_lower_bands_initialized(self):
        """
        Make sure the lower V-bands (RdAaB_min, RdAaB_limite, RdAaB_max)
        have valid values. If not, set them to the bottom 2/5 of the
        current Y range, with the red line (limite) at the midpoint.
        """
        y_min, y_max = self.ax.get_ylim()
        rng = y_max - y_min
        if rng <= 0:
            return

        cur_min = self.mw.RdAaB_min.value()
        cur_lim = self.mw.RdAaB_limite.value()
        cur_max = self.mw.RdAaB_max.value()

        # Already valid? Nothing to do.
        if cur_min < cur_lim < cur_max:
            return

        new_min = y_min
        new_max = y_min + (2.0 / 5.0) * rng
        new_lim = (new_min + new_max) / 2.0

        # Update without triggering each other's signals
        with QSignalBlocker(self.mw.RdAaB_min), \
                QSignalBlocker(self.mw.RdAaB_max), \
                QSignalBlocker(self.mw.RdAaB_limite):
            self.mw.RdAaB_min.setValue(new_min)
            self.mw.RdAaB_max.setValue(new_max)
            self.mw.RdAaB_limite.setValue(new_lim)

        self.update_RdAaB_limite_bounds()

    def update_RdAaB_limite_bounds(self):
        """
        Keep RdAaB_limite clamped to [RdAaB_min, RdAaB_max].
        Also sets the spinbox min/max so the UI matches.
        """
        lo = self.mw.RdAaB_min.value()
        hi = self.mw.RdAaB_max.value()

        self.mw.RdAaB_limite.blockSignals(True)
        val = self.mw.RdAaB_limite.value()
        if val < lo:
            self.mw.RdAaB_limite.setValue(lo)
        elif val > hi:
            self.mw.RdAaB_limite.setValue(hi)
        self.mw.RdAaB_limite.setMinimum(lo)
        self.mw.RdAaB_limite.setMaximum(hi)
        self.mw.RdAaB_limite.blockSignals(False)

    def draw_lower_band_fill(self, *, x_start, x_width, overlay_name="abajo_fill"):
        """
        Paint the bottom two 1/5ths of the plot: bottom is orange, above it yellow.
        This is a static background fill (no red line).
        """
        self.clear_limit_overlays(overlay_name)

        y_min, y_max = self.ax.get_ylim()
        band = (y_max - y_min) / 5.0

        # Bottom 1/5 = orange
        orange = patches.Rectangle(
            (x_start, y_min), x_width, band,
            facecolor='#ffa836', alpha=0.5, linewidth=0, zorder=0
        )
        orange.set_gid(f"overlay_{overlay_name}_orange")
        self.ax.add_patch(orange)

        # Second 1/5 = yellow
        yellow = patches.Rectangle(
            (x_start, y_min + band), x_width, band,
            facecolor='#ffe060', alpha=0.5, linewidth=0, zorder=0
        )
        yellow.set_gid(f"overlay_{overlay_name}_yellow")
        self.ax.add_patch(yellow)

        self.canvas.draw_idle()

    def draw_lower_boundary_overlay(self, *, y_min, limite, y_max, overlay_name="abajo"):
        """
        Draw the actual lower overlay using the three values:
          - orange from y_min → limite
          - yellow from limite → y_max
          - red line at limite
        """
        if not (y_min < limite < y_max):
            return

        self.clear_limit_overlays(overlay_name)

        orange = self.ax.axhspan(
            y_min, limite, facecolor="orange", alpha=0.3, zorder=0)
        orange.set_gid(f"overlay_{overlay_name}_orange")

        yellow = self.ax.axhspan(
            limite, y_max, facecolor="yellow", alpha=0.3, zorder=0)
        yellow.set_gid(f"overlay_{overlay_name}_yellow")

        line = self.ax.axhline(limite, color="red",
                               linewidth=2.0, linestyle="-", zorder=0)
        line.set_gid(f"overlay_{overlay_name}_line")

        self.canvas.draw_idle()

    def rango_de_articulacion_abajo_limite(self):
        """
        Read the UI (RdAaB_min/limite/max) and redraw the lower overlay.
        Does nothing if values are out of order.
        """
        y_min = self.mw.RdAaB_min.value()
        limite = self.mw.RdAaB_limite.value()
        y_max = self.mw.RdAaB_max.value()

        if not (y_min < limite < y_max):
            return

        self.draw_lower_boundary_overlay(
            y_min=y_min, limite=limite, y_max=y_max, overlay_name="abajo"
        )

    def toggle_lower_overlay(self, checked: bool):
        """
        Toggle for the lower overlay button.
        When turning on, we:
          1) Ensure the numbers are valid
          2) Draw the static 2/5 fill
          3) Draw the red-line overlay driven by RdAaB_* spinboxes
        """
        if checked:
            self.ensure_lower_bands_initialized()
            self.draw_lower_band_fill(
                x_start=self.x_min,
                x_width=self.x_max - self.x_min,
                overlay_name="abajo"
            )
            self.rango_de_articulacion_abajo_limite()
        else:
            self.remove_overlay_by_name("abajo")
            self.canvas.draw_idle()

    def update_axis_limit_widgets(self):
        """
        Update the X/Y min/max spinboxes from the current axes,
        then keep the lower bands valid and redrawn (if the toggle is on).
        """
        x_min, x_max = self.ax.get_xlim()
        y_min, y_max = self.ax.get_ylim()

        self.mw.dsb_x_axis_min.setValue(x_min)
        self.mw.dsb_x_axis_max.setValue(x_max)
        self.mw.dsb_y_axis_min.setValue(y_min)
        self.mw.dsb_y_axis_max.setValue(y_max)

        self.ensure_lower_bands_initialized()
        if self.mw.tgl_abajo_rDa.isChecked():
            self.rango_de_articulacion_abajo_limite()

    def remove_overlay_by_name(self, name: str):
        """
        Delete any previously drawn lower overlay pieces by their gid prefix.
        """
        for artist in list(self.ax.get_children()):
            if hasattr(artist, 'get_gid'):
                gid = artist.get_gid()
                if gid and gid.startswith(f"overlay_{name}_"):
                    artist.remove()

    # def update_axis_limit_widgets(self):
    #     x_min, x_max = self.ax.get_xlim()
    #     y_min, y_max = self.ax.get_ylim()

    #     print(
    #         f"Setting axis limits (update_axis_limit_widget) : X=({x_min}, {x_max}), Y=({y_min}, {y_max})")

    #     self.mw.dsb_x_axis_min.setValue(x_min)
    #     self.mw.dsb_x_axis_max.setValue(x_max)
    #     self.mw.dsb_y_axis_min.setValue(y_min)
    #     self.mw.dsb_y_axis_max.setValue(y_max)

    #     # Set default upper red line to 2/5 from top of Y range
    #     y_range = y_max - y_min
    #     if y_range > 0:
    #         default_upper_red = y_max - (2 / 5) * y_range
    #         self.mw.RdAa_max.setValue(default_upper_red)
    #         print(f"🟥 Default red line (RdAa_max) set to: {default_upper_red}")
    #     else:
    #         print("⚠️ Skipped red line init: invalid Y range")

    # def update_axis_limit_widgets(self):
    #     # Get current axis limits from the plot
    #     x_min, x_max = self.ax.get_xlim()
    #     y_min, y_max = self.ax.get_ylim()

    #     print(
    #         f"Setting axis limits (update_axis_limit_widget) : X=({x_min}, {x_max}), Y=({y_min}, {y_max})")

    #     # Update UI spinboxes for X and Y axis limits
    #     self.mw.dsb_x_axis_min.setValue(x_min)
    #     self.mw.dsb_x_axis_max.setValue(x_max)
    #     self.mw.dsb_y_axis_min.setValue(y_min)
    #     self.mw.dsb_y_axis_max.setValue(y_max)

    #     # --- Articulation range overlays setup ---
    #     y_range = y_max - y_min
    #     if y_range > 0:
    #         # ✅ RdAa_max is tied directly to y_max
    #         self.mw.RdAa_max.setValue(y_max)

    #         # ✅ RdAa_min is 2/5 down from y_max
    #         rdaa_min = y_max - (2 / 5) * y_range
    #         self.mw.RdAa_min.setValue(rdaa_min)

    #         # ✅ RdAa_limite starts halfway between max and min
    #         rdaa_limite = (y_max + rdaa_min) / 2
    #         self.mw.RdAa_limite.setValue(rdaa_limite)

    #         print(f"✅ RdAa_max set to {y_max} (tied to y_max)")
    #         print(f"✅ RdAa_min set to {rdaa_min} (2/5 down from top)")
    #         print(f"✅ RdAa_limite initialized to midpoint: {rdaa_limite}")
    #     else:
    #         print("⚠️ Skipped red overlay init due to invalid Y range")

    # def update_axis_limit_widgets(self):
    #     # Get current axis limits from the plot
    #     x_min, x_max = self.ax.get_xlim()
    #     y_min, y_max = self.ax.get_ylim()

    #     print(
    #         f"Setting axis limits (update_axis_limit_widget) : X=({x_min}, {x_max}), Y=({y_min}, {y_max})")

    #     # ✅ These are the true plot boundaries and must not be tied to RdAa
    #     self.mw.dsb_x_axis_min.setValue(x_min)
    #     self.mw.dsb_x_axis_max.setValue(x_max)
    #     self.mw.dsb_y_axis_min.setValue(y_min)
    #     self.mw.dsb_y_axis_max.setValue(y_max)

    #     # ✅ Articulation range config (completely independent from Y min)
    #     y_range = y_max - y_min
    #     if y_range > 0:
    #         self.mw.RdAa_max.setValue(y_max)  # tied to true plot top
    #         rdaa_min = y_max - (2 / 5) * y_range  # 2/5 down from top
    #         self.mw.RdAa_min.setValue(rdaa_min)

    #         limite = (y_max + rdaa_min) / 2  # midpoint for red line
    #         self.mw.RdAa_limite.setValue(limite)

    #         print(
    #             f"✅ RdAa_max = {y_max}, RdAa_min = {rdaa_min}, Limite = {limite}")
    #     else:
    #         print("⚠️ Skipped RdAa init: invalid Y range")

    # def update_axis_limit_widgets(self):
    #     # Get true plot limits from axes
    #     x_min, x_max = self.ax.get_xlim()
    #     y_min, y_max = self.ax.get_ylim()

    #     print(
    #         f"Setting axis limits (update_axis_limit_widget) : X=({x_min}, {x_max}), Y=({y_min}, {y_max})")

    #     # Set true plot limits (not related to articulation range)
    #     self.mw.dsb_x_axis_min.setValue(x_min)
    #     self.mw.dsb_x_axis_max.setValue(x_max)
    #     self.mw.dsb_y_axis_min.setValue(y_min)
    #     self.mw.dsb_y_axis_max.setValue(y_max)

    #     # ✅ Calculate independent articulation region values
    #     y_range = y_max - y_min
    #     if y_range > 0:
    #         # RdAa_max is tied to the top of the plot
    #         self.mw.RdAa_max.setValue(y_max)

    #         # RdAa_min is exactly 2/5 down from the top (not tied to y_min!)
    #         rdaa_min = y_max - (2 / 5) * y_range
    #         self.mw.RdAa_min.setValue(rdaa_min)

    #         # Set midpoint for red line
    #         limite = (y_max + rdaa_min) / 2
    #         self.mw.RdAa_limite.setValue(limite)

    #         print(
    #             f"✅ RdAa_max = {y_max}, RdAa_min = {rdaa_min}, Limite = {limite}")
    #     else:
    #         print("⚠️ Skipped RdAa init: invalid Y range")

    # def update_RdAaB_limite_bounds(self):
    #     min_v = self.mw.RdAaB_min.value()
    #     max_v = self.mw.RdAaB_max.value()

    #     # clamp current value and set bounds (avoid feedback loops)
    #     self.mw.RdAaB_limite.blockSignals(True)
    #     cur = self.mw.RdAaB_limite.value()
    #     if cur < min_v:
    #         self.mw.RdAaB_limite.setValue(min_v)
    #     elif cur > max_v:
    #         self.mw.RdAaB_limite.setValue(max_v)
    #     self.mw.RdAaB_limite.setMinimum(min_v)
    #     self.mw.RdAaB_limite.setMaximum(max_v)
    #     self.mw.RdAaB_limite.blockSignals(False)

    def update_axis_limit_widgets(self):
        x_min, x_max = self.ax.get_xlim()
        y_min, y_max = self.ax.get_ylim()

        print(
            f"Setting axis limits from plot: X=({x_min}, {x_max}), Y=({y_min}, {y_max})")

        self.mw.dsb_x_axis_min.setValue(x_min)
        self.mw.dsb_x_axis_max.setValue(x_max)
        self.mw.dsb_y_axis_min.setValue(y_min)
        self.mw.dsb_y_axis_max.setValue(y_max)

    def update_y_axis_min_only(self):
        y_min = self.mw.RdAa_min.value()
        _, y_max = self.ax.get_ylim()
        self.ax.set_ylim(y_min, y_max)
        self.canvas.draw_idle()
        self.rango_de_articulacion_arriba_limite()

    def update_y_axis_max_only(self):
        y_max = self.mw.RdAa_max.value()
        y_min, _ = self.ax.get_ylim()
        self.ax.set_ylim(y_min, y_max)
        self.canvas.draw_idle()
        self.rango_de_articulacion_arriba_limite()

    # def update_RdAa_limite_bounds(self):
    #     print("the_min_yellow_value")
    #     # min_val = self.mw.RdAa_min.value()
    #     # max_val = self.mw.RdAa_max.value()
    #     # if min_val < max_val:
    #     #     self.mw.RdAa_limite.setMinimum(min_val)
    #     #     self.mw.RdAa_limite.setMaximum(max_val)
    #     # else:
    #     #     print(f"⚠️ Invalid min/max range: min={min_val}, max={max_val}")

    def update_RdAa_limite_bounds(self):
        min_val = self.mw.RdAa_min.value()
        max_val = self.mw.RdAa_max.value()

        if min_val < max_val:
            self.mw.RdAa_limite.setMinimum(min_val)
            self.mw.RdAa_limite.setMaximum(max_val)

            # Optional: Re-center the limite when bounds change
            current_limite = self.mw.RdAa_limite.value()
            if not (min_val <= current_limite <= max_val):
                new_limite = (min_val + max_val) / 2
                self.mw.RdAa_limite.setValue(new_limite)

            # Redraw the upper overlay using current values
            self.redraw_upper_boundary()
        else:
            print(f"⚠️ Invalid min/max range: min={min_val}, max={max_val}")

    def redraw_upper_boundary(self):
        x_min = self.x_min
        x_width = self.x_max - x_min
        y_max = self.mw.dsb_y_axis_max.value()
        rdaa_min = self.mw.RdAa_min.value()
        rdaa_limite = self.mw.RdAa_limite.value()

        self.draw_upper_boundary_overlay(
            x_start=x_min,
            x_width=x_width,
            y_upper=y_max,
            y_middle=rdaa_limite,
            y_lower=rdaa_min,
            overlay_name="arriba"
        )
        self.canvas.draw_idle()

    def update_label_font_size(self, size):
        """Update font size of axis labels and title."""
        self.ax.set_xlabel(self.ax.get_xlabel(), fontsize=size)
        self.ax.set_ylabel(self.ax.get_ylabel(), fontsize=size)
        self.ax.set_title(self.ax.get_title(), fontsize=size)
        self.canvas.draw_idle()

    def update_overlay_from_ui(self, overlay_name, y_upper, y_middle, y_lower):
        print(
            f"🔍 Requested overlay: y_max={y_upper}, limite={y_middle}, y_min={y_lower}")
        if not (y_lower < y_middle < y_upper):
            print(f"⚠️ Invalid limit values; skipping overlay update.")
            return

        self.draw_upper_boundary_overlay(
            x_start=self.x_min,
            x_width=self.x_max - self.x_min,
            y_upper=y_upper,
            y_middle=y_middle,
            y_lower=y_lower,
            overlay_name=overlay_name
        )

    def update_y_axis_limits_from_rdAa(self):
        if not hasattr(self, 'main_window'):
            print("⚠️ Cannot update Y-axis limits: missing reference to main_window.")
            return

        try:
            y_min = self.main_window.RdAa_min.value()
            y_max = self.main_window.RdAa_max.value()

            if y_min >= y_max:
                print(
                    f"⚠️ Invalid Y axis limits: min {y_min} is not less than max {y_max}")
                return

            self.ax.set_ylim(y_min, y_max)
            self.canvas.draw_idle()
        except Exception as e:
            print(f"❌ Failed to update Y-axis limits from RdAa spinboxes: {e}")

    # def draw_lower_boundary_overlay(self, y_min, limite, y_max, overlay_name="lower"):
    #     """
    #     Draw a red line at 'limite', a yellow patch between limite and y_max,
    #     and a red-orange patch from y_min to limite.
    #     """
    #     # Clear old overlays
    #     self.clear_limit_overlays(overlay_name)

    #     if not (y_min < limite < y_max):
    #         print(
    #             f"⚠️ Invalid lower boundary values: y_min={y_min}, limite={limite}, y_max={y_max}")
    #         return

    #     print(
    #         f"🔍 Drawing lower overlay: y_min={y_min}, limite={limite}, y_max={y_max}")

    #     # Red horizontal line
    #     line = self.ax.axhline(
    #         limite, color='red', linewidth=2, linestyle='--', label="Lower limit")
    #     line.set_gid(f"overlay_{overlay_name}_line")

    #     # Yellow patch above the limit
    #     yellow_patch = self.ax.axhspan(
    #         limite, y_max, facecolor='yellow', alpha=0.3)
    #     yellow_patch.set_gid(f"overlay_{overlay_name}_yellow")

    #     # Red-orange patch below the limit
    #     red_patch = self.ax.axhspan(
    #         y_min, limite, facecolor='#FF5500', alpha=0.2)
    #     red_patch.set_gid(f"overlay_{overlay_name}_red")

    #     self.canvas.draw_idle()

    # def clear_limit_overlays(self):
    #     """Remove all previously drawn overlays tagged with `_is_limit_overlay`."""
    #     # Remove tagged lines
    #     self.ax.lines[:] = [line for line in self.ax.lines if not getattr(
    #         line, "_is_limit_overlay", False)]

    #     # Remove tagged patches
    #     for patch in list(self.ax.patches):
    #         if getattr(patch, "_is_limit_overlay", False):
    #             patch.remove()


# Group 1:  Axis & Label Controls


    def update_label_size(self, size: int):
        self.ax.xaxis.label.set_size(size)
        self.ax.yaxis.label.set_size(size)
        self.canvas.draw()

    def update_rdaa_limits(self):
        y_min, y_max = self.ax.get_ylim()
        y_range = y_max - y_min

        if y_range <= 0:
            print("⚠️ Skipping RdAa update due to invalid y-range")
            return

        rdaa_min = y_max - (2 / 5) * y_range
        limite = (y_max + rdaa_min) / 2

        self.mw.RdAa_max.setValue(y_max)
        self.mw.RdAa_min.setValue(rdaa_min)
        self.mw.RdAa_limite.setValue(limite)

        print(
            f"✅ update_rdaa_limits(): max={y_max:.2f}, min={rdaa_min:.2f}, limite={limite:.2f}")

    # def update_rdaa_limits(self):
    #     # Always use actual plot limits, not spinbox values
    #     y_min, y_max = self.ax.get_ylim()
    #     y_range = y_max - y_min

    #     if y_range <= 0 or y_max == 0.0:
    #         print("⚠️ Skipping update_rdaa_limits(): Invalid y_range or not plotted yet.")
    #         return

    #     self.mw.RdAa_max.setValue(y_max)

    #     rdaa_min = y_max - (2 / 5) * y_range  # 40% down from the top
    #     self.mw.RdAa_min.setValue(rdaa_min)

    #     limite = (y_max + rdaa_min) / 2
    #     self.mw.RdAa_limite.setValue(limite)

    #     print(
    #         f"✅ update_rdaa_limits(): y_max={y_max}, rdaa_min={rdaa_min}, limite={limite}")

    def update_tick_size(self, size: int):
        self.ax.tick_params(axis='both', labelsize=size)
        self.canvas.draw()

    def update_title_size(self, size: int):
        self.ax.title.set_fontsize(size)
        self.canvas.draw()

    def update_legend_size(self, size: int):
        legend = self.ax.get_legend()
        if legend:
            # legend.set_fontsize(size)
            for text in legend.get_texts():
                text.set_fontsize(size)
            self.canvas.draw()

    ''' REINSTATE THIS AT SOME POINT
   def add_upper_range_overlay(self, minx, maxx, maxy, offset):

        rect = patches.Rectangle((minx, maxy), maxx + 10, -offset,
                                 linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
        rect2 = patches.Rectangle((minx, maxy - offset), maxx + 10, -offset,
                                  linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
        self.ax.add_patch(rect)
        self.ax.add_patch(rect2)
        self.ax.axhline(y=maxy - offset, color='r', linestyle='-')
        self.canvas.draw()

    def add_lower_range_overlay(self, minx, maxx, miny, offset):
        import matplotlib.patches as patches
        rect3 = patches.Rectangle((minx, miny + offset), maxx + 10, offset,
                                  linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
        rect4 = patches.Rectangle((minx, miny), maxx + 10, offset,
                                  linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
        self.ax.add_patch(rect3)
        self.ax.add_patch(rect4)
        self.ax.axhline(y=miny + offset, color='r', linestyle='-')
        self.canvas.draw()
        '''

# Group 2: Axis Limit Control & Reset

    # def rango_de_articulacion_arriba_max(self):
    #     # print("rango_de_articulacion_arriba_max")
    #     pass

    # def rango_de_articulacion_arriba_limite(self):
    #     minnX = self.minnX
    #     maxxX = self.maxxX
    #     y_max = self.y_max
    #     limite = float(self.ui.spinBox_limite.value())
    #     rdaa_min = float(self.ui.spinBox_minimo.value())

    #     self.clear_overlays()
    #     self..draw_limit_overlay(
    #         x_start=minnX,
    #         x_width=maxxX - minnX,
    #         y_upper=y_max,
    #         y_middle=limite,
    #         y_lower=rdaa_min
    #     )

    # # def rango_de_articulacion_arriba_limite(self):
    # #     self..update_upper_range(
    # #         self.minnX,
    # #         self.maxxX,
    # #         self.dsb_y_axis_max.value(),
    # #         self.RdAa_limite.value(),
    # #         self.RdAa_min.value()
    # #     )

    #     # # print("range offset", self.range_offset)

    #     # self.rect.remove()
    #     # self.rect2.remove()

    #     # self.boundary_line.remove()
    #     # # self.myFigTop.draw()

    #     # # print(self.myFigTop.axes.axhline())

    #     # # print((self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())

    #     # # print( self.ui.RdAa_limite.value())
    #     # self.boundary_line = self.ax.axhline(
    #     #     y=self.RdAa_limite.value(), color='r', linestyle='-')

    #     # # #self.line = patches.Rectangle((self.minnX, (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value()),  self.maxxX+10, 0.25, linewidth=0.25, facecolor='red')
    #     # # #self.myFigTop.axes.add_patch(self.line)

    #     # # x,y,width,height

    #     # self.rect = patches.Rectangle((self.minnX, self.dsb_y_axis_max.value()),  self.maxxX+10, -1*(
    #     #     self.dsb_y_axis_max.value() - self.RdAa_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
    #     # self.rect2 = patches.Rectangle((self.minnX, self.RdAa_limite.value()), self.maxxX+10, self.RdAa_min.value(
    #     # ) - self.RdAa_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)

    #     # # print('self.inital_upper_boundary',self.inital_upper_boundary)

    #     # # self.rect3 = patches.Rectangle((self.minnX,  self.minnY + self.range_offset),  self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha = 0.5)
    #     # # self.rect4 = patches.Rectangle((self.minnX,  self.minnY),  self.maxxX+10, (self.range_offset), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha = 0.5)

    #     # self.ax.add_patch(self.rect)
    #     # self.ax.add_patch(self.rect2)

    #     # # self.myFigTop.draw()
    #     # self..canvas.draw()

    #     # # self.myFigTop.axes.add_patch(self.rect3)
    #     # # self.myFigTop.axes.add_patch(self.rect4)

    #     # # self.show()

    #     # # print((-1*self.range_offset)+self.ui.RdAa_limite.value())
    #     # # print(self.myFigTop.axes.get_ylim()[1])
    #     # # print(self.maxxY)

    #     # # print("boo",self.myFigTop.axes.get_ylim()[1] - self.range_offset)

    # def rango_de_articulacion_arriba_min(self):
    #     self.update_upper_min(
    #         self.minnX,
    #         self.maxxX,
    #         self.dsb_y_axis_max.value(),
    #         self.RdAa_limite.value(),
    #         self.RdAa_min.value()
    #     )
    #     # # rect = patches.Rectangle((self.minnX, self.maxxY+10),  self.maxxX+10, self.extremo_min.value() , linewidth=1, edgecolor='r', facecolor='r', alpha = 0.5)
    #     # # self.myFigTop.axes.add_patch(rect)

    #     # # print('init rect2 bottom',self.initial_rect2_bottom_limit)
    #     # # print('---',self.ui.RdAa_min.value())

    #     # # self.current_rango_de_art_arriba_min = self.ui.RdAa_min.value() - self.range_offset

    #     # # print("extremo_min_change")
    #     # self.rect2.remove()

    #     # self.rect2 = patches.Rectangle((self.minnX,   self.RdAa_limite.value()),  self.maxxX+10, -1*(
    #     #     self.RdAa_limite.value() - self.RdAa_min.value()), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)

    #     # # print('maxxY',self.maxxY )
    #     # # print('(self.maxxY - self.range_offset)', (self.range_offset))
    #     # # print(' (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())',  (self.maxxY - self.range_offset)+self.ui.RdAa_limite.value())
    #     # # print(' self.ui.RdAa_limite.value()',  (self.ui.RdAa_limite.value()))
    #     # # print(' self.ui.RdAa_limite.value()',  -1*(self.ui.RdAa_limite.value()  - self.ui.RdAa_min.value() )   )

    #     # self.ax.add_patch(self.rect2)

    #     # # self.myFigTop.draw()
    #     # self.canvas.draw()

    # def rango_de_articulacion_abajo_limite(self):
    #     self.boundary_line_lower.remove()
    #     self.rect3.remove()
    #     self.rect4.remove()

    #     self.boundary_line_lower = self.ax.axhline(
    #         y=self.RdAaB_limite.value(), color='r', linestyle='-')

    #     self.rect3 = patches.Rectangle((self.minnX, self.RdAaB_max.value()),  self.maxxX+10, (self.RdAaB_limite.value(
    #     )-self.RdAaB_max.value()), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
    #     self.rect4 = patches.Rectangle((self.minnX, self.dsb_y_axis_min.value()),  self.maxxX+10, -1*(
    #         self.dsb_y_axis_min.value() - self.RdAaB_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)

    #     self.ax.add_patch(self.rect3)
    #     self.ax.add_patch(self.rect4)

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def rango_de_articulacion_arriba_max(self):
    #     self.rect3.remove()
    #     self.rect3 = patches.Rectangle((self.minnX, self.RdAaB_limite.value()), self.maxxX+10, self.RdAaB_max.value(
    #     ) - self.RdAaB_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
    #     self.ax.add_patch(self.rect3)

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def label_size_change(self):
    #     self.myFigTop.axes.set_xlabel(
    #         'Tiempo (s)', fontsize=self.spb_label_size.value())
    #     self.myFigTop.axes.set_ylabel(
    #         'Degrados (°)', fontsize=self.spb_label_size.value())
    #     self.myFigTop.draw()

    # def tick_size_change(self):
    #     self.myFigTop.axes.tick_params(
    #         axis='both', labelsize=self.spb_tick_size.value())
    #     self.myFigTop.draw()

    # print("populate ok")

    # def toggle_graficando_anotaciones(self, toggleflag):

    #     self.lbl_texto_de_flecha.setEnabled(toggleflag)
    #     self.led_flecha_arriba.setEnabled(toggleflag)

    #     self.lbl_text_size_top_arrow.setEnabled(toggleflag)
    #     self.spb_size_top_arrow_text.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_x.setEnabled(toggleflag)
    #     self.dsb_x_pos_arrow_top.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_Y_cabeza.setEnabled(toggleflag)
    #     self.dsb_length_arrow_top.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_y_cola.setEnabled(toggleflag)
    #     self.dsb_y_pos_arrow_top.setEnabled(toggleflag)

    #     self.lbl_large_de_line_arriba.setEnabled(toggleflag)
    #     self.led_arrow_size_top.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_abajo.setEnabled((toggleflag))

    #     self.lbl_texto_de_flecha_abajo.setEnabled(toggleflag)
    #     self.led_flecha_abajo.setEnabled(toggleflag)

    #     self.lbl_text_size_bottom_arrow.setEnabled(toggleflag)
    #     self.spb_size_bottom_arrow_text.setEnabled(toggleflag)
    #     self.lbl_posicion_de_la_flecha_x_abajo.setEnabled(toggleflag)
    #     self.dsb_x_pos_arrow_bottom.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_y_cola_abajo.setEnabled(
    #         toggleflag)
    #     self.dsb_length_arrow_bottom.setEnabled(toggleflag)

    #     self.lbl_posicion_de_la_flecha_Y_cabeza_abajo.setEnabled(
    #         toggleflag)
    #     self.dsb_y_pos_arrow_bottom.setEnabled(toggleflag)

    #     self.lbl_large_de_line_abajo.setEnabled(toggleflag)
    #     self.led_arrow_size_bottom.setEnabled(toggleflag)

    # def flechas_state_changed(self):
    #     if mw.cbx_show_flecha.isChecked():
    #         mw.toggle_graficando_anotaciones(True)
    #     else:
    #         mw.toggle_graficando_anotaciones(False)

    # def legend_size_change(self):
    #     self.myFigTop.axes.legend([self.led_legend_text.text(
    #     )], fontsize=self.spb_legend_text_size.value(), loc='upper right')
    #     self.myFigTop.draw()

    # def y_axis_max_change(self):

    #     self.current_maxxY = self.dsb_y_axis_max.value() - self.maxxY

    #     self.ax.set_ylim(
    #         self.dsb_y_axis_min.value(), self.dsb_y_axis_max.value())

    #     current = self.dsb_y_axis_max.value()
    #     self.RdAa_max.setValue(current)
    #     # print('y_axis_max_change',current)

    #     self.rect.remove()
    #     self.rect = patches.Rectangle((self.minnX, self.dsb_y_axis_max.value()),  self.maxxX+10, (self.RdAa_limite.value(
    #     )-self.dsb_y_axis_max.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
    #     self.ax.add_patch(self.rect)
    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def y_axis_max_change2(self):
    #     current = self.RdAa_max.value()
    #     self.dsb_y_axis_max.setValue(current)
    # print('y_axis_max_change2',current)

    # def y_axis_min_change(self):

    #     self.current_minnY = self.dsb_y_axis_min.value() + self.minnY

    #     self.ax.set_ylim(
    #         self.dsb_y_axis_min.value(), self.dsb_y_axis_max.value())

    #     # print('self.current_minnY' ,self.current_minnY)
    #     # print('self.ui.dsb_y_axis_min.value()',self.ui.dsb_y_axis_min.value())
    #     # print('self.ui.dsb_y_axis_max.value()',self.ui.dsb_y_axis_max.value())

    #     with QtCore.QSignalBlocker(self.dsb_y_axis_min) as blocker:
    #         current = self.dsb_y_axis_min.value()

    #     with QtCore.QSignalBlocker(self.RdAaB_min) as blocker:
    #         self.RdAaB_min.setValue(current)

    #     self.rect4.remove()
    #     self.rect4 = patches.Rectangle((self.minnX, self.dsb_y_axis_min.value()),  self.maxxX+10, (self.RdAaB_limite.value(
    #     )-self.dsb_y_axis_min.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
    #     self.ax.add_patch(self.rect4)
    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def y_axis_min_change2(self):
    #     current = self.RdAaB_min.value()
    #     self.dsb_y_axis_min.setValue(current)
    #     # print('change2',current)
    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    def x_axis_max_change(self):
        self.ax.set_xlim(
            self.dsb_x_axis_min.value(), self.dsb_x_axis_max.value())
        # self.myFigTop.draw_idle()
        # self.canvas.draw_idle()
        self.canvas.draw_idle()

    def x_axis_min_change(self):
        self.ax.set_xlim(
            self.dsb_x_axis_min.value(), self.dsb_x_axis_max.value())
        # self.myFigTop.draw_idle()
        # self.canvas.draw_idle()

    # def x_pos_arrow_top_change(self):
    #     if not hasattr(self, "top_arrow") or self.top_arrow is None:
    #         return

    #     self.top_arrow.remove()
    #     self.top_arrow = self.ax.annotate(
    #         self.led_flecha_arriba.text(),
    #         xy=(self.dsb_x_pos_arrow_top.value(),
    #             self.dsb_y_pos_arrow_top.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_top.value(),
    #                 self.dsb_length_arrow_top.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_top_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    def x_pos_arrow_bottom_change(self):
        if not self.bottom_arrow or not self.bottom_arrow.figure:
            return

        self.bottom_arrow.remove()
        self.bottom_arrow = self.ax.annotate(
            self.mw.led_flecha_abajo.text(),
            xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                self.mw.dsb_y_pos_arrow_bottom.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_length_arrow_bottom.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_bottom_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()


# def x_pos_arrow_bottom_change(self):
    #     if not self.bottom_arrow:
    #         return

    #     self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.mw.led_flecha_abajo.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #             self.mw.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #                 self.mw.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def x_pos_arrow_top_change(self):

    #     self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(self.led_flecha_arriba.text(),
    #                                                       xy=(self.dsb_x_pos_arrow_top.value(), self.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
    #                                                       xytext=(self.dsb_x_pos_arrow_top.value(), self.dsb_length_arrow_top.value()), textcoords='axes fraction',
    #                                                       fontsize=self.spb_size_top_arrow_text.value(),
    #                                                       arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def x_pos_arrow_bottom_change(self):

    #     self.bottom_arrow.remove()

    #     self.bottom_arrow = self.ax.annotate(self.led_flecha_abajo.text(),
    #                                                          xy=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
    #                                                          xytext=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
    #                                                          fontsize=self.spb_size_bottom_arrow_text.value(),
    #                                                          arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def y_pos_arrow_top_change(self):

    #     self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(self.led_flecha_arriba.text(),
    #                                                       xy=(self.dsb_x_pos_arrow_top.value(), self.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
    #                                                       xytext=(self.dsb_x_pos_arrow_top.value(), self.dsb_length_arrow_top.value()), textcoords='axes fraction',
    #                                                       fontsize=self.spb_size_top_arrow_text.value(),
    #                                                       arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     len_line = round(self.dsb_y_pos_arrow_top.value() -
    #                      self.dsb_length_arrow_top.value(), 2)
    #     self.led_arrow_size_top.setText(str(len_line))

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def x_pos_arrow_bottom_change(self):
    #     if not hasattr(self, "bottom_arrow") or self.bottom_arrow is None:
    #         return

    #     self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.led_flecha_abajo.text(),
    #         xy=(self.dsb_x_pos_arrow_bottom.value(),
    #             self.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_bottom.value(),
    #                 self.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def y_pos_arrow_top_change(self):
    #     if not hasattr(self, "top_arrow") or self.top_arrow is None:
    #         return

    #     self.top_arrow.remove()
    #     self.top_arrow = self.ax.annotate(
    #         self.led_flecha_arriba.text(),
    #         xy=(self.dsb_x_pos_arrow_top.value(),
    #             self.dsb_y_pos_arrow_top.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_top.value(),
    #                 self.dsb_length_arrow_top.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_top_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def y_pos_arrow_top_change(self):
    #     if not self.top_arrow:
    #         return

    #     self.top_arrow.remove()
    #     self.top_arrow = self.ax.annotate(
    #         self.mw.led_flecha_arriba.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_top.value(),
    #             self.mw.dsb_y_pos_arrow_top.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_top.value(),
    #                 self.mw.dsb_length_arrow_top.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_top_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def y_pos_arrow_bottom_change(self):

    #     self.bottom_arrow.remove()

    #     self.bottom_arrow = self.ax.annotate(self.led_flecha_abajo.text(),
    #                                                          xy=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_y_pos_arrow_bottom.value()), xycoords='axes fraction',
    #                                                          xytext=(self.dsb_x_pos_arrow_bottom.value(), self.dsb_length_arrow_bottom.value()), textcoords='axes fraction',
    #                                                          fontsize=self.spb_size_bottom_arrow_text.value(),
    #                                                          arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     len_line = round(self.dsb_y_pos_arrow_bottom.value(
    #     )-self.dsb_length_arrow_bottom.value(), 2)
    #     self.led_arrow_size_bottom.setText(str(len_line))

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def x_text_arrow_change(self):
    #     if self.top_arrow:
    #         self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(
    #         self.mw.led_flecha_arriba.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_top.value(),
    #             self.mw.dsb_y_pos_arrow_top.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_top.value(),
    #                 self.mw.dsb_length_arrow_top.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_top_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    def x_text_arrow_change(self):
        if not self.top_arrow or not self.top_arrow.figure:
            return

        self.top_arrow.remove()
        self.top_arrow = self.ax.annotate(
            self.mw.led_flecha_arriba.text(),
            xy=(self.mw.dsb_x_pos_arrow_top.value(),
                self.mw.dsb_y_pos_arrow_top.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_length_arrow_top.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_top_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    def x_text_arrow_change_abajo(self):
        if not self.bottom_arrow or not self.bottom_arrow.figure:
            return

        self.bottom_arrow.remove()
        self.bottom_arrow = self.ax.annotate(
            self.mw.led_flecha_abajo.text(),
            xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                self.mw.dsb_y_pos_arrow_bottom.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_length_arrow_bottom.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_bottom_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    # def x_text_arrow_change_abajo(self):
    #     if self.bottom_arrow:
    #         self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.mw.led_flecha_abajo.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #             self.mw.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #                 self.mw.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    def x_pos_arrow_top_change(self):
        if not self.top_arrow or not self.top_arrow.figure:
            return

        self.top_arrow.remove()
        self.top_arrow = self.ax.annotate(
            self.mw.led_flecha_arriba.text(),
            xy=(self.mw.dsb_x_pos_arrow_top.value(),
                self.mw.dsb_y_pos_arrow_top.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_length_arrow_top.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_top_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    # def x_text_arrow_change_abajo(self):

    #     if not hasattr(self, "top_arrow") or self.top_arrow is None:
    #         return

    #     self.bottom_arrow.remove()

    #     self.bottom_arrow = self.ax.annotate(
    #         self.led_flecha_abajo.text(),
    #         xy=(self.dsb_x_pos_arrow_bottom.value(),
    #             self.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_bottom.value(),
    #                 self.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     self.canvas.draw()

    def y_pos_arrow_top_change(self):
        if not self.top_arrow or not self.top_arrow.figure:
            return

        self.top_arrow.remove()
        self.top_arrow = self.ax.annotate(
            self.mw.led_flecha_arriba.text(),
            xy=(self.mw.dsb_x_pos_arrow_top.value(),
                self.mw.dsb_y_pos_arrow_top.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_top.value(),
                    self.mw.dsb_length_arrow_top.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_top_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    def y_pos_arrow_bottom_change(self):
        if not self.bottom_arrow or not self.bottom_arrow.figure:
            return

        self.bottom_arrow.remove()
        self.bottom_arrow = self.ax.annotate(
            self.mw.led_flecha_abajo.text(),
            xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
                self.mw.dsb_y_pos_arrow_bottom.value()),
            xycoords='axes fraction',
            xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
                    self.mw.dsb_length_arrow_bottom.value()),
            textcoords='axes fraction',
            fontsize=self.mw.spb_size_bottom_arrow_text.value(),
            arrowprops=dict(facecolor='black', shrink=0.05),
            horizontalalignment='left',
            verticalalignment='top'
        )
        self.canvas.draw()

    # def y_pos_arrow_bottom_change(self):
    #     if not self.bottom_arrow:
    #         return

    #     self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.mw.led_flecha_abajo.text(),
    #         xy=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #             self.mw.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.mw.dsb_x_pos_arrow_bottom.value(),
    #                 self.mw.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.mw.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def y_pos_arrow_bottom_change(self):
    #     if not hasattr(self, "bottom_arrow") or self.bottom_arrow is None:
    #         return

    #     self.bottom_arrow.remove()
    #     self.bottom_arrow = self.ax.annotate(
    #         self.led_flecha_abajo.text(),
    #         xy=(self.dsb_x_pos_arrow_bottom.value(),
    #             self.dsb_y_pos_arrow_bottom.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_bottom.value(),
    #                 self.dsb_length_arrow_bottom.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_bottom_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def x_text_arrow_change(self):
    #     if not hasattr(self, "top_arrow") or self.top_arrow is None:
    #         return  # or optionally call arrow_top_visibility() to create it

    #     self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(
    #         self.led_flecha_arriba.text(),
    #         xy=(self.dsb_x_pos_arrow_top.value(),
    #             self.dsb_y_pos_arrow_top.value()),
    #         xycoords='axes fraction',
    #         xytext=(self.dsb_x_pos_arrow_top.value(),
    #                 self.dsb_length_arrow_top.value()),
    #         textcoords='axes fraction',
    #         fontsize=self.spb_size_top_arrow_text.value(),
    #         arrowprops=dict(facecolor='black', shrink=0.05),
    #         horizontalalignment='left',
    #         verticalalignment='top'
    #     )
    #     self.canvas.draw()

    # def x_text_arrow_change(self):

    #     self.top_arrow.remove()

    #     self.top_arrow = self.ax.annotate(self.led_flecha_arriba.text(),
    #                                                       xy=(self.dsb_x_pos_arrow_top.value(), self.dsb_y_pos_arrow_top.value()), xycoords='axes fraction',
    #                                                       xytext=(self.dsb_x_pos_arrow_top.value(), self.dsb_length_arrow_top.value()), textcoords='axes fraction',
    #                                                       fontsize=self.spb_size_top_arrow_text.value(),
    #                                                       arrowprops=dict(
    #         facecolor='black', shrink=0.05),
    #         horizontalalignment='left', verticalalignment='top')

    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def main_reset_x_axis(self):
    #     self.axs.set_xlim(self.minnX, self.maxxX)
    #     self.dsb_x_axis_max.setValue(self.maxxX)
    #     self.dsb_x_axis_min.setValue(self.minnX)
    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    # def main_reset_y_axis(self):
    #     # print("boo")
    #     self.ax.set_ylim(self.minnY, self.maxxY)
    #     self.dsb_y_axis_max.setValue(self.maxxY)
    #     self.dsb_y_axis_min.setValue(self.minnY)
    #     # self.myFigTop.draw()
    #     self.canvas.draw()

    def rDa_arriba_visibility(self):
        if self.tgl_arriba_rDa.isChecked():
            self.RdAa_max.setEnabled(True)
            self.RdAa_limite.setEnabled(True)
            self.RdAa_min.setEnabled(True)
            self.btn_reset_arriba.setEnabled(True)
            self.rect = patches.Rectangle((self.minnX, self.dsb_y_axis_max.value()),  self.maxxX+10, -1*(
                self.dsb_y_axis_max.value() - self.RdAa_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
            self.boundary_line = self.ax.axhline(
                y=self.RdAa_limite.value(), color='r', linestyle='-')
            self.rect2 = patches.Rectangle((self.minnX, self.RdAa_limite.value()), self.maxxX+10, self.RdAa_min.value(
            ) - self.RdAa_limite.value(), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
            self.ax.add_patch(self.rect)
            self.ax.add_patch(self.rect2)
            self.myFigTop.draw()
            # self.canvas.draw()
        else:
            self.RdAa_max.setEnabled(False)
            self.RdAa_limite.setEnabled(False)
            self.RdAa_min.setEnabled(False)
            self.btn_reset_arriba.setEnabled(False)
            self.rect.remove()
            self.boundary_line.remove()
            self.rect2.remove()
            self.myFigTop.draw()
            # self.canvas.draw()

    def rDa_abajo_visibility(self):
        if self.tgl_abajo_rDa.isChecked():
            self.RdAaB_max.setEnabled(True)
            self.RdAaB_limite.setEnabled(True)
            self.RdAaB_min.setEnabled(True)
            self.btn_reset_abajo.setEnabled(True)
            self.rect3 = patches.Rectangle((self.minnX, self.RdAaB_max.value()),  self.maxxX+10, (self.RdAaB_limite.value(
            )-self.RdAaB_max.value()), linewidth=1, edgecolor='#ffe060', facecolor='#ffe060', alpha=0.5)
            self.boundary_line_lower = self.myFigTop.axes.axhline(
                y=self.RdAaB_limite.value(), color='r', linestyle='-')
            self.rect4 = patches.Rectangle((self.minnX, self.dsb_y_axis_min.value()),  self.maxxX+10, -1*(
                self.dsb_y_axis_min.value() - self.RdAaB_limite.value()), linewidth=1, edgecolor='#ffa836', facecolor='#ffa836', alpha=0.5)
            self.ax.add_patch(self.rect3)
            self.ax.add_patch(self.rect4)
            self.myFigTop.draw()
            # self.canvas.draw()

        else:
            self.RdAaB_max.setEnabled(False)
            self.RdAaB_limite.setEnabled(False)
            self.RdAaB_min.setEnabled(False)
            self.btn_reset_abajo.setEnabled(False)
            self.rect3.remove()
            self.boundary_line_lower.remove()
            self.rect4.remove()
            self.myFigTop.draw()
            # self.canvas.draw()

# def update_upper_range(self, minnX, maxxX, y_max, limite, minimo):
#     # Remove existing patches and boundary line if they exist
#     if hasattr(self, "rect"):
#         self.rect.remove()
#     if hasattr(self, "rect2"):
#         self.rect2.remove()
#     if hasattr(self, "boundary_line"):
#         self.boundary_line.remove()

#     # Add updated boundary line and shaded rectangles
#     self.boundary_line = self.ax.axhline(
#         y=limite, color='r', linestyle='-')

#     self.rect = patches.Rectangle(
#         (minnX, y_max),
#         maxxX + 10,
#         -1 * (y_max - limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5
#     )

#     self.rect2 = patches.Rectangle(
#         (minnX, limite),
#         maxxX + 10,
#         minimo - limite,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.rect)
#     self.ax.add_patch(self.rect2)
#     self.canvas.draw()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     # Remove previous patches if they exist
#     for attr in ['rect', 'rect2', 'boundary_line']:
#         if hasattr(self, attr):
#             try:
#                 getattr(self, attr).remove()
#             except Exception:
#                 pass

#     # Add new horizontal boundary line
#     self.boundary_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-')

#     # Create new rectangles for upper and lower shaded areas
#     self.rect = patches.Rectangle(
#         (minnX, y_max),
#         maxxX + 10,
#         -1 * (y_max - rdaa_limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5
#     )

#     self.rect2 = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX + 10,
#         rdaa_min - rdaa_limite,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.rect)
#     self.ax.add_patch(self.rect2)
#     self.canvas.draw()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     # Remove old patches if they exist
#     print(
#         f"🔁 update_upper_range called with: y_max={y_max}, limite={rdaa_limite}, min={rdaa_min}")
#     for patch_name in ["upper_patch", "middle_patch", "upper_line"]:
#         if hasattr(self, patch_name):
#             patch = getattr(self, patch_name)
#             try:
#                 patch.remove()
#             except Exception:
#                 pass
#             delattr(self, patch_name)

#     # Redraw the horizontal boundary line
#     self.upper_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-')
#     self.upper_patch = patches.Rectangle(
#         (minnX, y_max),
#         maxxX + 10,
#         -1 * (y_max - rdaa_limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5
#     )
#     self.middle_patch = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX + 10,
#         rdaa_min - rdaa_limite,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.upper_patch)
#     self.ax.add_patch(self.middle_patch)
#     self.canvas.draw_idle()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     print(
#         f"🔁 update_upper_range called with: y_max={y_max}, limite={rdaa_limite}, min={rdaa_min}")

#     for patch_name in ["upper_patch", "middle_patch", "upper_line"]:
#         if hasattr(self, patch_name):
#             patch = getattr(self, patch_name)
#             try:
#                 patch.remove()
#             except Exception:
#                 pass
#             delattr(self, patch_name)

#     self.upper_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-', zorder=1)

#     self.upper_patch = patches.Rectangle(
#         (minnX, y_max),
#         maxxX + 10,
#         -1 * (y_max - rdaa_limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5,
#         zorder=0
#     )

#     self.middle_patch = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX + 10,
#         rdaa_min - rdaa_limite,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5,
#         zorder=0
#     )

#     print(
#         f"Before adding: {len(self.ax.patches)} patches, {len(self.ax.lines)} lines")

#     self.ax.add_patch(self.upper_patch)
#     self.ax.add_patch(self.middle_patch)
#     print(
#         f"After adding: {len(self.ax.patches)} patches, {len(self.ax.lines)} lines")
#     self.canvas.draw_idle()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     print(
#         f"🔁 update_upper_range called with: y_max={y_max}, limite={rdaa_limite}, min={rdaa_min}")
#     print(
#         f"Before adding: {len(self.ax.patches)} patches, {len(self.ax.lines)} lines")

#     # ✅ Remove all previously drawn patches (shaded areas)
#     # self.ax.patches.clear()
#     for patch in list(self.ax.patches):
#         patch.remove()

#     # ✅ Remove previously drawn horizontal boundary lines (only tagged ones)
#     self.ax.lines = [
#         line for line in self.ax.lines
#         if not getattr(line, "_is_boundary_line", False)
#     ]

#     # ✅ Add new horizontal line and tag it for future cleanup
#     self.upper_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-', zorder=1)
#     self.upper_line._is_boundary_line = True

#     # ✅ Add shaded areas (patches)
#     self.upper_patch = patches.Rectangle(
#         (minnX, y_max),
#         maxxX + 10,
#         -1 * (y_max - rdaa_limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5
#     )
#     self.middle_patch = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX + 10,
#         rdaa_min - rdaa_limite,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.upper_patch)
#     self.ax.add_patch(self.middle_patch)

#     print(
#         f"After adding: {len(self.ax.patches)} patches, {len(self.ax.lines)} lines")
#     self.canvas.draw_idle()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     print(
#         f"🔁 update_upper_range called with: y_max={y_max}, limite={rdaa_limite}, min={rdaa_min}")

#     # 🧼 Remove only previously added overlays
#     self.ax.patches[:] = [
#         p for p in self.ax.patches if not getattr(p, "_is_overlay", False)]
#     self.ax.lines[:] = [
#         l for l in self.ax.lines if not getattr(l, "_is_overlay", False)]

#     # 🔴 Add red horizontal line (upper limit)
#     limit_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-', zorder=2)
#     limit_line._is_overlay = True

#     # 🟧 Orange rectangle: upper bound to y_max
#     upper_patch = patches.Rectangle(
#         (minnX, rdaa_limite), maxxX + 10, y_max - rdaa_limite,
#         linewidth=0, facecolor='#ffa836', alpha=0.5, zorder=1
#     )
#     upper_patch._is_overlay = True

#     # 🟨 Yellow rectangle: from min to upper limit
#     middle_patch = patches.Rectangle(
#         (minnX, rdaa_min), maxxX + 10, rdaa_limite - rdaa_min,
#         linewidth=0, facecolor='#ffe060', alpha=0.5, zorder=1
#     )
#     middle_patch._is_overlay = True

#     self.ax.add_patch(upper_patch)
#     self.ax.add_patch(middle_patch)

#     self.canvas.draw_idle()

# def update_upper_range(self, minnX, maxxX, y_max, rdaa_limite, rdaa_min):
#     print(
#         f"🔁 update_upper_range called with: y_max={y_max}, limite={rdaa_limite}, min={rdaa_min}")

#     # Remove previously tagged overlays
#     for patch in list(self.ax.patches):
#         if getattr(patch, "_is_overlay", False):
#             patch.remove()

#     for line in list(self.ax.lines):
#         if getattr(line, "_is_overlay", False):
#             line.remove()

#     # Red limit line
#     limit_line = self.ax.axhline(
#         y=rdaa_limite, color='r', linestyle='-', linewidth=1.5, zorder=10
#     )
#     limit_line._is_overlay = True

#     # Orange upper patch
#     upper_patch = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX - minnX,
#         y_max - rdaa_limite,
#         linewidth=0,
#         facecolor='#ffa836',
#         alpha=0.5,
#         zorder=5
#     )
#     upper_patch._is_overlay = True

#     # Yellow middle patch
#     middle_patch = patches.Rectangle(
#         (minnX, rdaa_min),
#         maxxX - minnX,
#         rdaa_limite - rdaa_min,
#         linewidth=0,
#         facecolor='#ffe060',
#         alpha=0.5,
#         zorder=5
#     )
#     middle_patch._is_overlay = True

#     self.ax.add_patch(upper_patch)
#     self.ax.add_patch(middle_patch)

#     self.canvas.draw_idle()

# def update_upper_limit(self, minnX, maxxX, y_max, limit, min_val):
#     print("METHOD: update_upper_limit")
#     return
#     # Remove previous overlays if they exist
#     for attr in ["red_line", "orange_patch", "yellow_patch"]:
#         obj = getattr(self, attr, None)
#         if obj:
#             try:
#                 obj.remove()
#             except Exception:
#                 pass
#             setattr(self, attr, None)

#     # Add red horizontal limit line
#     self.red_line = self.ax.axhline(
#         y=limit, color='r', linestyle='-', linewidth=2, zorder=10
#     )

#     # Add orange patch (above limit)
#     self.orange_patch = patches.Rectangle(
#         (minnX, y_max),
#         width=maxxX - minnX,
#         height=limit - y_max,
#         linewidth=0,
#         facecolor='#ffa836',
#         alpha=0.5,
#         zorder=5
#     )
#     self.ax.add_patch(self.orange_patch)

#     # Add yellow patch (between limit and min)
#     self.yellow_patch = patches.Rectangle(
#         (minnX, limit),
#         width=maxxX - minnX,
#         height=min_val - limit,
#         linewidth=0,
#         facecolor='#ffe060',
#         alpha=0.5,
#         zorder=4
#     )
#     self.ax.add_patch(self.yellow_patch)

#     self.canvas.draw_idle()

# def update_upper_min(self, minnX, maxxX, y_axis_max, rdaa_limite, rdaa_min):
#     print("METHOD: update_upper_min")
#     return
#     # Remove existing rect2 if it exists
#     if hasattr(self, 'rect2'):
#         try:
#             self.rect2.remove()
#         except Exception:
#             pass

#     # Create and store new rect2
#     height = -1 * (rdaa_limite - rdaa_min)
#     self.rect2 = patches.Rectangle(
#         (minnX, rdaa_limite),
#         maxxX + 10,
#         height,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.rect2)
#     self.canvas.draw()

# def update_upper_max(self, minnX, maxxX, rdaaB_limite, rdaaB_max):
#     print("METHOD: update_upper_max")
#     return
#     # Remove existing rect3 if it exists
#     if hasattr(self, 'rect3'):
#         try:
#             self.rect3.remove()
#         except Exception:
#             pass

#     # Create and store new rect3
#     height = rdaaB_max - rdaaB_limite
#     self.rect3 = patches.Rectangle(
#         (minnX, rdaaB_limite),
#         maxxX + 10,
#         height,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.rect3)
#     self.canvas.draw()

# def update_lower_limit(self, minnX, maxxX, rdaab_max, rdaab_limite, y_axis_min):
#     print("METHOD: update_lower_limit")
#     return
#     # Remove existing patches
#     for attr in ['rect3', 'rect4', 'boundary_line_lower']:
#         if hasattr(self, attr):
#             try:
#                 getattr(self, attr).remove()
#             except Exception:
#                 pass

#     # Add new boundary line and shaded ranges
#     self.boundary_line_lower = self.ax.axhline(
#         y=rdaab_limite, color='r', linestyle='-')

#     self.rect3 = patches.Rectangle(
#         (minnX, rdaab_max),
#         maxxX + 10,
#         rdaab_limite - rdaab_max,
#         linewidth=1,
#         edgecolor='#ffe060',
#         facecolor='#ffe060',
#         alpha=0.5
#     )

#     self.rect4 = patches.Rectangle(
#         (minnX, y_axis_min),
#         maxxX + 10,
#         -1 * (y_axis_min - rdaab_limite),
#         linewidth=1,
#         edgecolor='#ffa836',
#         facecolor='#ffa836',
#         alpha=0.5
#     )

#     self.ax.add_patch(self.rect3)
#     self.ax.add_patch(self.rect4)
#     self.canvas.draw()
