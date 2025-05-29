from database.db import get_connection
import sqlite3
import os
import re

from config.constants import DEFAULT_FRECUENCIA_MUESTREO

# def get_next_prueba_contador_id():
#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
#     result = cursor.fetchone()
#     cursor.close()
#     conn.close()
#     return (result[0] or 1000) + 1  # Start from 1001

# def get_next_prueba_contador_id(db_choice="SQLite"):
#     if db_choice == "SQLite":
#         # import sqlite3
#         # use your actual path
#         db_path = os.path.join(os.path.dirname(
#             __file__), ".././sqlite/bmcdatabase.db")
#         conn = sqlite3.connect(db_path)  # ✅ FIX: this was missing
#         cursor = conn.cursor()
#         cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
#         result = cursor.fetchone()
#         conn.close()
#         return (result[0] or 0) + 1
#     else:
#         import mysql.connector
#         conn = mysql.connector.connect(  # add your config here
#             host="localhost", user="root", password="", database="your_db")
#         cursor = conn.cursor()
#         cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
#         result = cursor.fetchone()
#         conn.close()
#         return (result[0] or 0) + 1


# def delete_mot_by_resultado_id(prueba_contador_id, resultado_id, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()
#         cursor.execute(
#             """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = ? AND resultado_id = ?
#             """ if db_choice == "SQLite" else
#             """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = %s AND resultado_id = %s
#             """,
#             (prueba_contador_id, resultado_id)
#         )
#         conn.commit()
#     finally:
#         cursor.close()
#         conn.close()


# def delete_mot_by_resultado_id(prueba_contador_id, resultado_id, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()
#         cursor.execute(
#             """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = ? AND resultado_id = ?
#             """ if db_choice == "SQLite" else
#             """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = %s AND resultado_id = %s
#             """,
#             (prueba_contador_id, resultado_id)
#         )
#         conn.commit()
#     finally:
#         cursor.close()
#         conn.close()

# def update_prueba(data, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()
#         query = """
#             UPDATE Pruebas
#             SET paciente_id = ?, paciente_prueba_numero = ?, fecha_realizacion = ?,
#                 tipo = ?, simetria = ?, hombro_afectado = ?, archivo_medido = ?,
#                 responsable_tipo = ?, responsable_id = ?
#             WHERE prueba_contador_id = ?
#         """
#         values = (
#             data["paciente_id"],
#             data["paciente_prueba_numero"],
#             data["fecha_realizacion"],
#             data["tipo"],
#             data["simetria"],
#             data["hombro_afectado"],
#             data["archivo_medido"],
#             data["responsable_tipo"],
#             data["responsable_id"],
#             data["prueba_contador_id"]
#         )
#         cursor.execute(query, values)
#         conn.commit()
#     finally:
#         cursor.close()
#         conn.close()

def update_prueba(data, db_choice="SQLite"):
    from database.db import get_connection

    conn = get_connection(db_choice)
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


# def delete_mot_by_resultado_id(prueba_contador_id, resultado_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)

#     try:
#         cursor = conn.cursor()
#         print(
#             f"💣 DELETE attempt: prueba_contador_id={prueba_contador_id}, resultado_id={resultado_id}")

#         sql = """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = ? AND resultado_id = ?
#         """
#         cursor.execute(sql, (prueba_contador_id, resultado_id))
#         print(f"✅ DELETE executed. Rows affected: {cursor.rowcount}")
#         conn.commit()

#     except Exception as e:
#         print(f"❌ Error during DELETE: {e}")

#     finally:
#         cursor.close()
#         conn.close()


def get_all_entidad_contratante(db_choice="SQLite"):
    conn = get_connection(db_choice)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM Entidades" if db_choice == "SQLite" else
            "SELECT * FROM Entidades"
        )
        results = cursor.fetchall()
        if db_choice == "SQLite":
            return [dict(row) for row in results]
        return results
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


