from io import BytesIO
import pandas as pd
import numpy as np
import os
import subprocess
import sys

from helpers.prueba_helpers import (
    get_prueba_metadata,
    extract_mot_files_from_db,
    build_report_replacements,
    plot_all_motions_per_shoulder
)

from reports.plotters.joint_range_plotter import JointRangePlotter
from reports.plotters.tiempo_de_permanencia_plotter import TiempoPermanenciaPlotter
from reports.plotters.radar_plotter import RadarPlotter
from reports.plotters.angle_velocity_plotter import AngleVelocityPlotter
from reports.plotters.angle_acceleration_plotter import AngleAccelerationPlotter

from reports.doc_report_writer import replace_placeholders
from utilities.path_utils import base_path

TEMPLATE_PATH = base_path('reports/templates', "informe_plantilla.docx")


class ReportGenerator:

    @staticmethod
    def generate(paciente_id, output_path, prueba_contador_id, include_both_shoulders=False, hombro_afectado=None, progress_callback=None):

        def (percent):
            if progress_callback:
                progress_callback(percent)

        print(
            f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")
        report_progress(5)

        # Step 1: Metadata
        meta = get_prueba_metadata(prueba_contador_id)
        replacements = build_report_replacements(meta)
        report_progress(20)

        # Step 2: Extract motion data
        mot_data = extract_mot_files_from_db(prueba_contador_id)
        if not mot_data:
            print("❌ No motion data found.")
            report_progress(100)
            return
        report_progress(35)

        # Step 3: Plot images
        image_map = {}

        # Always include tiempo permanencia, angle velocity/acceleration
        image_map.update(TiempoPermanenciaPlotter(
            mot_data, hombro="ambos").plot())
        report_progress(45)

        image_map.update(AngleVelocityPlotter(mot_data, hombro="ambos").plot())
        report_progress(55)

        image_map.update(AngleAccelerationPlotter(
            mot_data, hombro="ambos").plot())
        report_progress(65)

        if include_both_shoulders:
            image_map.update(JointRangePlotter(
                mot_data, hombro="ambos").plot())
            image_map.update(RadarPlotter(mot_data, hombro="ambos").plot())
            report_progress(80)

        elif hombro_afectado and "izquierdo" in hombro_afectado.lower():
            image_map.update(JointRangePlotter(mot_data, hombro="hi").plot())
            image_map.update(RadarPlotter(mot_data, hombro="hi").plot())
            report_progress(80)

        elif hombro_afectado and "derecho" in hombro_afectado.lower():
            image_map.update(JointRangePlotter(mot_data, hombro="hd").plot())
            image_map.update(RadarPlotter(mot_data, hombro="hd").plot())
            report_progress(80)

        print("🖼️ Final image keys:", list(image_map.keys()))

        # Step 4: Build document
        replace_placeholders(TEMPLATE_PATH, output_path,
                             replacements, image_map)
        report_progress(95)

        # Step 5: Auto-open
        if os.path.exists(output_path):
            print(f"✅ Report generated: {output_path}")
            report_progress(100)
            if sys.platform.startswith("darwin"):
                subprocess.call(("open", output_path))
            elif os.name == "nt":
                os.startfile(output_path)
            elif os.name == "posix":
                subprocess.call(("xdg-open", output_path))

    def compute_motion_statistics(mot_data):
        """
        Compute max, min, mean, std for each motion type and shoulder.
        Returns a flat dictionary of strings keyed by: {shoulder}_{motion}_{stat}
        """
        stats = {}

        for entry in mot_data:
            shoulder = entry["shoulder"].lower()
            motion = entry["motion_type"].lower()
            df: pd.DataFrame = entry["data"]

            if "time" not in df.columns:
                continue

            # Remove 'time' column, work only on motion columns
            motion_cols = [col for col in df.columns if col != "time"]
            if not motion_cols:
                continue

            for col in motion_cols:
                data = df[col].dropna()
                key_prefix = f"{shoulder}_{motion}_{col}"

                stats[f"{key_prefix}_max"] = f"{data.max():.2f}"
                stats[f"{key_prefix}_min"] = f"{data.min():.2f}"
                stats[f"{key_prefix}_mean"] = f"{data.mean():.2f}"
                stats[f"{key_prefix}_std"] = f"{data.std():.2f}"

        return stats


# @staticmethod
    # def generate(paciente_id, output_path, prueba_contador_id, include_both_shoulders=False, hombro_afectado=None, progress_callback=None):

    #     print(
    #         f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")

    #     # Step 1: Metadata
    #     meta = get_prueba_metadata(prueba_contador_id)
    #     replacements = build_report_replacements(meta)

    #     # Step 2: Extract motion data
    #     mot_data = extract_mot_files_from_db(prueba_contador_id)
    #     if not mot_data:
    #         print("❌ No motion data found.")
    #         return

    #     # Step 3: Plot images
    #     image_map = {}

    #     # Always include tiempo permanencia, angle velocity/acceleration
    #     image_map.update(TiempoPermanenciaPlotter(
    #         mot_data, hombro="ambos").plot())
    #     image_map.update(AngleVelocityPlotter(mot_data, hombro="ambos").plot())
    #     image_map.update(AngleAccelerationPlotter(
    #         mot_data, hombro="ambos").plot())

    #     if include_both_shoulders:
    #         image_map.update(JointRangePlotter(
    #             mot_data, hombro="ambos").plot())
    #         image_map.update(RadarPlotter(mot_data, hombro="ambos").plot())

    #     elif hombro_afectado and "izquierdo" in hombro_afectado.lower():
    #         image_map.update(JointRangePlotter(mot_data, hombro="hi").plot())
    #         image_map.update(RadarPlotter(mot_data, hombro="hi").plot())

    #     elif hombro_afectado and "derecho" in hombro_afectado.lower():
    #         image_map.update(JointRangePlotter(mot_data, hombro="hd").plot())
    #         image_map.update(RadarPlotter(mot_data, hombro="hd").plot())

    #     print("🖼️ Final image keys:", list(image_map.keys()))

    #     # Step 4: Build document
    #     replace_placeholders(TEMPLATE_PATH, output_path,
    #                          replacements, image_map)

    #     # Step 5: Auto-open
    #     if os.path.exists(output_path):
    #         print(f"✅ Report generated: {output_path}")
    #         if sys.platform.startswith("darwin"):
    #             subprocess.call(("open", output_path))
    #         elif os.name == "nt":
    #             os.startfile(output_path)
    #         elif os.name == "posix":
    #             subprocess.call(("xdg-open", output_path))


# # /reports/generate_report.py

# from io import BytesIO
# import os
# import subprocess
# import sys


# # -- CUSTOM ---------------------
# from helpers.prueba_helpers import (
#     get_prueba_metadata,
#     extract_mot_files_from_db,
#     build_report_replacements,
#     plot_all_motions_per_shoulder
# )
# # from reports.plotters.plot_angle_acceleration_grid import plot_angle_acceleration_grid
# # from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid
# # from reports.plotters.plot_radar_sets import plot_radar_sets_from_mot_data
# # from reports.plotters.plot_tiempo_de_perm import plot_tiempo_de_permanencia_grid
# from reports.doc_report_writer import replace_placeholders
# from utilities.path_utils import base_path


# TEMPLATE_PATH = base_path('reports/templates', "informe_plantilla.docx")


# class ReportGenerator:
#     pass

#     @staticmethod
#     def generate(paciente_id, output_path, prueba_contador_id, include_both_shoulders=False, hombro_afectado=None):
#         print(
#             f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")

#         # Step 1: Metadata and replacements
#         meta = get_prueba_metadata(prueba_contador_id)
#         replacements = build_report_replacements(meta)

#         # Step 2: Extract .mot data
#         mot_data = extract_mot_files_from_db(prueba_contador_id)

#         # Step 3: Core plots
#         image_map = {
#             "tiempo_permanencia": plot_tiempo_de_permanencia_grid(mot_data),
#             "angle_velocity": plot_angle_velocity_grid(mot_data),
#             "angle_acceleration": plot_angle_acceleration_grid(mot_data),
#             # Will conditionally fill the next 4 keys below
#             "joint_range_hi": BytesIO(),
#             "joint_range_hd": BytesIO(),
#             "radar_plot_hi": BytesIO(),
#             "radar_plot_hd": BytesIO(),
#         }

#         if include_both_shoulders:
#             buf_hi = BytesIO()
#             buf_hd = BytesIO()
#             plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
#             plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")
#             image_map.update({
#                 "joint_range_hi": buf_hi,
#                 "joint_range_hd": buf_hd,
#                 "radar_plot_hi": plot_radar_sets_from_mot_data(mot_data, "HI"),
#                 "radar_plot_hd": plot_radar_sets_from_mot_data(mot_data, "HD"),
#             })
#         else:
#             if hombro_afectado and hombro_afectado.lower() == "hombro izquierdo":
#                 buf_hi = BytesIO()
#                 plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
#                 image_map["joint_range_hi"] = buf_hi
#                 image_map["radar_plot_hi"] = plot_radar_sets_from_mot_data(
#                     mot_data, "HI")

#             elif hombro_afectado and hombro_afectado.lower() == "hombro derecho":
#                 buf_hd = BytesIO()
#                 plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")
#                 image_map["joint_range_hd"] = buf_hd
#                 image_map["radar_plot_hd"] = plot_radar_sets_from_mot_data(
#                     mot_data, "HD")

#         # Step 4: Generate Word document
#         replace_placeholders(TEMPLATE_PATH, output_path,
#                              replacements, image_map)

#         # Step 5: Auto-open the report if possible
#         if os.path.exists(output_path):
#             if sys.platform.startswith('darwin'):
#                 subprocess.call(('open', output_path))
#             elif os.name == 'nt':
#                 os.startfile(output_path)
#             elif os.name == 'posix':
#                 subprocess.call(('xdg-open', output_path))

#         print(f"✅ Report generated at: {output_path}")

#         # print(
#         #     f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")

#         # # Step 1: Metadata and replacements
#         # meta = get_prueba_metadata(prueba_contador_id)
#         # replacements = build_report_replacements(meta)

#         # # Step 2: Extract .mot data
#         # mot_data = extract_mot_files_from_db(prueba_contador_id)

#         # # Step 3: Create image buffers for each plot
#         # buf_hi = BytesIO()
#         # buf_hd = BytesIO()

#         # plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
#         # plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")

#         # image_map = {
#         #     "joint_range_hi": buf_hi,
#         #     "joint_range_hd": buf_hd,
#         #     "tiempo_permanencia": plot_tiempo_de_permanencia_grid(mot_data),
#         #     "radar_plot_hi": plot_radar_sets_from_mot_data(mot_data, "HI"),
#         #     "radar_plot_hd": plot_radar_sets_from_mot_data(mot_data, "HD"),
#         #     "angle_velocity": plot_angle_velocity_grid(mot_data),
#         #     "angle_acceleration": plot_angle_acceleration_grid(mot_data),
#         # }

#         # # Step 4: Call replace_placeholders with image map
#         # replace_placeholders(TEMPLATE_PATH, output_path,
#         #                      replacements, image_map)

#         # # Step 5: Open produced Word file
#         # # Auto-open the report
#         # if os.path.exists(output_path):
#         #     if sys.platform.startswith('darwin'):
#         #         subprocess.call(('open', output_path))
#         #     elif os.name == 'nt':
#         #         os.startfile(output_path)
#         #     elif os.name == 'posix':
#         #         subprocess.call(('xdg-open', output_path))

#         # print(f"✅ Report generated at: {output_path}")
