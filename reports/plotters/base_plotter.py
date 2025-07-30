# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 20:52:45 2025

@author: Scott
"""
# reports/plotters/base_plotter.py

from abc import ABC, abstractmethod
from io import BytesIO
import matplotlib.pyplot as plt
from reports.plotters.plot_utils import set_global_plot_style


class BasePlotter(ABC):
    def __init__(self, mot_data, hombro="ambos",  debug=False, summary_data=None):
        set_global_plot_style()
        self.mot_data = mot_data
        self.hombro = hombro.lower()
        self.debug = debug
        self.summary_data = summary_data or {}

    @abstractmethod
    def plot_single(self, hombro: str):
        pass

    def plot(self):
        result = {}
        if self.hombro in ("hi", "hd"):
            result[f"{self.key_prefix}_{self.hombro}"] = self.plot_single(
                self.hombro)
        elif self.hombro == "ambos":
            for side in ("hi", "hd"):
                result[f"{self.key_prefix}_{side}"] = self.plot_single(side)
        else:
            raise ValueError(f"Unsupported hombro: {self.hombro}")
        return result

    def fig_to_buf(self, fig):
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
        buf.seek(0)
        plt.close(fig)
        return buf
