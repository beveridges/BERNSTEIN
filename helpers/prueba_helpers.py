from database.db import get_connection
import sqlite3
import os
import re


# def get_next_prueba_contador_id():
#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
#     result = cursor.fetchone()
#     cursor.close()
#     conn.close()
#     return (result[0] or 1000) + 1  # Start from 1001

def get_next_prueba_contador_id(db_choice="SQLite"):
    if db_choice == "SQLite":
        # import sqlite3
        # use your actual path
        db_path = os.path.join(os.path.dirname(
            __file__), ".././sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)  # ✅ FIX: this was missing
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
        result = cursor.fetchone()
        conn.close()
        return (result[0] or 0) + 1
    else:
        import mysql.connector
        conn = mysql.connector.connect(  # add your config here
            host="localhost", user="root", password="", database="your_db")
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
        result = cursor.fetchone()
        conn.close()
        return (result[0] or 0) + 1


def get_next_paciente_prueba_numero(paciente_id, db_choice="SQLite"):
    if db_choice == "MySQL":
        from database.db import get_connection
        conn = get_connection()
        placeholder = "%s"
    else:
        import sqlite3
        db_path = os.path.join(os.path.dirname(
            __file__), "../sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        placeholder = "?"

    cursor = conn.cursor()
    query = f"SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = {placeholder}"
    cursor.execute(query, (paciente_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return (result[0] or 0) + 1


def delete_prueba_by_id(prueba_contador_id, db_choice="SQLite"):
    if db_choice == "MySQL":
        from database.db import get_connection
        conn = get_connection()
        placeholder = "%s"
    else:
        import sqlite3
        db_path = os.path.join(os.path.dirname(
            __file__), "../sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        placeholder = "?"

    cursor = conn.cursor()
    query = f"DELETE FROM Pruebas WHERE prueba_contador_id = {placeholder}"

    try:
        cursor.execute(query, (prueba_contador_id,))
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


# def delete_prueba_by_id(prueba_contador_id, selected_db="sqlite"):
#     import sqlite3
#     from db.db_connections import get_sqlite_connection, get_mysql_connection

#     print("prueba_data contents:", prueba_contador_id)
#     print("delete_prueba_by_id")

#     if selected_db == "mysql":
#         conn = get_mysql_connection()
#     else:
#         conn = get_sqlite_connection()

#     cursor = conn.cursor()
#     query = "DELETE FROM Pruebas WHERE prueba_contador_id = ?"
#     if selected_db == "mysql":
#         query = "DELETE FROM Pruebas WHERE prueba_contador_id = %s"

#     try:
#         cursor.execute(query, (prueba_contador_id,))
#         conn.commit()
#     except Exception as e:
#         print(f"❌ Error deleting prueba_contador_id {prueba_contador_id}: {e}")
#     finally:
#         cursor.close()
#         conn.close()


# def get_next_paciente_prueba_numero(paciente_id):
#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute(
#         "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = %s", (paciente_id,))
#     result = cursor.fetchone()
#     cursor.close()
#     conn.close()
#     return (result[0] or 0) + 1


# def insert_prueba(data):
# def insert_prueba(data, db_choice="SQLite"):
#     conn = get_connection()
#     cursor = conn.cursor()
#     query = (
#         "INSERT INTO Pruebas ("
#         "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
#         "tipo, simetria, hombro_afectado, archivo_medido"
#         ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
#     )
#     values = (
#         data["prueba_contador_id"],
#         data["paciente_id"],
#         data["paciente_prueba_numero"],
#         data["fecha_realizacion"],
#         data["tipo"],
#         data["simetria"],
#         data["hombro_afectado"],
#         data.get("archivo_medido")
#     )
#     cursor.execute(query, values)
#     conn.commit()
#     cursor.close()
#     conn.close()

def insert_prueba(data, db_choice="SQLite"):
    if db_choice == "MySQL":
        from database.db import get_connection
        conn = get_connection()
        placeholder = "%s"
    else:
        db_path = os.path.join(os.path.dirname(
            __file__), ".././sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        placeholder = "?"

    cursor = conn.cursor()

    query = (
        f"INSERT INTO Pruebas ("
        "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
        "tipo, simetria, hombro_afectado, archivo_medido"
        f") VALUES ({', '.join([placeholder] * 8)})"
    )

    values = (
        data["prueba_contador_id"],
        data["paciente_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data.get("archivo_medido")
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()


def get_enum_options(table_name, column_name, db_choice="SQLite"):
    if db_choice == "MySQL":
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT COLUMN_TYPE 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = %s AND COLUMN_NAME = %s AND TABLE_SCHEMA = DATABASE()
        """
        cursor.execute(query, (table_name, column_name))
        result = cursor.fetchone()
        cursor.close()
        conn.close()

        if not result:
            return []

        enum_str = result[0]  # e.g., "enum('A','B','C')"
        options = enum_str.strip("enum()").replace("'", "").split(",")
        return options
    else:
        # Hardcoded fallback values for SQLite
        fallback_enums = {
            ("Pruebas", "tipo"): ["Mover-Levantar", "MOVIMIENTOS NETOS"],
            ("Pruebas", "simetria"): ["Simetría Lateral", "Simetría Bilateral"],
            ("Pruebas", "hombro_afectado"): ["Hombro Derecho", "Hombro Izquierdo", "Hombro Ambos"]
        }
        return fallback_enums.get((table_name, column_name), [])


def update_prueba(data, db_choice="SQLite"):
    if db_choice == "MySQL":
        from database.db import get_connection
        conn = get_connection()
        placeholder = "%s"
    else:
        import sqlite3
        import os
        db_path = os.path.join(os.path.dirname(
            __file__), "../sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        placeholder = "?"

    cursor = conn.cursor()
    query = f"""
        UPDATE Pruebas SET
            paciente_id = {placeholder},
            paciente_prueba_numero = {placeholder},
            fecha_realizacion = {placeholder},
            tipo = {placeholder},
            simetria = {placeholder},
            hombro_afectado = {placeholder},
            archivo_medido = {placeholder}
        WHERE prueba_contador_id = {placeholder}
    """
    cursor.execute(query, (
        data["paciente_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data["archivo_medido"],
        data["prueba_contador_id"]
    ))
    conn.commit()
    conn.close()


# def update_prueba(prueba_contador_id, data, db_choice="SQLite"):
#     if db_choice == "SQLite":
#         import sqlite3
#         conn = sqlite3.connect(
#             "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db")
#         cursor = conn.cursor()
#         cursor.execute("""
#             UPDATE Pruebas
#             SET paciente_id = ?, paciente_prueba_numero = ?, fecha_realizacion = ?, tipo = ?,
#                 simetria = ?, hombro_afectado = ?, archivo_medido = ?
#             WHERE prueba_contador_id = ?
#         """, (
#             data["paciente_id"],
#             data["paciente_prueba_numero"],
#             data["fecha_realizacion"],
#             data["tipo"],
#             data["simetria"],
#             data["hombro_afectado"],
#             data["archivo_medido"],
#             prueba_contador_id
#         ))
#         conn.commit()
#         conn.close()
#     else:
#         import mysql.connector
#         conn = mysql.connector.connect(
#             host="localhost", user="root", password="", database="your_db")
#         cursor = conn.cursor()
#         cursor.execute("""
#             UPDATE Pruebas
#             SET paciente_id = %s, paciente_prueba_numero = %s, fecha_realizacion = %s, tipo = %s,
#                 simetria = %s, hombro_afectado = %s, archivo_medido = %s
#             WHERE prueba_contador_id = %s
#         """, (
#             data["paciente_id"],
#             data["paciente_prueba_numero"],
#             data["fecha_realizacion"],
#             data["tipo"],
#             data["simetria"],
#             data["hombro_afectado"],
#             data["archivo_medido"],
#             prueba_contador_id
#         ))
#         conn.commit()
#         conn.close()


def get_prueba_by_id(prueba_contador_id, db_choice="SQLite"):
    if db_choice == "MySQL":
        from database.db import get_connection
        conn = get_connection()
        placeholder = "%s"
    else:
        import sqlite3
        import os
        db_path = os.path.join(os.path.dirname(
            __file__), "../sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        placeholder = "?"

    cursor = conn.cursor()
    query = f"""
        SELECT prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion,
               tipo, simetria, hombro_afectado, archivo_medido
        FROM Pruebas
        WHERE prueba_contador_id = {placeholder}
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


# def determine_ejercicio_from_filename(file_path):
#     filename = os.path.basename(file_path)
#     # Extract all digits in filename
#     numbers = re.findall(r'\d+', filename)
#     if not numbers:
#         return 0  # no number found

#     last_number = int(numbers[-1])

#     if last_number == 1:
#         return 1  # flexion/extension
#     elif last_number == 2:
#         return 2  # abduction/adduction
#     elif last_number == 3:
#         return 3  # internal/external rotation
#     else:
#         return 0  # unknown


def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
    from database.db import get_connection  # ensure this matches your real import
    import os

    conn = get_connection()
    cursor = conn.cursor()

    for i, file_path in enumerate(uploaded_files, start=1):
        resultado_id = i
        ejercicio = determine_ejercicio_from_filename(file_path)
        frecuencia_muestreo = 60

        if not os.path.isfile(file_path):
            print(f"⚠️ File not found: {file_path}")
            continue

        try:
            with open(file_path, 'rb') as f:
                motion_blob = f.read()

            cursor.execute(
                """
                INSERT INTO PruebaResultados (
                    resultado_id,
                    prueba_contador_id,
                    ejercicio,
                    tipo_movimiento,
                    frecuencia_muestreo,
                    motion_file
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (resultado_id, prueba_contador_id, ejercicio,
                 tipo_movimiento, frecuencia_muestreo, motion_blob)
            )
        except Exception as e:
            print(f"❌ Error processing file {file_path}: {e}")
            continue

    conn.commit()
    cursor.close()
    conn.close()


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     # from helpers.db_helpers import get_connection
#     import os

#     conn = get_connection()
#     cursor = conn.cursor()

#     for i, file_path in enumerate(uploaded_files, start=1):
#         resultado_id = i
#         ejercicio = determine_ejercicio_from_filename(
#             file_path)  # maps filename to 1/2/3
#         frecuencia_muestreo = 60

#         with open(file_path, 'rb') as f:
#             motion_blob = f.read()

#         print(f"Inserting MOT file from: {file_path}")

#         cursor.execute(
#             """
#             INSERT INTO PruebaResultados (
#                 resultado_id,
#                 prueba_contador_id,
#                 ejercicio,
#                 tipo_movimiento,
#                 frecuencia_muestreo,
#                 motion_file
#             ) VALUES (?, ?, ?, ?, ?, ?)
#             """,
#             (resultado_id, prueba_contador_id, ejercicio,
#              tipo_movimiento, frecuencia_muestreo, motion_blob)
#         )

#     conn.commit()
#     cursor.close()
#     conn.close()

# def get_enum_options(table_name, column_name):
#     conn = get_connection()
#     cursor = conn.cursor()

#     query = """
#         SELECT COLUMN_TYPE
#         FROM INFORMATION_SCHEMA.COLUMNS
#         WHERE TABLE_NAME = %s AND COLUMN_NAME = %s AND TABLE_SCHEMA = DATABASE()
#     """
#     cursor.execute(query, (table_name, column_name))
#     result = cursor.fetchone()

#     cursor.close()
#     conn.close()

#     if not result:
#         return []

#     enum_str = result[0]  # e.g., "enum('A','B','C')"
#     options = enum_str.strip("enum()").replace("'", "").split(",")
#     return options
