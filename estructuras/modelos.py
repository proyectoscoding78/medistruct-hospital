from dataclasses import dataclass
from typing import Optional


@dataclass
class Paciente:
    """Registro (@dataclass) que modela el expediente clínico de un paciente."""
    id_expediente: int
    nombre: str
    edad: int
    nivel_gravedad: int       # 1 (Leve) a 5 (Crítico)
    diagnostico: str
    estado: str = "Activo"    # "Activo" o "Cerrado"

    def etiqueta_gravedad(self) -> str:
        etiquetas = {
            1: "1 - Leve",
            2: "2 - Moderado",
            3: "3 - Urgente",
            4: "4 - Muy Urgente",
            5: "5 - Crítico",
        }
        return etiquetas.get(self.nivel_gravedad, str(self.nivel_gravedad))

    def to_dict(self) -> dict:
        return {
            "id_expediente": self.id_expediente,
            "nombre": self.nombre,
            "edad": self.edad,
            "nivel_gravedad": self.nivel_gravedad,
            "gravedad_texto": self.etiqueta_gravedad(),
            "diagnostico": self.diagnostico,
            "estado": self.estado,
        }


@dataclass
class AccionMedica:
    """Registro (@dataclass) de una acción médica para el historial en Pila (LIFO)."""
    id_expediente: int
    tipo: str                 # "Diagnóstico", "Receta" o "Procedimiento"
    descripcion: str
    fecha_hora: str
    id_accion: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id_accion": self.id_accion,
            "id_expediente": self.id_expediente,
            "tipo": self.tipo,
            "descripcion": self.descripcion,
            "fecha_hora": self.fecha_hora,
        }