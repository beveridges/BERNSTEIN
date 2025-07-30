# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 21:52:00 2025

@author: Scott
"""

# reports/plotters/radar_plotter.py

from .base_plotter import BasePlotter
from .radar import _plot_radar_set


class RadarPlotter(BasePlotter):
    key_prefix = "radar_plot"

    def plot_single(self, hombro):
        return _plot_radar_set(
            self.mot_data,
            hombro.upper(),          
            debug=self.debug,
            summary=self.summary_data  # Optional for future use
        )

