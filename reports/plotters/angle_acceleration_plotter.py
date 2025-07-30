# reports/plotters/angle_acceleration_plotter.py

from .base_plotter import BasePlotter
from .angle_acceleration import _plot_angle_acceleration_set


class AngleAccelerationPlotter(BasePlotter):
    key_prefix = "angle_acceleration"

    def plot_single(self, hombro):
        return _plot_angle_acceleration_set(
            self.mot_data,
            hombro.upper(),
            debug=self.debug,
            summary=self.summary_data
        )



# # -*- coding: utf-8 -*-
# """
# Created on Tue Jul  8 22:17:21 2025

# @author: Scott
# """

# from .base_plotter import BasePlotter
# from .angle_acceleration import _plot_angle_acceleration_set


# class AngleAccelerationPlotter(BasePlotter):
    # key_prefix = "angle_acceleration"

    # def plot_single(self, hombro):
        # return _plot_angle_acceleration_set(
            # self.mot_data,
            # hombro.upper(),
            # debug=self.debug,
            # summary=self.summary_data
        # )
