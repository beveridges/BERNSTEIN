# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 22:13:56 2025

@author: Scott
"""

# reports/plotters/angle_velocity_plotter.py

from .base_plotter import BasePlotter
from .angle_velocity import _plot_angle_velocity_set


class AngleVelocityPlotter(BasePlotter):
    key_prefix = "angle_velocity"

    def plot_single(self, hombro):
        return _plot_angle_velocity_set(
            self.mot_data,
            hombro.upper(),
            debug=self.debug,
            summary=self.summary_data
        )




# from .base_plotter import BasePlotter
# from .angle_velocity import _plot_angle_velocity_set


# class AngleVelocityPlotter(BasePlotter):
#     key_prefix = "angle_velocity"

#     def plot_single(self, hombro):
#         return _plot_angle_velocity_set(
#             self.mot_data,
#             hombro.upper(),
#             debug=self.debug,
#             summary=self.summary_data
#         )
