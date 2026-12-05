class NodoCola:
    def __init__(self, dato):
        self.dato = dato
        self.siguiente = None


# Cola FIFO con nodos enlazados (Consulta Externa)
class ColaConsulta:
    def __init__(self):
        self.frente = None
        self.final = None
        self.tamano = 0

    def esta_vacia(self):
        return self.frente is None

    def contiene_paciente(self, id_expediente):
        actual = self.frente
        while actual is not None:
            if actual.dato.id_expediente == id_expediente:
                return True
            actual = actual.siguiente
        return False

    def encolar(self, paciente):
        if self.contiene_paciente(paciente.id_expediente):
            return False, "El paciente ya está en la cola de consulta externa."
        nuevo = NodoCola(paciente)
        if self.esta_vacia():
            self.frente = nuevo
            self.final = nuevo
        else:
            self.final.siguiente = nuevo
            self.final = nuevo
        self.tamano += 1
        return True, f"Paciente {paciente.nombre} agregado al final de Consulta Externa."

    def desencolar(self):
        if self.esta_vacia():
            return None
        atendido = self.frente.dato
        self.frente = self.frente.siguiente
        if self.frente is None:
            self.final = None
        self.tamano -= 1
        return atendido

    def obtener_lista(self):
        elementos = []
        actual = self.frente
        posicion = 1
        while actual is not None:
            item = actual.dato.to_dict()
            item["posicion"] = posicion
            elementos.append(item)
            actual = actual.siguiente
            posicion += 1
        return elementos


# Cola Circular con arreglo fijo e índices front/rear (Emergencias)
class ColaCircularEmergencias:
    def __init__(self, capacidad=6):
        self.capacidad = capacidad
        self.buffer = [None for _ in range(capacidad)]
        self.front = -1
        self.rear = -1
        self.tamano = 0

    def esta_vacia(self):
        return self.tamano == 0

    def esta_llena(self):
        return self.tamano == self.capacidad

    def contiene_paciente(self, id_expediente):
        for slot in self.buffer:
            if slot is not None and slot.id_expediente == id_expediente:
                return True
        return False

    def encolar(self, paciente):
        if self.esta_llena():
            return False, "La sala de espera de emergencias (Cola Circular) está llena."
        if self.contiene_paciente(paciente.id_expediente):
            return False, "El paciente ya se encuentra en emergencias."
        if self.esta_vacia():
            self.front = 0
            self.rear = 0
        else:
            self.rear = (self.rear + 1) % self.capacidad
        self.buffer[self.rear] = paciente
        self.tamano += 1
        return True, f"Paciente {paciente.nombre} ingresado en índice [{self.rear}]."

    def desencolar(self):
        if self.esta_vacia():
            return None
        atendido = self.buffer[self.front]
        self.buffer[self.front] = None
        self.tamano -= 1
        if self.tamano == 0:
            self.front = -1
            self.rear = -1
        else:
            self.front = (self.front + 1) % self.capacidad
        return atendido

    def obtener_estado(self):
        slots = []
        for i in range(self.capacidad):
            pac = self.buffer[i]
            slots.append(
                {
                    "indice": i,
                    "ocupado": pac is not None,
                    "es_front": i == self.front,
                    "es_rear": i == self.rear,
                    "paciente": pac.to_dict() if pac is not None else None,
                }
            )
        return {
            "capacidad": self.capacidad,
            "tamano": self.tamano,
            "front": self.front,
            "rear": self.rear,
            "esta_vacia": self.esta_vacia(),
            "esta_llena": self.esta_llena(),
            "slots": slots,
        }