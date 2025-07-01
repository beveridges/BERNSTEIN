import os
from io import BytesIO
from helpers.prueba_helpers import (
    get_prueba_metadata,
    extract_mot_files_from_db,
    build_report_replacements
)
from reports.doc_report_writer import replace_placeholders
# from reports.plotters.plot_joint_range import plot_all_motions_per_shoulder
from reports.plotters.plot_tiempo_de_perm import plot_tiempo_de_permanencia_grid
from reports.plotters.plot_radar_sets import plot_radar_sets_from_mot_data
from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid
from reports.plotters.plot_angle_acceleration_grid import plot_angle_acceleration_grid

TEMPLATE_PATH = os.path.join(
    os.path.dirname(__file__), "plantilla_reporte.docx"
)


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

        print(f"✅ Report generated at: {output_path}")
