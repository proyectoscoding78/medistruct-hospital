import os
from dotenv import load_dotenv

load_dotenv()

DB_SERVER = os.environ.get("DB_SERVER", "MediStructDB.mssql.somee.com")
DB_NAME = os.environ.get("DB_NAME", "MediStructDB")
DB_USER = os.environ.get("DB_USER", "proyectos05_SQLLogin_1")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_HISTORIAL_PATH = os.path.join(BASE_DIR, "datos", "historial_cerrado.csv")

SECRET_KEY = os.environ.get("SECRET_KEY", "medistruct_clave_sesion_hospitalaria")
USUARIOS_ADMIN = {
    "admin": {
        "password": os.environ.get("ADMIN_PASSWORD", "hospital2026"),
        "nombre": "Dirección Médica",
    }
}