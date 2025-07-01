# Casi # /reports/generate_report.py
import os
import subprocess
import sys
from io import BytesIO

# -- CUSTOM ---------------------
from helpers.prueba_helpers import (
    get_prueba_metadata,
    extract_mot_files_from_db,
    build_report_replacements,
    plot_all_motions_per_shoulder
)
from reports.doc_report_writer import replace_placeholders
from reports.plotters.plot_tiempo_de_perm import plot_tiempo_de_permanencia_grid
from reports.plotters.plot_radar_sets import plot_radar_sets_from_mot_data
from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid
from reports.plotters.plot_angle_acceleration_grid import plot_angle_acceleration_grid
from utilities.path_utils import base_path


# base_path('resources/icons', 'icn_b.png')

TEMPLATE_PATH = base_path('reports/templates', "informe_plantilla.docx")

# TEMPLATE_PATH = r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/reports/templates/informe_plantilla.docx"


class ReportGenerator:
    @staticmethod
    def generate(paciente_id, output_path, prueba_contador_id):
        print(
            f"📄 Generating report for paciente_id={paciente_id}, prueba_contador_id={prueba_contador_id}")

        # Step 1: Metadata and replacements
        meta = get_prueba_metadata(prueba_contador_id)
        replacements = build_report_replacements(meta)

        # Step 2: Extract .mot data
        mot_data = extract_mot_files_from_db(prueba_contador_id)

        # Step 3: Create image buffers for each plot
        buf_hi = BytesIO()
        buf_hd = BytesIO()

        plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
        plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")

        image_map = {
            "joint_range_hi": buf_hi,
            "joint_range_hd": buf_hd,
            "tiempo_permanencia": plot_tiempo_de_permanencia_grid(mot_data),
            "radar_plot_hi": plot_radar_sets_from_mot_data(mot_data, "HI"),
            "radar_plot_hd": plot_radar_sets_from_mot_data(mot_data, "HD"),
            "angle_velocity": plot_angle_velocity_grid(mot_data),
            "angle_acceleration": plot_angle_acceleration_grid(mot_data),
        }

        # Step 4: Call replace_placeholders with image map
        replace_placeholders(TEMPLATE_PATH, output_path,
                             replacements, image_map)

        # Step 5: Open produced Word file
        # Auto-open the report
        if os.path.exists(output_path):
            if sys.platform.startswith('darwin'):
                subprocess.call(('open', output_path))
            elif os.name == 'nt':
                os.startfile(output_path)
            elif os.name == 'posix':
                subprocess.call(('xdg-open', output_path))

        print(f"✅ Report generated at: {output_path}")