def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
    conn = get_connection(db_choice)
    inserted_ids = []

    try:
        cursor = conn.cursor()

        for _, ejercicio, binary_blob, file_path in uploaded_files:
            # ✅ Dynamically assign resultado_id
            resultado_id = get_next_resultado_id(cursor, prueba_contador_id)

            cursor.execute(
                """
                INSERT INTO PruebaResultados (
                    resultado_id, prueba_contador_id, ejercicio,
                    tipo_movimiento, frecuencia_muestreo,
                    motion_file, file_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """ if db_choice == "SQLite" else
                """
                INSERT INTO PruebaResultados (
                    resultado_id, prueba_contador_id, ejercicio,
                    tipo_movimiento, frecuencia_muestreo,
                    motion_file, file_path
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    resultado_id,
                    prueba_contador_id,
                    ejercicio,
                    tipo_movimiento,
                    DEFAULT_FRECUENCIA_MUESTREO,
                    binary_blob,
                    file_path
                )
            )

            inserted_ids.append(resultado_id)

        conn.commit()
        return inserted_ids

    finally:
        cursor.close()
        conn.close()


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     inserted_ids = []

#     try:
#         cursor = conn.cursor()

#         for i, (_, ejercicio, binary_blob, file_path) in enumerate(uploaded_files):
#             resultado_id = i + 1  # ✅ Always start from 1 per test
#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     resultado_id, prueba_contador_id, ejercicio,
#                     tipo_movimiento, frecuencia_muestreo,
#                     motion_file, file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 INSERT INTO PruebaResultados (
#                     resultado_id, prueba_contador_id, ejercicio,
#                     tipo_movimiento, frecuencia_muestreo,
#                     motion_file, file_path
#                 ) VALUES (%s, %s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     resultado_id,
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     DEFAULT_FRECUENCIA_MUESTREO,
#                     binary_blob,
#                     file_path
#                 )
#             )
#             inserted_ids.append(resultado_id)

#         conn.commit()
#         return inserted_ids

#     finally:
#         cursor.close()
#         conn.close()


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     inserted_ids = []

#     try:
#         cursor = conn.cursor()
#         for _, ejercicio, binary_blob, file_path in uploaded_files:
#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id, ejercicio, tipo_movimiento,
#                     frecuencia_muestreo, motion_file, file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id, ejercicio, tipo_movimiento,
#                     frecuencia_muestreo, motion_file, file_path
#                 ) VALUES (%s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     DEFAULT_FRECUENCIA_MUESTREO,
#                     binary_blob,
#                     file_path
#                 )
#             )
#             inserted_ids.append(cursor.lastrowid)

#         conn.commit()
#         print(
#             f"✅ Inserted {len(inserted_ids)} .mot files with IDs: {inserted_ids}")
#         return inserted_ids

#     except Exception as e:
#         print(f"❌ Failed to insert .mot files: {e}")
#         return []

#     finally:
#         cursor.close()
#         conn.close()


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()
#         for _, ejercicio, binary_blob, file_path in uploaded_files:
#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id, ejercicio, tipo_movimiento,
#                     frecuencia_muestreo, motion_file, file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id, ejercicio, tipo_movimiento,
#                     frecuencia_muestreo, motion_file, file_path
#                 ) VALUES (%s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     DEFAULT_FRECUENCIA_MUESTREO,  # typically 60
#                     binary_blob,
#                     file_path
#                 )
#             )
#         conn.commit()
#         print(f"✅ Inserted {len(uploaded_files)} .mot file(s)")
#     except Exception as e:
#         print(f"❌ Failed to insert .mot files: {e}")
#     finally:
#         cursor.close()
#         conn.close()


def delete_all_mot_for_prueba(prueba_contador_id, db_choice="SQLite"):
    conn = get_connection(db_choice)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM PruebaResultados WHERE prueba_contador_id = ?
            """ if db_choice == "SQLite" else
            """
            DELETE FROM PruebaResultados WHERE prueba_contador_id = %s
            """,
            (prueba_contador_id,)
        )
        conn.commit()
        print(f"✅ Deleted all .mot files for prueba {prueba_contador_id}")
    finally:
        cursor.close()
        conn.close()


def delete_mot_by_resultado_id(prueba_contador_id, resultado_id, db_choice="SQLite"):
    from database.db import get_connection
    conn = get_connection(db_choice)
    try:
        cursor = conn.cursor()
        print(
            f"💣 DELETE attempt: prueba_contador_id={prueba_contador_id}, resultado_id={resultado_id}")
        cursor.execute(
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = ? AND resultado_id = ?
            """ if db_choice == "SQLite" else
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = %s AND resultado_id = %s
            """,
            (prueba_contador_id, resultado_id)
        )
        conn.commit()
    except Exception as e:
        print(f"❌ DELETE FAILED: {e}")
    finally:
        cursor.close()
        conn.close()


