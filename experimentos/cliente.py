"""
Funciones comunes para las pruebas y los experimentos.
Solo usa la biblioteca estándar de Python (no hay que instalar nada).
"""
import json
import os
import time
import urllib.error
import urllib.request

SERVIDOR = os.environ.get("LABSO_URL", "http://localhost:8000")
ARQUITECTURAS = ["x86_64", "armv7", "aarch64", "riscv64"]
CARPETA = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(CARPETA)


def ejecutar(codigo, arquitectura, limite_tiempo=None, entrada="", servidor=None):
    """
    Envía un programa a /ejecutar. Devuelve (respuesta_json, segundos_ida_y_vuelta).
    Si hay un error de red, la respuesta es {"ok": False, "error_red": "..."}.
    """
    cuerpo = {"codigo": codigo, "arquitectura": arquitectura, "entrada": entrada}
    if limite_tiempo:
        cuerpo["limite_tiempo"] = limite_tiempo
    peticion = urllib.request.Request(
        (servidor or SERVIDOR) + "/ejecutar",
        data=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(peticion, timeout=180) as r:
            datos = json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            datos = json.loads(e.read())
        except ValueError:
            datos = {"ok": False, "error_red": f"HTTP {e.code}"}
        datos["http"] = e.code
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        datos = {"ok": False, "error_red": str(e)}
    return datos, time.perf_counter() - inicio


def obtener(ruta, servidor=None):
    with urllib.request.urlopen((servidor or SERVIDOR) + ruta, timeout=10) as r:
        return json.loads(r.read())


def arquitecturas_disponibles(servidor=None):
    return [a["id"] for a in obtener("/api/arquitecturas", servidor) if a["disponible"]]


def leer_programa(ruta_relativa):
    with open(os.path.join(RAIZ, ruta_relativa), encoding="utf-8") as f:
        return f.read()


def carpeta_resultados():
    ruta = os.path.join(RAIZ, "resultados")
    os.makedirs(ruta, exist_ok=True)
    return ruta
