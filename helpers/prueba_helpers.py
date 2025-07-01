# helpers/prueba_helpers
from database.db import get_connection
import sqlite3
import os
import re
from datetime import datetime

from config.constants import DEFAULT_FRECUENCIA_MUESTREO


def update_prueba(data):

    conn = get_connection()
    try:
        cursor = conn.cursor()

        query = """
            UPDATE Pruebas
            SET
                paciente_id = ?,
                paciente_prueba_numero = ?,
                fecha_realizacion = ?,
                tipo = ?,
                simetria = ?,
                hombro_afectado = ?,
                archivo_medido = ?,
                responsable_tipo = ?,
                responsable_id = ?
            WHERE prueba_contador_id = ?
        """

        values = (
            data["paciente_id"],
            data["paciente_prueba_numero"],
            data["fecha_realizacion"],
            data["tipo"],
            data["simetria"],
            data["hombro_afectado"],
            data["archivo_medido"],
            data["responsable_tipo"],
            data["responsable_id"],
            data["prueba_contador_id"]
        )

        cursor.execute(query, values)
        conn.commit()
        print(f"✅ Updated Prueba: ID {data['prueba_contador_id']}")

    except Exception as e:
        print(f"❌ Failed to update Prueba: {e}")

    finally:
        cursor.close()
        conn.close()


def get_all_entidad_contratante():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Entidades")
        results = cursor.fetchall()
        return [dict(row) for row in results]
    finally:
        cursor.close()
        conn.close()


def get_next_resultado_id(cursor, prueba_contador_id):
    cursor.execute("""
        SELECT MAX(resultado_id)
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    result = cursor.fetchone()
    return (result[0] or 0) + 1


DEFAULT_FRECUENCIA_MUESTREO = 100  # Make sure this is defined somewhere


def extract_fecha_grabacion(filename: str) -> str:
    """Extracts 'fecha_grabacion' in ISO format from filename like 'MN_SB_HA_270625_171820_1_1.mot'"""
    try:
        base = os.path.basename(filename)
        parts = base.split('_')
        date_part = parts[3]
        time_part = parts[4]
        dt = datetime.strptime(date_part + time_part, "%d%m%y%H%M%S")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        print(f"⚠️ Failed to extract date from filename: {filename} ({e})")
        return None


# Maps file suffixes to ejercicio values
SUFFIX_TO_EJERCICIO = {
    "_1": "flexionextension",
    "_2": "abduccionaduccion",
    "_3": "rotacionintrotacionext",
}


def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files):
    conn = get_connection()
    inserted_ids = []

    try:
        cursor = conn.cursor()

        for _, ejercicio_filename, binary_blob, file_path in uploaded_files:
            resultado_id = get_next_resultado_id(cursor, prueba_contador_id)

            # ✅ Extract fecha_grabacion from filename
            fecha_grabacion = extract_fecha_grabacion(file_path)

            filename_no_ext = os.path.splitext(os.path.basename(file_path))[0]
            suffix_parts = filename_no_ext.split('_')
            suffix = f"_{suffix_parts[-1]}" if suffix_parts[-1] in {
                "1", "2", "3"} else None

            if suffix and suffix in SUFFIX_TO_EJERCICIO:
                ejercicio = SUFFIX_TO_EJERCICIO[suffix]
            cursor.execute(
                """
                INSERT INTO PruebaResultados (
                    resultado_id, prueba_contador_id, ejercicio,
                    tipo_movimiento, frecuencia_muestreo,
                    motion_file, file_path, fecha_grabacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resultado_id,
                    prueba_contador_id,
                    ejercicio,
                    tipo_movimiento,
                    DEFAULT_FRECUENCIA_MUESTREO,
                    binary_blob,
                    file_path,
                    fecha_grabacion
                )
            )

            inserted_ids.append(resultado_id)

        conn.commit()
        return inserted_ids

    finally:
        cursor.close()
        conn.close()