def delete_mot_by_path(prueba_contador_id, file_path, db_choice="SQLite"):
    conn = get_connection(db_choice)
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = ? AND file_path = ?
            """ if db_choice == "SQLite" else
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = %s AND file_path = %s
            """,
            (prueba_contador_id, file_path)
        )

        conn.commit()

    finally:
        cursor.close()
        conn.close()


def get_next_prueba_contador_id(conn=None, db_choice="SQLite"):
    own_conn = False
    if conn is None:
        conn = get_connection(db_choice)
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


def get_next_paciente_prueba_numero(paciente_id, conn=None, db_choice="SQLite"):
    own_conn = False
    cursor = None

    if conn is None:
        conn = get_connection(db_choice)
        own_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = ?"
            if db_choice == "SQLite"
            else "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = %s",
            (paciente_id,)
        )
        result = cursor.fetchone()
        return (result[0] or 0) + 1
    finally:
        if cursor:
            cursor.close()
        if own_conn:
            conn.close()


# def get_next_paciente_prueba_numero(paciente_id, db_choice="SQLite"):
#     if db_choice == "MySQL":
#         from database.db import get_connection
#         conn = get_connection()
#         placeholder = "%s"
#     else:
#         import sqlite3
#         db_path = os.path.join(os.path.dirname(
#             __file__), "../sqlite/bmcdatabase.db")
#         conn = sqlite3.connect(db_path)
#         placeholder = "?"

#     cursor = conn.cursor()
#     query = f"SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = {placeholder}"
#     cursor.execute(query, (paciente_id,))
#     result = cursor.fetchone()
#     cursor.close()
#     conn.close()
#     return (result[0] or 0) + 1

# def delete_prueba_by_id(prueba_contador_id, db_choice="SQLite"):
#     print(f"🔥 DELETING Prueba {prueba_contador_id}")

#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     placeholder = "?" if db_choice == "SQLite" else "%s"

#     cursor = conn.cursor()
#     query = f"DELETE FROM Pruebas WHERE prueba_contador_id = {placeholder}"

#     try:
#         cursor.execute(query, (prueba_contador_id,))
#         conn.commit()
#         print(f"✅ Deleted prueba_contador_id {prueba_contador_id}")
#     except Exception as e:
#         print(f"❌ Error deleting prueba_contador_id {prueba_contador_id}: {e}")
#     finally:
#         cursor.close()
#         conn.close()


def delete_prueba_by_id(prueba_contador_id, db_choice="SQLite"):
    print(f"🔥 DELETING Prueba {prueba_contador_id}")

    from database.db import get_connection
    conn = get_connection(db_choice)
    placeholder = "?" if db_choice == "SQLite" else "%s"

    cursor = conn.cursor()

    # ✅ Confirm foreign key enforcement is ON
    cursor.execute("PRAGMA foreign_keys")
    is_on = cursor.fetchone()[0]
    print(f"🔍 Foreign keys enabled? {is_on}")
    if not is_on:
        raise RuntimeError(
            "❌ Foreign keys are NOT enforced — cascade delete will NOT work.")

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


# def delete_prueba_by_id(prueba_contador_id, db_choice="SQLite"):
#     print(f"🔥 DELETING Prueba {prueba_contador_id}")

#     if db_choice == "MySQL":
#         from database.db import get_connection
#         conn = get_connection()
#         placeholder = "%s"
#     else:
#         import sqlite3
#         db_path = os.path.join(os.path.dirname(
#             __file__), "../sqlite/bmcdatabase.db")
#         conn = sqlite3.connect(db_path)
#         placeholder = "?"

#     cursor = conn.cursor()
#     query = f"DELETE FROM Pruebas WHERE prueba_contador_id = {placeholder}"

