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
from reports.plotters.radar_plotter import plot_sessions_radar_overlay
from reports.plotters.angle_velocity_plotter import AngleVelocityPlotter
from reports.plotters.angle_acceleration_plotter import AngleAccelerationPlotter

from reports.doc_report_writer import replace_placeholders
from utilities.path_utils import base_path

TEMPLATE_PATH = base_path('reports/templates', "informe_plantilla.docx")
TEMPLATE_SUMMARY_PATH = base_path(
    'reports/templates', "informe_plantilla_summary.docx")


class ReportGenerator:

    @staticmethod
    def compute_mot_statistics(mot_data):

        stats = {}

        for entry in mot_data:
            df = entry.get("data")
            set_num = entry.get("set")

            if df is None or df.empty or "time" not in df.columns or not isinstance(set_num, int):
                continue

            duration = float(df["time"].max()) if len(df["time"]) else 0.0
            denom = duration if duration > 0 else 1.0  # avoid div/0

            # Work whichever sides actually exist in this file
            for side, suf in (("l", "_l"), ("r", "_r")):
                cols = [c for c in df.columns if c !=
                        "time" and c.endswith(suf)]
                if not cols:
                    continue

                for col in cols:
                    y = df[col].dropna()
                    if y.empty:
                        continue

                    lab = col.lower()

                    if "flex" in lab:
                        stats[f"flex_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                        stats[f"flex_min_p{set_num}_{side}"] = f"{y.min():.1f}"
                        stats[f"rango_flex_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
                        stats[f"freq_flex_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
                        stats[f"tiem_flex_p{set_num}_{side}"] = f"{duration:.2f}"

                    elif ("abd" in lab) or ("add" in lab) or ("adu" in lab):
                        stats[f"abd_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                        stats[f"abd_min_p{set_num}_{side}"] = f"{y.min():.1f}"
                        stats[f"rango_abd_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
                        stats[f"freq_abd_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
                        stats[f"tiem_abd_p{set_num}_{side}"] = f"{duration:.2f}"

                    elif "rot" in lab:
                        stats[f"rot_max_p{set_num}_{side}"] = f"{y.max():.1f}"
                        stats[f"rot_min_p{set_num}_{side}"] = f"{y.min():.1f}"
                        stats[f"rango_rot_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
                        stats[f"freq_rot_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
                        stats[f"tiem_rot_p{set_num}_{side}"] = f"{duration:.2f}"

            # === PROMEDIOS (averages across sets) ===
            for side in ("l", "r"):
                # max / min use motion-first naming: flex_max_p*, abd_min_p*, rot_max_p*
                for motion in ("flex", "abd", "rot"):
                    for metric in ("max", "min"):
                        base = f"{motion}_{metric}"
                        vals = [float(v) for k, v in stats.items()
                                if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
                        if vals:
                            stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

                # rango_* uses metric-first: rango_flex_p*, rango_abd_p*, rango_rot_p*
                for motion in ("flex", "abd", "rot"):
                    base = f"rango_{motion}"
                    vals = [float(v) for k, v in stats.items()
                            if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
                    if vals:
                        stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

                # freq_* uses metric-first: freq_flex_p*, freq_abd_p*, freq_rot_p*
                for motion in ("flex", "abd", "rot"):
                    base = f"freq_{motion}"
                    vals = [float(v) for k, v in stats.items()
                            if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
                    if vals:
                        stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

                # tiem_* uses metric-first: tiem_flex_p*, tiem_abd_p*, tiem_rot_p*
                for motion in ("flex", "abd", "rot"):
                    base = f"tiem_{motion}"
                    vals = [float(v) for k, v in stats.items()
                            if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
                    if vals:
                        stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

        return stats

    # # === PROMEDIOS (averages across sets) ===
    # for motion, metrics in [
    #     ("flex", ["max", "min", "rango", "freq", "tiem"]),
    #     ("abd",  ["max", "min", "rango", "freq", "tiem"]),
    #     ("rot",  ["max", "min", "rango", "freq", "tiem"]),
    # ]:
    #     for metric in metrics:
    #         base = f"{motion}_{metric}"
    #         for side in ("l", "r"):
    #             vals = [float(v) for k, v in stats.items()
    #                     if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
    #             if vals:
    #                 stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

    # return stats

    # @staticmethod
    # def compute_mot_statistics(mot_data):
    #     """
    #     Emits keys exactly as the Word template expects, e.g.:
    #       flex_max_p1_l, flex_min_p1_l, rango_flex_p1_l, freq_flex_p1_l, tiem_flex_p1_l
    #       abd_max_p2_r,  abd_min_p2_r,  rango_abd_p2_r,  freq_abd_p2_r,  tiem_abd_p2_r
    #       rot_max_p3_l,  rot_min_p3_l,  rango_rot_p3_l,  freq_rot_p3_l,  tiem_rot_p3_l
    #     And the averages:
    #       flex_max_promedio_l, flex_min_promedio_l, rango_flex_promedio_l, freq_flex_promedio_l, tiem_flex_promedio_l
    #       abd_*_promedio_{l|r}, rot_*_promedio_{l|r}
    #     """

    #     stats = {}

    #     # mot_data should already be normalized by ReportGenerator.normalize_mot_data(...)
    #     for entry in mot_data:
    #         df: pd.DataFrame = entry["data"]
    #         set_num = entry.get("set")
    #         shoulder = (entry.get("shoulder") or "").lower()

    #         if df.empty or "time" not in df.columns or not isinstance(set_num, int) or shoulder not in ("hi", "hd"):
    #             continue

    #         side = "l" if shoulder == "hi" else "r"
    #         suf = "_l" if side == "l" else "_r"

    #         # Columns only for this side
    #         cols = [c for c in df.columns if c != "time" and c.endswith(suf)]
    #         if not cols:
    #             continue

    #         duration = float(df["time"].max()) if "time" in df.columns and len(
    #             df["time"]) else 0.0
    #         denom = duration if duration > 0 else 1.0  # avoid div/0

    #         for col in cols:
    #             y = df[col].dropna()
    #             if y.empty:
    #                 continue

    #             lab = col.lower()

    #             if "flex" in lab:
    #                 stats[f"flex_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"flex_min_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_flex_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_flex_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
    #                 stats[f"tiem_flex_p{set_num}_{side}"] = f"{duration:.2f}"

    #             elif ("abd" in lab) or ("add" in lab) or ("adu" in lab):
    #                 stats[f"abd_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"abd_min_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_abd_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_abd_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
    #                 stats[f"tiem_abd_p{set_num}_{side}"] = f"{duration:.2f}"

    #             elif "rot" in lab:
    #                 stats[f"rot_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"rot_min_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_rot_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_rot_p{set_num}_{side}"] = f"{len(y)/denom:.2f}"
    #                 stats[f"tiem_rot_p{set_num}_{side}"] = f"{duration:.2f}"

    #     # === PROMEDIOS (averages across sets) ===
    #     promedio_groups = [
    #         ("flex", ["max", "min", "rango", "freq", "tiem"]),
    #         ("abd",  ["max", "min", "rango", "freq", "tiem"]),
    #         ("rot",  ["max", "min", "rango", "freq", "tiem"]),
    #     ]
    #     for motion, metrics in promedio_groups:
    #         for metric in metrics:
    #             base = f"{motion}_{metric}"
    #             for side in ["l", "r"]:
    #                 vals = [float(v) for k, v in stats.items()
    #                         if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
    #                 if vals:
    #                     stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

    #     return stats

    # @staticmethod
    # def compute_mot_statistics(mot_data):
    #     """
    #     Consumes normalized mot_data (set:int, shoulder:'hi'|'hd', ejercicio:str, data:DataFrame)
    #     and emits flat placeholders like {{flex_max_p1_l}}, {{abd_promedio_r}}, etc.
    #     """

    #     stats = {}

    #     # mot_data should already be normalized by ReportGenerator.normalize_mot_data(...)
    #     for entry in mot_data:
    #         df: pd.DataFrame = entry["data"]
    #         set_num = entry.get("set")
    #         shoulder = entry.get("shoulder")

    #         if df.empty or "time" not in df.columns or not isinstance(set_num, int) or not shoulder:
    #             continue

    #         # decide side/suffix once
    #         side = "l" if shoulder.lower() == "hi" else "r"
    #         suffix = "_l" if side == "l" else "_r"

    #         # only process columns for this side
    #         motion_cols = [c for c in df.columns if c !=
    #                        "time" and c.endswith(suffix)]
    #         if not motion_cols:
    #             continue

    #         for col in motion_cols:
    #             y = df[col].dropna()
    #             if y.empty:
    #                 continue

    #             label = col.lower()

    #             # FLEX/EXT family
    #             if "flex" in label:
    #                 stats[f"flex_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"ext_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_flex_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_flex_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_flex_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #             # ABD/ADU family (abd/add/adu wording)
    #             elif ("abd" in label) or ("add" in label) or ("adu" in label):
    #                 stats[f"abd_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"adu_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_adu_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_abd_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_abd_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #             # ROT family
    #             elif "rot" in label:
    #                 stats[f"rot_ext_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"rot_int_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_rot_p{set_num}_{side}"] = f"{(y.max()-y.min()):.1f}"
    #                 stats[f"freq_rot_ext_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_rot_ext_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #         # PROMEDIO across sets for each side
    #         for base in [
    #             "flex", "ext", "abd", "adu", "rot_ext", "rot_int",
    #             "rango_flex", "rango_adu", "rango_rot",
    #             "freq_flex", "freq_abd", "freq_rot_ext",
    #             "tiem_flex", "tiem_abd", "tiem_rot_ext"
    #         ]:
    #             for side in ["l", "r"]:
    #                 vals = [float(v) for k, v in stats.items()
    #                         if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
    #                 if vals:
    #                     stats[f"{base}_promedio_{side}"] = f"{np.mean(vals):.1f}"

    #         return stats

    # @staticmethod
    # def compute_mot_statistics(mot_data):
    #     """
    #     Parses the .mot data and returns a flat dictionary of placeholders and computed stats.
    #     Output keys match the Word template placeholders (e.g., {{flex_max_p1_l}})
    #     """
    #     import numpy as np
    #     import pandas as pd

    #     stats = {}

    #     for entry in mot_data:
    #         # ✅ Accept either 'shoulder' or 'hombro'
    #         shoulder = entry.get("shoulder") or entry.get("hombro")
    #         if not shoulder:
    #             raise KeyError("No 'shoulder' or 'hombro' in mot_data entry")

    #         shoulder = shoulder.lower()  # 'hi' or 'hd'
    #         side = "l" if shoulder == "hi" else "d"
    #         motion = entry["motion_type"].lower()
    #         df: pd.DataFrame = entry["data"]

    #         # Expected .mot column format: time, [angle columns]
    #         if df.empty or 'time' not in df.columns:
    #             continue

    #         motion_cols = [col for col in df.columns if col != "time"]
    #         if not motion_cols:
    #             continue

    #         for col in motion_cols:
    #             y = df[col].dropna()
    #             if y.empty:
    #                 continue

    #             # Heuristic: detect set number from filename
    #             set_id = entry.get("file_path", "").strip()[-6:-5]
    #             if not set_id.isdigit():
    #                 continue

    #             set_num = int(set_id)
    #             label = col.lower()  # e.g. 'arm_flex_l'

    #             if "flex" in label and "l" in label:
    #                 stats[f"flex_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"ext_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_flex_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
    #                 stats[f"freq_flex_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_flex_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #             elif "abd" in label and "l" in label:
    #                 stats[f"abd_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"adu_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_adu_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
    #                 stats[f"freq_abd_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_abd_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #             elif "rot" in label and "l" in label:
    #                 stats[f"rot_ext_max_p{set_num}_{side}"] = f"{y.max():.1f}"
    #                 stats[f"rot_int_max_p{set_num}_{side}"] = f"{y.min():.1f}"
    #                 stats[f"rango_rot_p{set_num}_{side}"] = f"{y.max() - y.min():.1f}"
    #                 stats[f"freq_rot_ext_p{set_num}_{side}"] = f"{len(y)/df['time'].max():.2f}"
    #                 stats[f"tiem_rot_ext_p{set_num}_{side}"] = f"{df['time'].max():.2f}"

    #     # Compute PROMEDIO values
    #     for base in [
    #         "flex", "ext", "abd", "adu", "rot_ext", "rot_int",
    #         "rango_flex", "rango_adu", "rango_rot",
    #         "freq_flex", "freq_abd", "freq_rot_ext",
    #         "tiem_flex", "tiem_abd", "tiem_rot_ext"
    #     ]:
    #         for side in ["l", "d"]:
    #             matching = [float(v) for k, v in stats.items()
    #                         if k.startswith(f"{base}_p") and k.endswith(f"_{side}")]
    #             if matching:
    #                 stats[f"{base}_promedio_{side}"] = f"{np.mean(matching):.1f}"

    #     return stats

    @staticmethod
    def generate(paciente_id, output_path, prueba_contador_id,
                 include_both_shoulders=False, hombro_afectado=None, progress_callback=None):

        print(
            f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")
        ReportGenerator.report_progress(progress_callback, 5)

        # Step 1: Metadata
        meta = get_prueba_metadata(prueba_contador_id)
        replacements = build_report_replacements(meta)
        ReportGenerator.report_progress(progress_callback, 20)

        # Step 2: Extract .mot motion data
        mot_data = extract_mot_files_from_db(prueba_contador_id)

        if hombro_afectado:
            for entry in mot_data:
                entry["shoulder"] = hombro_afectado.lower()
        if not mot_data:
            print("❌ No motion data found.")
            ReportGenerator.report_progress(progress_callback, 100)
            return

        mot_data = ReportGenerator.normalize_mot_data(
            mot_data, hombro_afectado)
        ReportGenerator.report_progress(progress_callback, 35)

        # Step 3: Plot images
        image_map = {}
        image_map.update(TiempoPermanenciaPlotter(
            mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 45)

        image_map.update(AngleVelocityPlotter(mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 55)

        image_map.update(AngleAccelerationPlotter(
            mot_data, hombro="ambos").plot())
        ReportGenerator.report_progress(progress_callback, 65)

        if include_both_shoulders:
            image_map.update(JointRangePlotter(
                mot_data, hombro="ambos").plot())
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
        replace_placeholders(TEMPLATE_PATH, output_path,
                             replacements, image_map)
        ReportGenerator.report_progress(progress_callback, 95)

        # Step 6: Auto-open
        if os.path.exists(output_path):
            print(f"✅ Report generated: {output_path}")
            ReportGenerator.report_progress(progress_callback, 100)
            # if sys.platform.startswith("darwin"):
            #     subprocess.call(("open", output_path))
            # elif os.name == "nt":
            #     os.startfile(output_path)
            # elif os.name == "posix":
            #     subprocess.call(("xdg-open", output_path))

    @staticmethod
    def generate_summary(selected_series, output_path, progress_callback=None):
        """
        Build the multi-session Summary report using informe_plantilla_summary.docx.
        Expects 'selected_series' to be a list[dict] that includes 'prueba_contador_id'.
        """
        # --- progress helper ---
        def _emit(p):
            if progress_callback:
                try:
                    progress_callback(int(p))
                except Exception:
                    pass

        _emit(5)

        # 1) Collect prueba_contador_id values
        prueba_ids = []
        for s in selected_series:
            pid = s.get("prueba_contador_id")
            if pid is None:
                continue
            try:
                prueba_ids.append(int(pid))
            except Exception:
                pass

        if len(prueba_ids) < 2:
            raise ValueError(
                "Se requieren dos o más series seleccionadas para el informe resumido.")

        # 2) Replacements (text placeholders)
        # IMPORTANT: keys are WITHOUT {{ }} because replace_placeholders() expects raw keys
        replacements = {
            "tipo_de_informe": "Informe resumido"
        }

        # 3) Build radar overlays (image placeholders)
        # Your DOCX placeholders are: {{radar_overlay_ambos}}, {{radar_overlay_hi}}, {{radar_overlay_hd}}
        # We'll fill image_map with matching keys (without braces).
        image_map = {}

        # AMBOS
        overlays = plot_sessions_radar_overlay(
            prueba_ids, hombro="ambos", debug=False)
        if isinstance(overlays, dict) and overlays:
            img = next(iter(overlays.values()), None)  # first BytesIO
            if img is not None:
                image_map["radar_overlay_ambos"] = img
        _emit(35)

        # HI (izquierdo)
        overlays = plot_sessions_radar_overlay(
            prueba_ids, hombro="hi", debug=False)
        if isinstance(overlays, dict) and overlays:
            img = next(iter(overlays.values()), None)
            if img is not None:
                image_map["radar_overlay_hi"] = img
        _emit(60)

        # HD (derecho)
        overlays = plot_sessions_radar_overlay(
            prueba_ids, hombro="hd", debug=False)
        if isinstance(overlays, dict) and overlays:
            img = next(iter(overlays.values()), None)
            if img is not None:
                image_map["radar_overlay_hd"] = img
        _emit(80)

        # 4) Ensure output folder exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 5) Render DOCX with your summary template
        replace_placeholders(TEMPLATE_SUMMARY_PATH,
                             output_path, replacements, image_map)
        _emit(100)

        return output_path


# @staticmethod
    # def generate_summary(selected_series, output_path, progress_callback=None):
    #     print("=== MULTI-SERIES REPORT TEST ===")
    #     print(f"Total selected series: {len(selected_series)}\n")

    #     for s in selected_series:
    #         print(
    #             f"Paciente ID = {s['paciente_id']}, "
    #             f"Prueba Contador ID = {s['prueba_contador_id']}, "
    #             f"Paciente Prueba Num = {s['paciente_prueba_numero']}"
    #         )

    #     # TODO: replace this print with actual summary generation logic
    #     # For now, just make an empty file so the path is valid
    #     with open(output_path, "w", encoding="utf-8") as f:
    #         f.write("Resumen de múltiples series (dummy)\n")

    #     return output_path
        # """
        # selected_series: list[dict] with keys:
        #     - paciente_id
        #     - prueba_contador_id
        #     - paciente_prueba_numero (optional)
        # output_path: str for the resulting DOCX
        # progress_callback: callable(int) or None
        # """
        # # --- 0) Progress helper ---
        # def _emit(p):
        #     if progress_callback:
        #         try:
        #             progress_callback(int(p))
        #         except Exception:
        #             pass

        # # --- 1) Load & aggregate data across series ---
        # # list of dicts, same structure your single report expects per series
        # mot_data_bundle = []
        # n = len(selected_series)
        # for i, s in enumerate(selected_series, 1):
        #     pcid = s["prueba_contador_id"]

        #     # Reuse your existing internal loaders if you have them.
        #     # Otherwise call the same public utilities your single path uses.
        #     # Example:
        #     md = load_mot_data_for_prueba_contador_id(
        #         pcid)  # <-- your existing helper/util
        #     mot_data_bundle.append(md)

        #     _emit(5 + int(45 * i / max(n, 1)))  # ~5–50% while loading

        # # --- 2) Produce combined stats/images for the bundle ---
        # # You likely already have functions that produce replacements/images
        # # for one series; here you call them per-series and then merge/summarize.
        # # Pseudocode:
        # replacements = {}
        # image_map = {}

        # # per-series stats (optional, to list them)
        # per_series_tables = []

        # for i, md in enumerate(mot_data_bundle, 1):
        #     # reuse your existing stats generator but request dict output
        #     stats_i = generate_statistical_placeholders(
        #         md, hombro='ambos', debug=False)
        #     per_series_tables.append(stats_i)

        # # Merge/summary logic (mean, min/max across series, etc.)
        # # <- implement minimal aggregator
        # summary = summarize_series(per_series_tables)

        # # Now build replacements for the *summary* template:
        # # e.g., totals, averages, and maybe a small table listing each series
        # replacements.update(summary)
        # # optionally add per-series lists/tables into replacements too

        # _emit(70)

        # # --- 3) Choose a different template for summary ---
        # template_path = base_path("templates", "informe_sumario.docx")
        # # Reuse your existing docx rendering path:
        # replace_placeholders(template_path, output_path,
        #                      replacements, image_map)

        # _emit(100)
        # return output_path

    @staticmethod
    def normalize_mot_data(mot_data, hombro_afectado=None):
        """
        Ensures each entry has: set:int, shoulder:'hi'|'hd', ejercicio:str, data:DataFrame
        Derives shoulder from param or columns; uses 'set' if present; falls back safely.
        """
        norm = []
        for entry in mot_data:
            df = entry["data"]

            # --- Shoulder
            shoulder = (entry.get("shoulder") or entry.get("hombro") or
                        (hombro_afectado.lower() if hombro_afectado else None))
            if not shoulder:
                cols = df.columns
                if any(c.endswith("_l") for c in cols):
                    shoulder = "hi"
                elif any(c.endswith("_r") for c in cols):
                    shoulder = "hd"
            # shoulder may still be None if columns don’t indicate a side

            # --- Set number
            set_num = entry.get("set")
            if not isinstance(set_num, int):
                # last-resort: try to read from filename pattern ...pN...
                fname = entry.get("filename") or entry.get("file_path") or ""
                digits = [ch for ch in fname if ch.isdigit()]
                set_num = int(digits[-2]) if len(digits) >= 2 else None

            # --- Movement family
            movimiento = (entry.get("motion_type")
                          or entry.get("ejercicio") or "").lower()

            norm.append({
                "data": df,
                # 'hi' | 'hd' | None (if truly unknown)
                "shoulder": shoulder,
                "set": set_num,            # int | None
                "ejercicio": movimiento,   # flex/abd/rot-ish hints
            })
        return norm

    @staticmethod
    def report_progress(progress_callback, percent):
        if progress_callback:
            progress_callback(percent)