def delete_all_mot_for_prueba(prueba_contador_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM PruebaResultados WHERE prueba_contador_id = ?
            """,
            (prueba_contador_id,)
        )
        conn.commit()
        print(f"✅ Deleted all .mot files for prueba {prueba_contador_id}")
    finally:
        cursor.close()
        conn.close()


def delete_mot_by_resultado_id(prueba_contador_id, resultado_id):
    from database.db import get_connection
    conn = get_connection()
    try:
        cursor = conn.cursor()
        print(
            f"💣 DELETE attempt: prueba_contador_id={prueba_contador_id}, resultado_id={resultado_id}")
        cursor.execute(
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = ? AND resultado_id = ?
            """,
            (prueba_contador_id, resultado_id)
        )
        conn.commit()
    except Exception as e:
        print(f"❌ DELETE FAILED: {e}")
    finally:
        cursor.close()
        conn.close()


def delete_mot_by_path(prueba_contador_id, file_path):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = ? AND file_path = ?
            """,
            (prueba_contador_id, file_path)
        )

        conn.commit()

    finally:
        cursor.close()
        conn.close()


def get_next_prueba_contador_id(conn=None, ):
    own_conn = False
    if conn is None:
        conn = get_connection()
        own_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
        result = cursor.fetchone()
        return (result[0] or 0) + 1
    finally:
        cursor.close()
        if own_conn:
            conn.close()


def get_next_paciente_prueba_numero(paciente_id, conn=None):
    own_conn = False
    cursor = None

    if conn is None:
        conn = get_connection()
        own_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = ?",
            (paciente_id,)
        )
        result = cursor.fetchone()
        return (result[0] or 0) + 1
    finally:
        if cursor:
            cursor.close()
        if own_conn:
            conn.close()


def delete_prueba_by_id(prueba_contador_id):
    print(f"🔥 DELETING Prueba {prueba_contador_id}")

    from database.db import get_connection

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
        conn.commit()
        print(f"✅ Deleted prueba_contador_id {prueba_contador_id}")
    except Exception as e:
        print(f"❌ Error deleting prueba_contador_id {prueba_contador_id}: {e}")
    finally:
        cursor.close()
        conn.close()


def get_current_fecha_realizacion(date_obj):
    from PyQt5.QtCore import QTime, QDateTime
    datetime_obj = QDateTime(date_obj, QTime.currentTime())
    return datetime_obj.toString("yyyy-MM-dd HH:mm:ss")


def insert_prueba(data):
    from database.db import get_connection
    conn = get_connection()
    cursor = conn.cursor()

    query = (
        "INSERT INTO Pruebas ("
        "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
        "tipo, simetria, hombro_afectado, archivo_medido, responsable_tipo, responsable_id"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )

    values = (
        data["prueba_contador_id"],
        data["paciente_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data.get("archivo_medido"),
        data.get("responsable_tipo"),
        data.get("responsable_id")
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()


def get_enum_options(table_name, column_name):
    # Hardcoded fallback values for SQLite
    fallback_enums = {
        ("Pruebas", "tipo"): ["Mover-Levantar", "MOVIMIENTOS NETOS"],
        ("Pruebas", "simetria"): ["Simetría Lateral", "Simetría Bilateral"],
        ("Pruebas", "hombro_afectado"): ["Hombro Derecho", "Hombro Izquierdo", "Hombro Ambos"]
    }
    return fallback_enums.get((table_name, column_name), [])


def update_prueba(data):
    from database.db import get_connection
    conn = get_connection()
    cursor = conn.cursor()

    query = (
        "UPDATE Pruebas SET "
        "paciente_id = ?, "
        "paciente_prueba_numero = ?, "
        "fecha_realizacion = ?, "
        "tipo = ?, "
        "simetria = ?, "
        "hombro_afectado = ?, "
        "archivo_medido = ?, "
        "responsable_tipo = ?, "
        "responsable_id = ? "
        "WHERE prueba_contador_id = ?"
    )

    values = (
        data["paciente_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data.get("archivo_medido"),
        data.get("responsable_tipo"),
        data.get("responsable_id"),
        data["prueba_contador_id"]
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()


def get_mot_files_for_prueba(prueba_contador_id):

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file, file_path
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
        ORDER BY resultado_id
    """, (prueba_contador_id,))

    results = cursor.fetchall()
    conn.close()
    return [(
        row["resultado_id"],
        row["ejercicio"],
        row["motion_file"],
        row["file_path"]
    ) for row in results]


