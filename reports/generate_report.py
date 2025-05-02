# reports/generate_report.py

from reports.doc_report_writer import replace_placeholders
import os
import sys
from database.data_loader import get_column_names_and_data
from helpers.prueba_helpers import get_prueba_metadata
from helpers.prueba_helpers import build_report_replacements
# from .doc_report_writer import replace_placeholders

# try:
#     from report.doc_report_writer import replace_placeholders
# except ModuleNotFoundError:
#     BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
#     if BASE_DIR not in sys.path:
#         sys.path.insert(0, BASE_DIR)

# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# if BASE_DIR not in sys.path:
#     sys.path.insert(0, BASE_DIR)
# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# if BASE_DIR not in sys.path:
#     sys.path.insert(0, BASE_DIR)
#     print("📦 sys.path:", sys.path)
#     print("📄 importing reports.doc_report_writer")


# # Set base path relative to the project root
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE_PATH = os.path.join(
    BASE_DIR, "reports", "templates", "informe_plantilla.docx")


class ReportGenerator:
    @staticmethod
    def generate(paciente_id, output_path, prueba_contador_id, db_choice="SQLite"):
        """
        Generate a Word report for a patient.

        Args:
            paciente_id (int): ID of the patient to report on.
            output_path (str): Path where the report will be saved.
            db_choice (str): Either "MySQL" or "SQLite", as selected from UI.
        """

        # Fetch patient data using the specified DB backend
        columns, data = get_column_names_and_data(paciente_id, db_choice)

        if not data:
            raise ValueError(
                f"❌ No data found for patient ID {paciente_id} using {db_choice}.")

        meta = get_prueba_metadata(prueba_contador_id, db_choice=db_choice)
        replacements = build_report_replacements(meta)
        # Generate Word report
        replace_placeholders(TEMPLATE_PATH, output_path, replacements)
        print(f"✅ Report for patient {paciente_id} saved to: {output_path}")


# # # if __name__ == "__main__":
# #     # main()
