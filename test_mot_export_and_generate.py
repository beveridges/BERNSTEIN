import os
import sqlite3
from reports.generate_report import ReportGenerator

# ---- SETTINGS ----
PRUEBA_CONTADOR_ID = 18  # Change to the test ID you want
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

    # ✅ Print metadata before generating the report
    print_paciente_metadata(paciente_id, prueba_contador_id)

    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
    # ReportGenerator.generate(paciente_id, output_path, db_choice="SQLite")
    ReportGenerator.generate(paciente_id, output_path,
                             prueba_contador_id, db_choice="SQLite")
    print(f"📄 Report generated: {output_path}")


def print_paciente_metadata(paciente_id, prueba_contador_id, db_choice="SQLite"):
    from database.db import get_connection
    conn = get_connection(db_choice)
    cursor = conn.cursor()

    # 📄 Fetch basic patient info
    cursor.execute("""
        SELECT paciente_id, nombre, apellido_1, apellido_2, cedula,
               genero, consentimiento_informado
        FROM Pacientes
        WHERE paciente_id = ?
    """, (paciente_id,))
    paciente = cursor.fetchone()
    if not paciente:
        print("❌ Paciente not found.")
        conn.close()
        return

    (pid, nombre, ap1, ap2, cedula, genero, consentimiento) = paciente

    print("\n📄 === PACIENTE ===")
    print(f"   ID: {pid}")
    print(f"   Nombre: {nombre} {ap1} {ap2}")
    print(f"   Cédula: {cedula}")
    print(f"   Género: {genero}")
    print(
        f"   Consentimiento informado: {'Sí' if consentimiento == 1 else 'No'}")

    # 🔎 Fetch responsable_id from Pruebas
    cursor.execute("""
        SELECT responsable_id FROM Pruebas WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    row = cursor.fetchone()
    responsable_id = row[0] if row else None

    # 🏥 Responsable (Entidad or Médico)
    print("\n🏥 === RESPONSABLE ===")
    if responsable_id:
        cursor.execute("""
            SELECT nombre, correo, numero_contrato, fecha_contrato,
                   direccion, telefono, tipo, especialidad
            FROM Responsables
            WHERE responsable_id = ?
        """, (responsable_id,))
        responsable = cursor.fetchone()
        if responsable:
            print(f"   Nombre: {responsable[0]}")
            print(f"   Correo: {responsable[1]}")
            print(f"   Contrato #: {responsable[2]}")
            print(f"   Fecha contrato: {responsable[3]}")
            print(f"   Dirección: {responsable[4]}")
            print(f"   Teléfono: {responsable[5]}")
            print(f"   Tipo: {responsable[6]}")
            print(f"   Especialidad: {responsable[7]}")
        else:
            print("   ❌ Responsable not found.")
    else:
        print("   ⚠️ No responsable assigned for this prueba.")

    conn.close()


# def print_paciente_metadata(paciente_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     # 📄 Basic patient info
#     cursor.execute("""
#         SELECT paciente_id, nombre, apellido_1, apellido_2, cedula,
#                genero, consentimiento_informado, responsable_id
#         FROM Pacientes
#         WHERE paciente_id = ?
#     """, (paciente_id,))
#     paciente = cursor.fetchone()
#     if not paciente:
#         print("❌ Paciente not found.")
#         conn.close()
#         return

#     (pid, nombre, ap1, ap2, cedula, genero,
#      consentimiento, responsable_id) = paciente

#     print("\n📄 === PACIENTE ===")
#     print(f"   ID: {pid}")
#     print(f"   Nombre: {nombre} {ap1} {ap2}")
#     print(f"   Cédula: {cedula}")
#     print(f"   Género: {genero}")
#     print(
#         f"   Consentimiento informado: {'Sí' if consentimiento == 1 else 'No'}")

#     # 🏥 Responsable (Entidad o Médico)
#     print("\n🏥 === RESPONSABLE ===")
#     if responsable_id:
#         cursor.execute("""
#             SELECT nombre, correo, numero_contrato, fecha_contrato,
#                    direccion, telefono, tipo, especialidad
#             FROM Responsables
#             WHERE responsable_id = ?
#         """, (responsable_id,))
#         responsable = cursor.fetchone()
#         if responsable:
#             print(f"   Nombre: {responsable[0]}")
#             print(f"   Correo: {responsable[1]}")
#             print(f"   Contrato #: {responsable[2]}")
#             print(f"   Fecha contrato: {responsable[3]}")
#             print(f"   Dirección: {responsable[4]}")
#             print(f"   Teléfono: {responsable[5]}")
#             print(f"   Tipo: {responsable[6]}")
#             print(f"   Especialidad: {responsable[7]}")
#         else:
#             print("   ❌ Responsable not found.")

#     conn.close()


# def print_paciente_metadata(paciente_id, db_path=DB_PATH):
#     import sqlite3
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()

#     print("\n📄 === PACIENTE ===")
#     cursor.execute("""
#         SELECT
#             paciente_id, nombre, apellido_1, apellido_2,
#             cedula, genero, consentimiento_informado
#         FROM Pacientes
#         WHERE paciente_id = ?
#     """, (paciente_id,))
#     paciente = cursor.fetchone()
#     if not paciente:
#         print(f"❌ No paciente found with ID {paciente_id}")
#         return

#     (pid, nombre, ap1, ap2, cedula, genero,
#      consentimiento, responsable_id) = paciente

#     print(f"   ID: {pid}")
#     print(f"   Nombre: {nombre} {ap1} {ap2}")
#     print(f"   Cédula: {cedula}")
#     print(f"   Género: {genero}")
#     print(
#         f"   Consentimiento informado: {'Sí' if consentimiento == 1 else 'No' if consentimiento == 2 else 'Desconocido'}")

#     print("\n🏥 === ENTIDAD CONTRATANTE ===")
#     if entidad_id:
#         cursor.execute("""
#             SELECT
#                 nombre, nit, direccion, telefono, correo_electronico,
#                 numero_de_contrato, fecha_del_contrato
#             FROM EntidadContratante
#             WHERE entidad_id = ?
#         """, (entidad_id,))
#         entidad = cursor.fetchone()
#         if entidad:
#             print(f"   Nombre: {entidad[0]}")
#             print(f"   NIT: {entidad[1]}")
#             print(f"   Dirección: {entidad[2]}")
#             print(f"   Teléfono: {entidad[3]}")
#             print(f"   Correo electrónico: {entidad[4]}")
#             print(f"   Número de contrato: {entidad[5]}")
#             print(f"   Fecha del contrato: {entidad[6]}")
#         else:
#             print(f"   ⚠️ No entity found for entidad_id = {entidad_id}")
#     else:
#         print("   ⚠️ No entidad_id assigned")

#     print("\n📄 === PRUEBAS ===")
#     cursor.execute("""
#         SELECT prueba_contador_id, fecha_realizacion, tipo, simetria, hombro_afectado
#         FROM Pruebas
#         WHERE paciente_id = ?
#         ORDER BY fecha_realizacion
#     """, (paciente_id,))
#     pruebas = cursor.fetchall()
#     for p in pruebas:
#         print(
#             f"   ID: {p[0]}, Fecha: {p[1]}, Tipo: {p[2]}, Simetría: {p[3]}, Hombro: {p[4]}")
#         cursor.execute("""
#             SELECT resultado_id, ejercicio, frecuencia_muestreo, LENGTH(motion_file)
#             FROM PruebaResultados
#             WHERE prueba_contador_id = ?
#         """, (p[0],))
#         for r in cursor.fetchall():
#             print(
#                 f"      ➤ ID: {r[0]}, Ejercicio: {r[1]}, Frecuencia: {r[2]}, .mot bytes: {r[3]}")

#     conn.close()
# ---- RUN ----
if __name__ == "__main__":
    print(
        f"📦 Extracting .mot files for prueba_contador_id={PRUEBA_CONTADOR_ID}")
    extract_mot_files(PRUEBA_CONTADOR_ID)

    print(f"📝 Generating report...")
    generate_report_for_prueba(PRUEBA_CONTADOR_ID)
