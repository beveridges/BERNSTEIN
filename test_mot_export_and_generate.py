import os
import sqlite3
from reports.generate_report import ReportGenerator

# ---- SETTINGS ----
PRUEBA_CONTADOR_ID = 16  # Change to the test ID you want
DB_PATH = os.path.join(os.path.dirname(__file__), "sqlite", "bmcdatabase.db")
EXPORT_DIR = os.path.join(os.path.dirname(__file__), "test_exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

# ---- FUNCTIONS ----


def get_paciente_id_from_prueba(prueba_contador_id, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT paciente_id FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None


def extract_mot_files(prueba_contador_id, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    rows = cursor.fetchall()

    saved_files = []

    for resultado_id, ejercicio, blob in rows:
        if blob:
            safe_name = ejercicio.replace("/", "_").replace(" ", "")
            filename = f"{safe_name}_{resultado_id}.mot"
            filepath = os.path.join(EXPORT_DIR, filename)
            with open(filepath, "wb") as f:
                f.write(blob)
            saved_files.append(filepath)
            print(f"✅ Extracted: {filepath}")
        else:
            print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

    conn.close()
    return saved_files


def generate_report_for_prueba(prueba_contador_id):
    paciente_id = get_paciente_id_from_prueba(prueba_contador_id)
    if not paciente_id:
        print(
            f"❌ No paciente found for prueba_contador_id={prueba_contador_id}")
        return
    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
    ReportGenerator.generate(paciente_id, output_path, db_choice="SQLite")
    print(f"📄 Report generated: {output_path}")


# ---- RUN ----
if __name__ == "__main__":
    print(
        f"📦 Extracting .mot files for prueba_contador_id={PRUEBA_CONTADOR_ID}")
    extract_mot_files(PRUEBA_CONTADOR_ID)

    print(f"📝 Generating report...")
    generate_report_for_prueba(PRUEBA_CONTADOR_ID)
