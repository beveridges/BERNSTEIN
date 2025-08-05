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
)

from reports.plotters.joint_range_plotter import JointRangePlotter
from reports.plotters.tiempo_de_permanencia_plotter import TiempoPermanenciaPlotter
from reports.plotters.radar_plotter import RadarPlotter
from reports.plotters.angle_velocity_plotter import AngleVelocityPlotter
from reports.plotters.angle_acceleration_plotter import AngleAccelerationPlotter

from reports.doc_report_writer import replace_placeholders
from utilities.path_utils import base_path

TEMPLATE_PATH = base_path('reports/templates', "informe_plantilla_modified.docx")


class ReportGenerator:

    @staticmethod
    def report_progress(progress_callback, percent):
        if progress_callback:
            progress_callback(percent)

    @staticmethod
    def generate(paciente_id, output_path, prueba_contador_id,
                 include_both_shoulders=False, hombro_afectado=None, progress_callback=None):

        print(f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")
        ReportGenerator.report_progress(progress_callback, 5)

        # Step 1: Metadata
        meta = get_prueba_metadata(prueba_contador_id)
        replacements = build_report_replacements(meta)
        ReportGenerator.report_progress(progress_callback, 20)

        # Step 2: Extract .mot motion data
        mot_data = extract_mot_files_from_db(prueba_contador_id)
        if not mot_data:
            print("❌ No motion data found.")
            ReportGenerator.report_progress(progress_callback, 100)
            return
        ReportGenerator.report_progress(progress_callback, 35)

        # Step 3: Plot images
        image_map = {}
        image_map.update(TiempoPermanenciaPlotter(mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 45)

        image_map.update(AngleVelocityPlotter(mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 55)

        image_map.update(AngleAccelerationPlotter(mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 65)

        if include_both_shoulders:
            image_map.update(JointRangePlotter(mot_data, hombro="ambos").plot())
            image_map.update(RadarPlotter(mot_data, hombro="ambos").plot())
        elif hombro_afectado and "izquierdo" in hombro_afectado.lower():
            image_map.update(JointRangePlotter(mot_data, hombro="hi").plot())
            image_map.update(RadarPlotter(mot_data, hombro="hi").plot())
        elif hombro_afectado and "derecho" in hombro_afectado.lower():
            image_map.update(JointRangePlotter(mot_data, hombro="hd").plot())
            image_map.update(RadarPlotter(mot_data, hombro="hd").plot())
        ReportGenerator.report_progress(progress_callback, 80)

        # Step 4: Compute stats and inject into replacements
        stats_dict = ReportGenerator.compute_mot_statistics(mot_data)
        replacements.update(stats_dict)

        # Step 5: Write document
        replace_placeholders(TEMPLATE_PATH, output_path, replacements, image_map)
        ReportGenerator.report_progress(progress_callback, 95)

        # Step 6: Auto-open
        if os.path.exists(output_path):
            print(f"✅ Report generated: {output_path}")
            ReportGenerator.report_progress(progress_callback, 100)
            if sys.platform.startswith("darwin"):
                subprocess.call(("open", output_path))
            elif os.name == "nt":
                os.startfile(output_path)
            elif os.name == "posix":
                subprocess.call(("xdg-open", output_path))

    @staticmethod
    def compute_mot_statistics(mot_data):
        """
        Parses the .mot data and returns a flat dictionary of placeholders and computed stats.
        Output keys match the Word template placeholders (e.g., {{flex_max_p1_l}})
        """
        stats = {}

        for entry in mot_data:
            shoulder = entry["shoulder"].lower()  # 'hi' or 'hd'
            side = "l" if shoulder == "hi" else "d"
            motion = entry["motion_type"].lower()
            df: pd.DataFrame = entry["data"]

            # Expected .mot column format: time, [angle columns]
            if df.empty or 'time' not in df.columns:
                continue

            motion_cols = [col for col in df.columns if col != "time"]
            if not motion_cols:
                continue

            for col in motion_cols:
                y = df[col].dropna()
                if y.empty:
                    continue

                # Heuristic: detect set number from filename
                set_id = entry.get("file_path", "").strip()[-6:-5]  # second-to-last digit
                if not set_id.isdigit():
                    continue

                set_num = int(set_id)
                label = col.lower()  # e.g. 'arm_flex_l'

                if "flex" in label and "l" in label:
                    prefix = f"flex_p{set_num}_{side}"
                    stats[f"flex_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                    stats[f"ext_max_p{set_num}_{side}"] = f"{y.min():.1f}"
                    stats[f"rango_flex_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
                    stats[f"freq_flex_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
                    stats[f"tiem_flex_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

                elif "abd" in label and "l" in label:
                    stats[f"abd_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                    stats[f"adu_max_p{set_num}_{side}"] = f"{y.min():.1f}"
                    stats[f"rango_adu_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
                    stats[f"freq_abd_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
                    stats[f"tiem_abd_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

                elif "rot" in label and "l" in label:
                    stats[f"rot_ext_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                    stats[f"rot_int_max_p{set_num}_{side}"] = f"{y.min():.1f}"
                    stats[f"rango_rot_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
                    stats[f"freq_rot_ext_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
                    stats[f"tiem_rot_ext_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

        # Compute PROMEDIO values
        for base in ["flex", "ext", "abd", "adu", "rot_ext", "rot_int", "rango_flex", "rango_adu", "rango_rot", "freq_flex", "freq_abd", "freq_rot_ext", "tiem_flex", "tiem_abd", "tiem_rot_ext"]:
            for side in ["l", "d"]:
                matching = [float(v) for k, v in stats.items() if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
                if matching:
                    stats[f"{base}_promedio_{side}"] = f"{np.mean(matching):.1f}"

        return stats
