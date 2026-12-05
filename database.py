from typing import List, Optional
import pymssql
from config import DB_NAME, DB_PASSWORD, DB_SERVER, DB_USER
from estructuras.modelos import AccionMedica, Paciente


class GestorBaseDatos:
    def obtener_conexion(self):
        return pymssql.connect(
            server=DB_SERVER,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            as_dict=True,
        )

    def cargar_pacientes(self) -> List[Paciente]:
        pacientes = []
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id_expediente, nombre, edad, nivel_gravedad, diagnostico, estado "
                "FROM dbo.Pacientes"
            )
            for fila in cursor.fetchall():
                pacientes.append(
                    Paciente(
                        id_expediente=int(fila["id_expediente"]),
                        nombre=str(fila["nombre"]),
                        edad=int(fila["edad"]),
                        nivel_gravedad=int(fila["nivel_gravedad"]),
                        diagnostico=str(fila["diagnostico"]),
                        estado=str(fila["estado"]),
                    )
                )
        return pacientes

    def guardar_paciente(self, paciente: Paciente) -> None:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO dbo.Pacientes "
                "(id_expediente, nombre, edad, nivel_gravedad, diagnostico, estado) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    paciente.id_expediente,
                    paciente.nombre,
                    paciente.edad,
                    paciente.nivel_gravedad,
                    paciente.diagnostico,
                    paciente.estado,
                ),
            )
            conn.commit()

    def actualizar_paciente(self, paciente: Paciente) -> None:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dbo.Pacientes "
                "SET nombre = %s, edad = %s, nivel_gravedad = %s, diagnostico = %s, estado = %s "
                "WHERE id_expediente = %s",
                (
                    paciente.nombre,
                    paciente.edad,
                    paciente.nivel_gravedad,
                    paciente.diagnostico,
                    paciente.estado,
                    paciente.id_expediente,
                ),
            )
            conn.commit()

    def actualizar_estado_paciente(self, id_expediente: int, nuevo_estado: str) -> None:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dbo.Pacientes SET estado = %s WHERE id_expediente = %s",
                (nuevo_estado, id_expediente),
            )
            conn.commit()

    def cargar_camas(self) -> List[dict]:
        camas = []
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT piso, especialidad_idx, especialidad_nombre, id_expediente "
                "FROM dbo.Camas"
            )
            for fila in cursor.fetchall():
                camas.append(
                    {
                        "piso": int(fila["piso"]),
                        "especialidad_idx": int(fila["especialidad_idx"]),
                        "especialidad_nombre": str(fila["especialidad_nombre"]),
                        "id_expediente": (
                            int(fila["id_expediente"])
                            if fila["id_expediente"] is not None
                            else None
                        ),
                    }
                )
        return camas

    def actualizar_cama(
        self, piso: int, especialidad_idx: int, id_expediente: Optional[int]
    ) -> None:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dbo.Camas SET id_expediente = %s "
                "WHERE piso = %s AND especialidad_idx = %s",
                (id_expediente, piso, especialidad_idx),
            )
            conn.commit()

    def cargar_acciones_activas(self) -> List[AccionMedica]:
        acciones = []
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id_accion, id_expediente, tipo, descripcion, fecha_hora "
                "FROM dbo.HistorialAcciones WHERE activa = 1"
            )
            for fila in cursor.fetchall():
                acciones.append(
                    AccionMedica(
                        id_accion=int(fila["id_accion"]),
                        id_expediente=int(fila["id_expediente"]),
                        tipo=str(fila["tipo"]),
                        descripcion=str(fila["descripcion"]),
                        fecha_hora=str(fila["fecha_hora"]),
                    )
                )
        return acciones

    def guardar_accion(self, accion: AccionMedica) -> int:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO dbo.HistorialAcciones "
                "(id_expediente, tipo, descripcion, fecha_hora, activa) "
                "OUTPUT INSERTED.id_accion "
                "VALUES (%s, %s, %s, %s, 1)",
                (
                    accion.id_expediente,
                    accion.tipo,
                    accion.descripcion,
                    accion.fecha_hora,
                ),
            )
            nuevo_id = int(cursor.fetchone()["id_accion"])
            conn.commit()
            return nuevo_id

    def desactivar_accion(self, id_accion: int) -> None:
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dbo.HistorialAcciones SET activa = 0 WHERE id_accion = %s",
                (id_accion,),
            )
            conn.commit()
