# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 20:53:49 2025

@author: Scott
"""
# reports/plotters/tiempo_permanencia_plotter.py

from io import BytesIO
import matplotlib.pyplot as plt

# -- CUSTOM ---------------------
from .base_plotter import BasePlotter
from .tiempo_de_permanencia import _plot_tiempo_de_permanencia_set


class TiempoPermanenciaPlotter(BasePlotter):
    key_prefix = "tiempo_permanencia"

    def plot_single(self, hombro):
        # fig = _plot_tiempo_de_permanencia_set(self.mot_data, hombro)
        # return self.fig_to_buf(fig)
        return _plot_tiempo_de_permanencia_set(
            self.mot_data,
            hombro=hombro,
            debug=self.debug
        )


def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
    from io import BytesIO
    import matplotlib.pyplot as plt

    hombro = hombro.lower()
    image_map = {}

    if hombro in ["hi", "ambos"] and mot_data.get("hi"):
        fig_hi = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
        buf_hi = BytesIO()
        fig_hi.savefig(buf_hi, format="png", dpi=300, bbox_inches="tight")
        buf_hi.seek(0)
        plt.close(fig_hi)
        image_map["tiempo_permanencia_hi"] = buf_hi

    if hombro in ["hd", "ambos"] and mot_data.get("hd"):
        fig_hd = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
        buf_hd = BytesIO()
        fig_hd.savefig(buf_hd, format="png", dpi=300, bbox_inches="tight")
        buf_hd.seek(0)
        plt.close(fig_hd)
        image_map["tiempo_permanencia_hd"] = buf_hd

    return image_map


# def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
#     hombro = hombro.lower()
#     image_map = {}

#     if hombro == "hi":
#         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
#         buf = BytesIO()
#         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#         buf.seek(0)
#         plt.close(fig)
#         image_map["tiempo_permanencia_hi"] = buf

#     elif hombro == "hd":
#         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
#         buf = BytesIO()
#         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#         buf.seek(0)
#         plt.close(fig)
#         image_map["tiempo_permanencia_hd"] = buf

#     elif hombro == "ambos":
#         # Generate HI image
#         fig_hi = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
#         buf_hi = BytesIO()
#         fig_hi.savefig(buf_hi, format="png", dpi=300, bbox_inches="tight")
#         buf_hi.seek(0)
#         plt.close(fig_hi)
#         image_map["tiempo_permanencia_hi"] = buf_hi

#         # Generate HD image
#         fig_hd = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
#         buf_hd = BytesIO()
#         fig_hd.savefig(buf_hd, format="png", dpi=300, bbox_inches="tight")
#         buf_hd.seek(0)
#         plt.close(fig_hd)
#         image_map["tiempo_permanencia_hd"] = buf_hd

#     else:
#         raise ValueError(f"Unsupported hombro value: {hombro}")

#     return image_map


# def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
#     image_map = {}

#     plotter = TiempoPermanenciaPlotter(mot_data)

#     if hombro.lower() in ("hi", "ambos"):
#         buf_hi = BytesIO()
#         fig_hi = plotter.plot_single("hi")
#         plotter.save_fig_to_buf(fig_hi, buf_hi)
#         image_map["tiempo_permanencia_hi"] = buf_hi

#     if hombro.lower() in ("hd", "ambos"):
#         buf_hd = BytesIO()
#         fig_hd = plotter.plot_single("hd")
#         plotter.save_fig_to_buf(fig_hd, buf_hd)
#         image_map["tiempo_permanencia_hd"] = buf_hd

#     return image_map