def get_prueba_by_id(prueba_contador_id):
    from database.db import get_connection
    conn = get_connection()
    conn.row_factory = sqlite3.Row  # Ensures rows are dict-like
    cursor = conn.cursor()

    query = """
        SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion,
               tipo, simetria, hombro_afectado, archivo_medido
        FROM Pruebas
        WHERE prueba_contador_id = ?
    """
    cursor.execute(query, (prueba_contador_id,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    return dict(row) if row else None


def determine_ejercicio_from_filename(file_path):
    filename = os.path.basename(file_path)
    numbers = re.findall(r'\d+', filename)
    if not numbers:
        return "Desconocido"

    last_number = int(numbers[-1])

    if last_number == 1:
        return "Flexión/Extensión"
    elif last_number == 2:
        return "Abducción/Aducción"
    elif last_number == 3:
        return "RotaciónInt/RotaciónExt"
    else:
        return "Desconocido"


def parse_motion_file(blob):
    """
    Returns the global default frequency.
    Does not scan file contents.
    """
    return DEFAULT_FRECUENCIA_MUESTREO


def get_prueba_metadata(prueba_contador_id):

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get Prueba + Paciente data
    cursor.execute("""
        SELECT p.*,
               pa.nombre, pa.apellido_1, pa.apellido_2, pa.genero, pa.cedula,
               pa.consentimiento_informado, pa.actualizado 
        FROM Pruebas p
        JOIN Pacientes pa ON pa.paciente_id = p.paciente_id
        WHERE p.prueba_contador_id = ?
    """, (prueba_contador_id,))
    prueba = cursor.fetchone()
    if not prueba:
        conn.close()
        return {}

    meta = dict(prueba)

    # Lookup additional info from Responsables table if set
    responsable_id = prueba["responsable_id"]
    print(f"🧩 responsable_id = {responsable_id}")
    if responsable_id:
        cursor.execute("""
            SELECT nombre, correo, numero_contrato, fecha_contrato,
                   direccion, telefono, tipo, especialidad
            FROM Responsables
            WHERE responsable_id = ?
        """, (responsable_id,))
        responsable = cursor.fetchone()
        if responsable:
            print(f"✅ Responsable fetched: {responsable['nombre']}")
            meta.update({
                "responsable_nombre": responsable["nombre"],
                "responsable_correo": responsable["correo"],
                "responsable_contrato": responsable["numero_contrato"],
                "responsable_fecha_contrato": responsable["fecha_contrato"],
                "responsable_direccion": responsable["direccion"],
                "responsable_telefono": responsable["telefono"],
                "responsable_tipo": responsable["tipo"],
                "responsable_especialidad": responsable["especialidad"]
            })
        else:
            print(f"⚠️ Responsable not found for ID {responsable_id}")
    else:
        print("⚠️ No responsable assigned for this prueba.")

    conn.close()
    return meta


def build_report_replacements(meta):
    tipo = (meta.get("responsable_tipo") or "").lower()

    # Fill fields based on type
    if tipo == "entidad":
        entidad_nombre = meta.get("responsable_nombre", "")
        entidad_correo = meta.get("responsable_correo", "")
        medico_nombre = ""
        medico_correo = ""
    elif tipo == "medico":
        entidad_nombre = ""
        entidad_correo = ""
        medico_nombre = meta.get("responsable_nombre", "")
        medico_correo = meta.get("responsable_correo", "")
    else:
        entidad_nombre = entidad_correo = medico_nombre = medico_correo = ""

    return {
        "nombre": meta.get("nombre", ""),
        "apellido_1": meta.get("apellido_1", ""),
        "apellido_2": meta.get("apellido_2", ""),
        "cedula": meta.get("cedula", ""),
        "genero": meta.get("genero", ""),
        "consentimiento_informado": "Sí" if meta.get("consentimiento_informado") == 1 else "No",
        "updated_at": meta.get("updated_at", ""),
        "fecha_realizacion": meta.get("fecha_realizacion", ""),

        "prueba_contador_id": meta.get("prueba_contador_id", ""),
        "paciente_prueba_numero": meta.get("paciente_prueba_numero", ""),
        "tipo": meta.get("tipo", ""),
        "simetria": meta.get("simetria", ""),
        "hombro_afectado": meta.get("hombro_afectado", ""),

        "responsable_tipo": tipo,
        "responsable_especialidad": meta.get("responsable_especialidad", ""),
        "responsable_telefono": meta.get("responsable_telefono", ""),
        "responsable_direccion": meta.get("responsable_direccion", ""),
        "responsable_contrato": meta.get("responsable_contrato", ""),
        "responsable_fecha_contrato": meta.get("responsable_fecha_contrato", ""),

        "entidad_nombre": entidad_nombre,
        "entidad_correo": entidad_correo,
        "medico_nombre": medico_nombre,
        "medico_correo": medico_correo,
        "numero_de_contrato": meta.get("responsable_contrato", ""),
    }


def get_all_profesionales_medicos():

    db_path = os.path.join(os.path.dirname(__file__),
                           "../sqlite/bmcdatabase.db")
    # conn = sqlite3.connect(db_path)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    return cursor.fetchall()


def get_medico_entidad_combo_options():
    from database.db import get_connection

    conn = get_connection()
    cursor = conn.cursor()

    options = []

    # Load Entidades
    cursor.execute("SELECT entidad_id, nombre FROM EntidadContratante")
    for entidad_id, nombre in cursor.fetchall():
        label = f"[Entidad] {nombre} | ID: {entidad_id}"
        value = f"entidad:{entidad_id}"
        options.append((label, value))

     # Load Médicos
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    for medico_id, nombre in cursor.fetchall():
        label = f"[Médico] {nombre} | ID: {medico_id}"
        value = f"medico:{medico_id}"
        options.append((label, value))

    conn.close()
    return options


def get_all_responsables():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT responsable_id, nombre, tipo
        FROM Responsables
        ORDER BY responsable_id ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_responsable_by_id(responsable_id):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT responsable_id, nombre, tipo, direccion, telefono, correo,
               numero_contrato, fecha_contrato, nit
        FROM Responsables
        WHERE responsable_id = ?
    """, (responsable_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else {}


def extract_mot_files_from_db(prueba_contador_id):
    # conn = sqlite3.connect(db_path)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    rows = cursor.fetchall()
    conn.close()

    ejercicio_map = {
        "flexionextension": "flex",
        "abduccionaduccion": "abd",
        "rotacionintrotacionext": "rot"
    }

    mot_data = []
    for idx, (resultado_id, ejercicio, blob) in enumerate(rows):
        if blob:
            try:
                df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
                if "time" not in df.columns:
                    sampling_interval = 1 / 60.0
                    df.insert(
                        0, "time", [i * sampling_interval for i in range(len(df))])

                key = normalize_string(ejercicio)
                motion_type = ejercicio_map.get(key)

                # ✅ Compute set number (groups of 3: flex/abd/rot)
                set_number = ((resultado_id - 1) // 3) + 1

                if motion_type:
                    mot_data.append({
                        "resultado_id": resultado_id,
                        "ejercicio": motion_type,
                        "set": set_number,
                        "data": df,
                        "filename": f"{resultado_id}_{ejercicio}.mot"
                    })
                    print(
                        f"✅ Extracted resultado_id={resultado_id}, ejercicio={motion_type}, set={set_number}")
                else:
                    print(
                        f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")

            except Exception as e:
                print(
                    f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
        else:
            print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

    return mot_data