#     try:
#         cursor.execute(query, (prueba_contador_id,))
#         conn.commit()
#         print(f"✅ Deleted prueba_contador_id {prueba_contador_id}")
#     except Exception as e:
#         print(f"❌ Error deleting prueba_contador_id {prueba_contador_id}: {e}")
#     finally:
#         cursor.close()
#         conn.close()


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

    # query = (
    #     f"INSERT INTO Pruebas ("
    #     "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
    #     "tipo, simetria, hombro_afectado, archivo_medido"
    #     f") VALUES ({', '.join([placeholder] * 8)})"
    # )

    query = (
        f"INSERT INTO Pruebas ("
        "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
        "tipo, simetria, hombro_afectado, archivo_medido, responsable_tipo, responsable_id"
        f") VALUES ({', '.join([placeholder] * 10)})"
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

    # values = (
    #     data["prueba_contador_id"],
    #     data["paciente_id"],
    #     data["paciente_prueba_numero"],
    #     data["fecha_realizacion"],
    #     data["tipo"],
    #     data["simetria"],
    #     data["hombro_afectado"],
    #     data.get("archivo_medido")
    # )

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
        db_path = os.path.join(os.path.dirname(
            __file__), ".././sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        placeholder = "?"

    cursor = conn.cursor()

    query = (
        f"UPDATE Pruebas SET "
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


# def update_prueba(data, db_choice="SQLite"):
#     if db_choice == "MySQL":
#         from database.db import get_connection
#         conn = get_connection()
#         placeholder = "%s"
#     else:
#         import sqlite3
#         import os
#         db_path = os.path.join(os.path.dirname(
#             __file__), "../sqlite/bmcdatabase.db")
#         conn = sqlite3.connect(db_path)
#         placeholder = "?"

#     cursor = conn.cursor()
#     query = f"""
#         UPDATE Pruebas SET
#             paciente_id = {placeholder},
#             paciente_prueba_numero = {placeholder},
#             fecha_realizacion = {placeholder},
#             tipo = {placeholder},
#             simetria = {placeholder},
#             hombro_afectado = {placeholder},
#             archivo_medido = {placeholder}
#         WHERE prueba_contador_id = {placeholder}
#     """
#     cursor.execute(query, (
#         data["paciente_id"],
#         data["paciente_prueba_numero"],
#         data["fecha_realizacion"],
#         data["tipo"],
#         data["simetria"],
#         data["hombro_afectado"],
#         data["archivo_medido"],
#         data["prueba_contador_id"]
#     ))
#     conn.commit()
#     conn.close()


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

# def get_mot_files_for_prueba(prueba_contador_id, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#         ORDER BY resultado_id
#     """, (prueba_contador_id,))
#     return cursor.fetchall()


# def get_mot_files_for_prueba(prueba_contador_id, db_choice="SQLite"):
#     from database.db import get_connection

#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file, file_path
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#         ORDER BY resultado_id
#     """, (prueba_contador_id,))

#     results = cursor.fetchall()
#     conn.close()
#     return results


# def get_mot_files_for_prueba(prueba_contador_id, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     cursor.execute(
#         """
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#         """,
#         (prueba_contador_id,)
#     )
#     rows = cursor.fetchall()

#     conn.close()

#     return [
#         (row[0], row[1], row[2], None)
#         for row in rows
#     ]

    # return [
    #     (row["resultado_id"], row["ejercicio"], row["motion_file"], None)
    #     for row in rows
    # ]


def get_mot_files_for_prueba(prueba_contador_id, db_choice="SQLite"):
    from database.db import get_connection
    conn = get_connection(db_choice)

    # ✅ Add row factory for named column access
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


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     from database.db import get_connection  # ensure this matches your real import
#     import os

#     conn = get_connection()
#     cursor = conn.cursor()

#     for i, file_path in enumerate(uploaded_files, start=1):
#         resultado_id = i
#         ejercicio = determine_ejercicio_from_filename(file_path)
#         frecuencia_muestreo = 60

#         if not os.path.isfile(file_path):
#             print(f"⚠️ File not found: {file_path}")
#             continue

#         try:
#             with open(file_path, 'rb') as f:
#                 motion_blob = f.read()

#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     resultado_id,
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file
#                 ) VALUES (?, ?, ?, ?, ?, ?)
#                 """,
#                 (resultado_id, prueba_contador_id, ejercicio,
#                  tipo_movimiento, frecuencia_muestreo, motion_blob)
#             )
#         except Exception as e:
#             print(f"❌ Error processing file {file_path}: {e}")
#             continue

#     conn.commit()
#     cursor.close()
#     conn.close()

    # def parse_motion_file(blob):
    #     """
    #     Extract sampling frequency from a .mot file blob if possible.
    #     Currently returns None. Extend this if needed.
    #     """
    #     try:
    #         text = blob.decode("utf-8", errors="ignore")
    #         for line in text.splitlines():
    #             if "frequency" in line.lower():
    #                 tokens = line.split()
    #                 for token in tokens:
    #                     try:
    #                         return float(token)
    #                     except ValueError:
    #                         continue
    #     except Exception as e:
    #         print(f"⚠️ Failed to parse .mot file: {e}")
    #     return None


def parse_motion_file(blob):
    """
    Returns the global default frequency.
    Does not scan file contents.
    """
    return DEFAULT_FRECUENCIA_MUESTREO


# def parse_motion_file(blob):
#     try:
#         text = blob.decode("utf-8", errors="ignore")
#         print("----- .mot file content preview -----")
#         print(text[:500])  # show first 500 characters
#         for line in text.splitlines():
#             if "frequency" in line.lower():
#                 for token in line.split():
#                     try:
#                         return float(token)
#                     except ValueError:
#                         continue
#     except Exception as e:
#         print(f"⚠️ Failed to parse .mot file: {e}")
#     return None


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     import os
#     from database.db import get_connection
#     # from helpers.motion_parser import parse_motion_file

#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     for i, file_data in enumerate(uploaded_files, start=1):
#         # Support both old (file_path, binary) and new (ejercicio, binary, path)
#         if len(file_data) == 2:
#             file_path, motion_blob = file_data
#             ejercicio = os.path.basename(file_path).replace(".mot", "")
#         elif len(file_data) == 3:
#             ejercicio, motion_blob, file_path = file_data
#         else:
#             print(f"❌ Unexpected uploaded file format: {file_data}")
#             continue

#         # Try to parse .mot to extract sampling frequency if available
#         frecuencia_muestreo = None
#         try:
#             frecuencia_muestreo = parse_motion_file(motion_blob)
#         except Exception as e:
#             print(
#                 f"⚠️ Could not parse sampling frequency from {file_path}: {e}")

#         resultado_id = i  # 1–9 per prueba_contador_id

#         cursor.execute(
#             """
#             INSERT INTO PruebaResultados (
#                 resultado_id,
#                 prueba_contador_id,
#                 ejercicio,
#                 tipo_movimiento,
#                 frecuencia_muestreo,
#                 motion_file,
#                 file_path
#             ) VALUES (?, ?, ?, ?, ?, ?, ?)
#             """,
#             (
#                 resultado_id,
#                 prueba_contador_id,
#                 ejercicio,
#                 tipo_movimiento,
#                 frecuencia_muestreo,
#                 motion_blob,
#                 file_path
#             )
#         )

#     cursor.close()
#     conn.commit()
#     conn.close()

# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     import os
#     from helpers.prueba_helpers import parse_motion_file  # Make sure this exists

#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()

#         for i, file_data in enumerate(uploaded_files, start=1):
#             if len(file_data) == 2:
#                 file_path, motion_blob = file_data
#                 ejercicio = os.path.basename(file_path).replace(".mot", "")
#             elif len(file_data) == 3:
#                 ejercicio, motion_blob, file_path = file_data
#             else:
#                 print(f"❌ Unexpected uploaded file format: {file_data}")
#                 continue

#             frecuencia_muestreo = None
#             try:
#                 frecuencia_muestreo = parse_motion_file(motion_blob)
#                 if frecuencia_muestreo is None:
#                     frecuencia_muestreo = DEFAULT_FRECUENCIA_MUESTREO
#             except Exception as e:
#                 print(f"⚠️ Could not parse sampling frequency: {e}")

#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     resultado_id,
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file,
#                     file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?, ?)
#                 """,
#                 (
#                     i,  # resultado_id
#                     prueba_contador_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_blob,
#                     file_path
#                 )
#             )

#         conn.commit()
#     finally:
#         cursor.close()
#         conn.close()


# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     from database.db import get_connection
#     from config.constants import DEFAULT_FRECUENCIA_MUESTREO  # or hardcode if needed

#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()

#         for i, file_entry in enumerate(uploaded_files, start=1):
#             # Unpack the 4-tuple: (resultado_id or None), ejercicio, binary, file_path
#             _, ejercicio, binary, file_path = file_entry

#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id,
#                     resultado_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file,
#                     file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id,
#                     resultado_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file,
#                     file_path
#                 ) VALUES (%s, %s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     prueba_contador_id,
#                     i,  # assign new resultado_id starting at 1
#                     ejercicio,
#                     tipo_movimiento,
#                     DEFAULT_FRECUENCIA_MUESTREO,
#                     binary,
#                     file_path
#                 )
#             )

#         conn.commit()
#     except Exception as e:
#         print(f"❌ insert_mot_results failed: {e}")
#     finally:
#         cursor.close()
#         conn.close()

# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     from database.db import get_connection
#     from config.constants import DEFAULT_FRECUENCIA_MUESTREO
#     import os

#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()

#         for i, file_entry in enumerate(uploaded_files, start=1):
#             if len(file_entry) == 4:
#                 _, ejercicio, binary, file_path = file_entry
#             elif len(file_entry) == 3:
#                 ejercicio, binary, file_path = file_entry
#             elif len(file_entry) == 2:
#                 ejercicio, binary = file_entry
#                 file_path = None
#             else:
#                 print(
#                     f"⚠️ Unexpected format for uploaded file entry: {file_entry}")
#                 continue

#             # Ensure we store only the full absolute path
#             full_path = os.path.abspath(file_path) if file_path else None

#             print(
#                 f"💾 Inserting MOT: ejercicio={ejercicio}, resultado_id={i}, path={full_path}")

#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id,
#                     resultado_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file,
#                     file_path
#                 ) VALUES (?, ?, ?, ?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 INSERT INTO PruebaResultados (
#                     prueba_contador_id,
#                     resultado_id,
#                     ejercicio,
#                     tipo_movimiento,
#                     frecuencia_muestreo,
#                     motion_file,
#                     file_path
#                 ) VALUES (%s, %s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     prueba_contador_id,
#                     i,
#                     ejercicio,
#                     tipo_movimiento,
#                     DEFAULT_FRECUENCIA_MUESTREO,
#                     binary,
#                     full_path
#                 )
#             )

#         conn.commit()
#     except Exception as e:
#         print(f"❌ insert_mot_results failed: {e}")
#     finally:
#         cursor.close()
#         conn.close()

# def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     try:
#         cursor = conn.cursor()
#         for _, ejercicio, binary_blob, file_path in uploaded_files:
#             cursor.execute(
#                 """
#                 INSERT INTO PruebaResultados (prueba_contador_id, ejercicio, motion_file, file_path)
#                 VALUES (?, ?, ?, ?)
#                 """ if db_choice == "SQLite" else
#                 """
#                 """
#                 INSERT INTO PruebaResultados(prueba_contador_id, ejercicio, motion_file, file_path)
#                 VALUES (% s, % s, % s, % s)
#                 """,
#                 (prueba_contador_id, ejercicio, binary_blob, file_path)
#             )
#         conn.commit()
#         print(f"✅ Saved {len(uploaded_files)} .mot file(s) to DB.")
#     except Exception as e:
#         print(f"❌ Failed to save .mot files: {e}")
#     finally:
#         cursor.close()
#         conn.close()


# def get_all_entidad_contratante():
#     import sqlite3
#     import os
#     db_path = os.path.join(os.path.dirname(__file__),
#                            "../sqlite/bmcdatabase.db")
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT entidad_id, nombre, nit, direccion, telefono, correo_electronico,
#                numero_de_contrato, fecha_del_contrato
#         FROM EntidadContratante
#     """)
#     rows = cursor.fetchall()
#     conn.close()
#     return rows


# def get_prueba_metadata(prueba_contador_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     conn.row_factory = sqlite3.Row
#     cursor = conn.cursor()

#     # Get Prueba + Paciente data
#     cursor.execute("""
#         SELECT p.*,
#                pa.nombre, pa.apellido_1, pa.apellido_2, pa.genero, pa.cedula,
#                pa.consentimiento_informado, pa.updated_at
#         FROM Pruebas p
#         JOIN Pacientes pa ON pa.paciente_id = p.paciente_id
#         WHERE p.prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     prueba = cursor.fetchone()
#     if not prueba:
#         conn.close()
#         return {
#             "responsable_tipo": "",  # prevent crashing downstream
#         }

#     meta = dict(prueba)

#     # Always define default keys for safety
#     meta.setdefault("responsable_nombre", "")
#     meta.setdefault("responsable_correo", "")
#     meta.setdefault("responsable_contrato", "")
#     meta.setdefault("responsable_fecha_contrato", "")
#     meta.setdefault("responsable_direccion", "")
#     meta.setdefault("responsable_telefono", "")
#     meta.setdefault("responsable_tipo", "")
#     meta.setdefault("responsable_especialidad", "")

#     # Lookup from Responsables table
#     responsable_id = prueba["responsable_id"]
#     if responsable_id:
#         cursor.execute("""
#             SELECT nombre, correo, numero_contrato, fecha_contrato,
#                    direccion, telefono, tipo, especialidad
#             FROM Responsables
#             WHERE responsable_id = ?
#         """, (responsable_id,))
#         responsable = cursor.fetchone()
#         if responsable:
#             meta.update({
#                 "responsable_nombre": responsable["nombre"],
#                 "responsable_correo": responsable["correo"],
#                 "responsable_contrato": responsable["numero_contrato"],
#                 "responsable_fecha_contrato": responsable["fecha_contrato"],
#                 "responsable_direccion": responsable["direccion"],
#                 "responsable_telefono": responsable["telefono"],
#                 "responsable_tipo": responsable["tipo"],
#                 "responsable_especialidad": responsable["especialidad"]
#             })
#         else:
#             print(f"⚠️ Responsable not found for ID {responsable_id}")
#     else:
#         print("⚠️ No responsable assigned for this prueba.")

#     conn.close()
#     return meta

def get_prueba_metadata(prueba_contador_id, db_choice="SQLite"):
    from database.db import get_connection
    conn = get_connection(db_choice)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get Prueba + Paciente data
    cursor.execute("""
        SELECT p.*,
               pa.nombre, pa.apellido_1, pa.apellido_2, pa.genero, pa.cedula,
               pa.consentimiento_informado, pa.updated_at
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
            # <== ADD THIS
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
    # tipo = meta.get("responsable_tipo", "").lower()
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

# def build_report_replacements(meta):
#     return {
#         "nombre": meta.get("nombre", ""),
#         "apellido_1": meta.get("apellido_1", ""),
#         "apellido_2": meta.get("apellido_2", ""),
#         "cedula": meta.get("cedula", ""),
#         "genero": meta.get("genero", ""),
#         "consentimiento_informado": "Sí" if meta.get("consentimiento_informado") == 1 else "No",
#         "updated_at": meta.get("updated_at", ""),

#         "prueba_contador_id": meta.get("prueba_contador_id", ""),
#         "paciente_prueba_numero": meta.get("paciente_prueba_numero", ""),
#         "tipo": meta.get("tipo", ""),
#         "simetria": meta.get("simetria", ""),
#         "hombro_afectado": meta.get("hombro_afectado", ""),
#         "fecha_realizacion": meta.get("fecha_realizacion", ""),

#         "responsable_nombre": meta.get("responsable_nombre", ""),
#         "responsable_correo": meta.get("responsable_correo", ""),
#         "responsable_contrato": meta.get("responsable_contrato", ""),
#         "responsable_fecha_contrato": meta.get("responsable_fecha_contrato", ""),
#         "responsable_direccion": meta.get("responsable_direccion", ""),
#         "responsable_telefono": meta.get("responsable_telefono", ""),
#         "responsable_tipo": meta.get("responsable_tipo", ""),
#         "responsable_especialidad": meta.get("responsable_especialidad", ""),
#     }


# def get_prueba_metadata(prueba_contador_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     conn.row_factory = sqlite3.Row
#     cursor = conn.cursor()

#     # Get prueba-level info
#     cursor.execute("""
#         SELECT p.*, pa.nombre, pa.apellido_1, pa.apellido_2, pa.genero, pa.cedula,
#                pa.consentimiento_informado, pa.updated_at,
#                pa.pedido_contrato_no
#         FROM Pruebas p
#         JOIN Pacientes pa ON pa.paciente_id = p.paciente_id
#         WHERE p.prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     prueba = cursor.fetchone()
#     if not prueba:
#         conn.close()
#         return {}

#     meta = dict(prueba)

#     # Fetch Responsable info
#     if prueba["responsable_id"]:
#         cursor.execute("""
#             SELECT nombre, correo, numero_contrato, fecha_contrato,
#                    direccion, telefono, tipo, especialidad
#             FROM Responsables
#             WHERE responsable_id = ?
#         """, (prueba["responsable_id"],))
#         row = cursor.fetchone()
#         if row:
#             meta.update({
#                 "responsable_nombre": row["nombre"],
#                 "responsable_correo": row["correo"],
#                 "responsable_contrato": row["numero_contrato"],
#                 "responsable_fecha_contrato": row["fecha_contrato"],
#                 "responsable_direccion": row["direccion"],
#                 "responsable_telefono": row["telefono"],
#                 "responsable_tipo": row["tipo"],
#                 "responsable_especialidad": row["especialidad"],
#             })

#     conn.close()
#     return meta


# def build_report_replacements(meta):
#     return {
#         "{{responsable_nombre}}": meta.get("responsable_nombre", ""),
#         "{{responsable_correo}}": meta.get("responsable_correo", ""),
#         "{{responsable_contrato}}": meta.get("responsable_contrato", ""),
#         "{{responsable_fecha_contrato}}": meta.get("responsable_fecha_contrato", ""),
#         "{{responsable_direccion}}": meta.get("responsable_direccion", ""),
#         "{{responsable_telefono}}": meta.get("responsable_telefono", ""),
#         "{{responsable_tipo}}": meta.get("responsable_tipo", ""),
#         "{{responsable_especialidad}}": meta.get("responsable_especialidad", ""),
#     }


# def get_prueba_metadata(prueba_contador_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     conn.row_factory = sqlite3.Row
#     cursor = conn.cursor()

#     # Get prueba metadata
#     cursor.execute("""
#         SELECT prueba_contador_id, paciente_id, paciente_prueba_numero,
#                fecha_realizacion, tipo, simetria, hombro_afectado,
#                responsable_tipo, responsable_id
#         FROM Pruebas
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     prueba = cursor.fetchone()
#     if not prueba:
#         return {}

#     meta = dict(prueba)

#     # Fetch responsible party details
#     if prueba["responsable_tipo"] == "entidad":
#         cursor.execute("""
#             SELECT nombre, correo_electronico, numero_de_contrato, fecha_del_contrato
#             FROM EntidadContratante
#             WHERE entidad_id = ?
#         """, (prueba["responsable_id"],))
#         row = cursor.fetchone()
#         if row:
#             meta.update({
#                 "entidad_nombre": row[0],
#                 "entidad_correo": row[1],
#                 "entidad_contrato": row[2],
#                 "entidad_fecha_contrato": row[3]
#             })
#     elif prueba["responsable_tipo"] == "medico":
#         cursor.execute("""
#             SELECT nombre, correo_electronico
#             FROM ProfesionalTratanteMedico
#             WHERE medico_id = ?
#         """, (prueba["responsable_id"],))
#         row = cursor.fetchone()
#         if row:
#             meta.update({
#                 "medico_nombre": row[0],
#                 "medico_correo": row[1]
#             })

#     conn.close()
#     return meta


# def get_prueba_metadata(prueba_contador_id, db_choice="SQLite"):
#     conn = get_connection(db_choice)
#     conn.row_factory = sqlite3.Row
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT
#             prueba_contador_id, paciente_prueba_numero,
#             simetria, hombro_afectado, fecha_realizacion
#         FROM Pruebas
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     row = cursor.fetchone()
#     conn.close()

#     return dict(row) if row else {}


def get_all_profesionales_medicos(db_choice="SQLite"):
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__),
                           "../sqlite/bmcdatabase.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    return cursor.fetchall()


def get_medico_entidad_combo_options(db_choice="SQLite"):
    from database.db import get_connection

    conn = get_connection(db_choice)
    cursor = conn.cursor()

    options = []

    # Load Entidades
    cursor.execute("SELECT entidad_id, nombre FROM EntidadContratante")
    for entidad_id, nombre in cursor.fetchall():
        label = f"[Entidad] {nombre} | ID: {entidad_id}"
        value = f"entidad:{entidad_id}"
        options.append((label, value))

    # # Load Médicos
    # cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    # medicos = cursor.fetchall()
    # print(f"👨‍⚕️ Médicos found: {len(medicos)}")
    # for medico_id, nombre in medicos:
    #     label = f"[Médico] {nombre} | ID: {medico_id}"
    #     value = f"medico:{medico_id}"
    #     options.append((label, value))

    # Load Médicos
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    for medico_id, nombre in cursor.fetchall():
        label = f"[Médico] {nombre} | ID: {medico_id}"
        value = f"medico:{medico_id}"
        options.append((label, value))

    conn.close()
    return options


def get_all_responsables(db_choice="SQLite"):
    from database.db import get_connection

    conn = get_connection(db_choice)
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


def get_responsable_by_id(responsable_id, db_choice="SQLite"):
    from database.db import get_connection
    conn = get_connection(db_choice)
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
