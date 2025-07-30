
from io import BytesIO
from reports.plotters.base_plotter import BasePlotter
# from reports.plotters.tiempo_de_permanencia import generate_tiempo_de_permanencia_images
from reports.plotters.tiempo_de_permanencia import _plot_tiempo_de_permanencia_set

import matplotlib.pyplot as plt


class TiempoPermanenciaPlotter(BasePlotter):
    def __init__(self, mot_data, hombro="ambos", debug=False):
        super().__init__(mot_data, hombro, debug)

    # def plot(self):
    #     print(
    #         f"🌀 Generating tiempo_de_permanencia plots for hombro={self.hombro}")
    #     return generate_tiempo_de_permanencia_images(self.mot_data, self.hombro)

    def plot(self):
        image_map = {}

        if self.hombro == "hi":
            fig = _plot_tiempo_de_permanencia_set(self.mot_data, hombro="hi")
            buf = BytesIO()
            fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
            buf.seek(0)
            image_map["tiempo_permanencia_hi"] = buf
            plt.close(fig)

        elif self.hombro == "hd":
            fig = _plot_tiempo_de_permanencia_set(self.mot_data, hombro="hd")
            buf = BytesIO()
            fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
            buf.seek(0)
            image_map["tiempo_permanencia_hd"] = buf
            plt.close(fig)

        elif self.hombro == "ambos":
            # Plot HI only
            fig_hi = _plot_tiempo_de_permanencia_set(
                self.mot_data, hombro="hi")
            buf_hi = BytesIO()
            fig_hi.savefig(buf_hi, format="png", dpi=300, bbox_inches="tight")
            buf_hi.seek(0)
            image_map["tiempo_permanencia_hi"] = buf_hi
            plt.show(buf_hi)
            # plt.close(fig_hi)

            # Plot HD only
            fig_hd = _plot_tiempo_de_permanencia_set(
                self.mot_data, hombro="hd")
            buf_hd = BytesIO()
            fig_hd.savefig(buf_hd, format="png", dpi=300, bbox_inches="tight")
            buf_hd.seek(0)
            image_map["tiempo_permanencia_hd"] = buf_hd
            plt.show(buf_hd)
            # plt.close(fig_hd)

        return image_map

    def plot_single(self, mot_data, hombro):
        raise NotImplementedError(
            "TiempoPermanenciaPlotter does not support plot_single directly.")


# # -*- coding: utf-8 -*-
# """
# Created on Tue Jul  8 20:53:49 2025

# @author: Scott
# """
# from reports.plotters.base_plotter import BasePlotter
# # from reports.generators.tiempo_de_permanencia import generate_tiempo_de_permanencia_images
# from reports.plotters.tiempo_de_permanencia import generate_tiempo_de_permanencia_images


# class TiempoPermanenciaPlotter(BasePlotter):
#     def __init__(self, mot_data, hombro="ambos", debug=False):
#         super().__init__(mot_data, hombro, debug)

#     def plot(self):
#         print(
#             f"🌀 Generating tiempo_de_permanencia plots for hombro={self.hombro}")
#         return generate_tiempo_de_permanencia_images(self.mot_data, self.hombro)


# # def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
# #     hombro = hombro.lower()
# #     image_map = {}

# #     if hombro == "hi":
# #         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
# #         buf = BytesIO()
# #         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
# #         buf.seek(0)
# #         plt.close(fig)
# #         image_map["tiempo_permanencia_hi"] = buf

# #     elif hombro == "hd":
# #         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
# #         buf = BytesIO()
# #         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
# #         buf.seek(0)
# #         plt.close(fig)
# #         image_map["tiempo_permanencia_hd"] = buf

# #     elif hombro == "ambos":
# #         # Generate HI image
# #         fig_hi = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
# #         buf_hi = BytesIO()
# #         fig_hi.savefig(buf_hi, format="png", dpi=300, bbox_inches="tight")
# #         buf_hi.seek(0)
# #         plt.close(fig_hi)
# #         image_map["tiempo_permanencia_hi"] = buf_hi

# #         # Generate HD image
# #         fig_hd = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
# #         buf_hd = BytesIO()
# #         fig_hd.savefig(buf_hd, format="png", dpi=300, bbox_inches="tight")
# #         buf_hd.seek(0)
# #         plt.close(fig_hd)
# #         image_map["tiempo_permanencia_hd"] = buf_hd

# #     else:
# #         raise ValueError(f"Unsupported hombro value: {hombro}")

# #     return image_map


# # def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
# #     image_map = {}

# #     plotter = TiempoPermanenciaPlotter(mot_data)

# #     if hombro.lower() in ("hi", "ambos"):
# #         buf_hi = BytesIO()
# #         fig_hi = plotter.plot_single("hi")
# #         plotter.save_fig_to_buf(fig_hi, buf_hi)
# #         image_map["tiempo_permanencia_hi"] = buf_hi

# #     if hombro.lower() in ("hd", "ambos"):
# #         buf_hd = BytesIO()
# #         fig_hd = plotter.plot_single("hd")
# #         plotter.save_fig_to_buf(fig_hd, buf_hd)
# #         image_map["tiempo_permanencia_hd"] = buf_hd

# #     return image_map
