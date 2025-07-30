# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 20:53:21 2025

@author: Scott
"""
# reports/plotters/joint_range_plotter.py

from .base_plotter import BasePlotter
from .joint_range import _plot_joint_set  # reuse your existing logic


class JointRangePlotter(BasePlotter):
    key_prefix = "joint_range"

    def plot_single(self, hombro):
        return _plot_joint_set(
            self.mot_data,
            hombro.upper(),
            debug=self.debug,
            summary=self.summary_data
        )

