class MatrizCamas:
    ESPECIALIDADES = [
        "Medicina General",
        "Cardiología",
        "Pediatría",
        "Trauma / UCI",
    ]

    def __init__(self, pisos=3, especialidades=4):
        self.pisos = pisos
        self.especialidades = especialidades
        self.matriz = [
            [None for _ in range(especialidades)] for _ in range(pisos)
        ]

    def cargar_desde_bd(self, camas_bd):
        for cama in camas_bd:
            p = cama["piso"]
            e = cama["especialidad_idx"]
            if 0 <= p < self.pisos and 0 <= e < self.especialidades:
                self.matriz[p][e] = cama["id_expediente"]

    def paciente_tiene_cama(self, id_expediente):
        for p in range(self.pisos):
            for e in range(self.especialidades):
                if self.matriz[p][e] == id_expediente:
                    return (p, e)
        return None

    def ocupar_cama(self, piso, esp_idx, id_expediente):
        if not (0 <= piso < self.pisos and 0 <= esp_idx < self.especialidades):
            return False, "Coordenada fuera de rango."
        if self.matriz[piso][esp_idx] is not None:
            return False, f"La cama [{piso}][{esp_idx}] ya está ocupada."
        ubicacion = self.paciente_tiene_cama(id_expediente)
        if ubicacion is not None:
            return (
                False,
                f"El paciente ya ocupa la cama [{ubicacion[0]}][{ubicacion[1]}].",
            )
        self.matriz[piso][esp_idx] = id_expediente
        return True, f"Cama [{piso}][{esp_idx}] asignada al expediente {id_expediente}."

    def liberar_cama(self, piso, esp_idx):
        if not (0 <= piso < self.pisos and 0 <= esp_idx < self.especialidades):
            return False, "Coordenada fuera de rango."
        if self.matriz[piso][esp_idx] is None:
            return False, f"La cama [{piso}][{esp_idx}] ya está libre."
        anterior = self.matriz[piso][esp_idx]
        self.matriz[piso][esp_idx] = None
        return True, f"Cama [{piso}][{esp_idx}] liberada (paciente {anterior})."

    def obtener_estado(self, mapa_pacientes=None):
        mapa_pacientes = mapa_pacientes or {}
        filas = []
        ocupadas = 0
        for p in range(self.pisos):
            fila = []
            for e in range(self.especialidades):
                id_pac = self.matriz[p][e]
                if id_pac is not None:
                    ocupadas += 1
                paciente = mapa_pacientes.get(id_pac)
                fila.append(
                    {
                        "piso": p,
                        "especialidad_idx": e,
                        "especialidad": self.ESPECIALIDADES[e],
                        "coordenada": f"[{p}][{e}]",
                        "ocupada": id_pac is not None,
                        "id_expediente": id_pac,
                        "nombre_paciente": paciente.nombre if paciente else None,
                    }
                )
            filas.append(fila)
        total = self.pisos * self.especialidades
        return {
            "pisos": self.pisos,
            "especialidades": self.ESPECIALIDADES,
            "total": total,
            "ocupadas": ocupadas,
            "libres": total - ocupadas,
            "matriz": filas,
        }