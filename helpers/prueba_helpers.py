from database.db import get_connection

def get_next_prueba_contador_id():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return (result[0] or 1000) + 1  # Start from 1001

def get_next_paciente_prueba_numero(paciente_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = %s", (paciente_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return (result[0] or 0) + 1

def insert_prueba(data):
    conn = get_connection()
    cursor = conn.cursor()
    query = (
        "INSERT INTO Pruebas ("
        "prueba_contador_id, paciente_id, paciente_prueba_numero, fecha_realizacion, "
        "tipo, simetria, hombro_afectado, archivo_medido"
        ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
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
