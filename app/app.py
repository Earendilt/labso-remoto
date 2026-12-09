"""
LabSO Remoto - servidor web (Flask).

Rutas:
  GET  /                      página del laboratorio
  GET  /api/arquitecturas     arquitecturas y si están instaladas
  GET  /api/ejemplos          lista de programas de ejemplo
  GET  /api/ejemplos/<id>     código de un ejemplo
  GET  /api/estado            estado del servidor (para monitoreo)
  POST /ejecutar              compila y ejecuta (también en /api/ejecutar)

Ejemplo de uso desde la terminal:
  curl -X POST http://localhost:8000/ejecutar \\
       -H "Content-Type: application/json" \\
       -d '{"arquitectura": "aarch64", "codigo": "#include <stdio.h>\\nint main(){puts(\\"hola\\");}"}'
"""
import logging
import os
import re
import time

from flask import Flask, abort, jsonify, request, send_from_directory

import config
import ejecutor

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CODIGO + config.MAX_ENTRADA + 4096
INICIO = time.time()

# Bajo gunicorn, usar su registro para que los mensajes salgan en los logs.
_registro_gunicorn = logging.getLogger("gunicorn.error")
if _registro_gunicorn.handlers:
    app.logger.handlers = _registro_gunicorn.handlers
app.logger.setLevel(logging.INFO)


def _leer_ejemplos():
    """Lee los .c de la carpeta ejemplos; el título es la primera línea del comentario."""
    ejemplos = []
    for archivo in sorted(os.listdir(config.CARPETA_EJEMPLOS)):
        if not archivo.endswith(".c"):
            continue
        ruta = os.path.join(config.CARPETA_EJEMPLOS, archivo)
        with open(ruta, encoding="utf-8") as f:
            codigo = f.read()
        coincidencia = re.search(r"/\*\s*\n\s*\*\s*(.+)", codigo)
        titulo = coincidencia.group(1).strip() if coincidencia else archivo
        ejemplos.append({"id": archivo[:-2], "titulo": titulo, "codigo": codigo})
    return ejemplos


EJEMPLOS = _leer_ejemplos()


@app.get("/")
def inicio():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/arquitecturas")
def arquitecturas():
    return jsonify([
        {
            "id": clave,
            "nombre": arq["nombre"],
            "descripcion": arq["descripcion"],
            "disponible": arq["disponible"],
        }
        for clave, arq in ejecutor.ARQUITECTURAS.items()
    ])


@app.get("/api/ejemplos")
def lista_ejemplos():
    return jsonify([{"id": e["id"], "titulo": e["titulo"]} for e in EJEMPLOS])


@app.get("/api/ejemplos/<id_ejemplo>")
def un_ejemplo(id_ejemplo):
    for e in EJEMPLOS:
        if e["id"] == id_ejemplo:
            return jsonify(e)
    abort(404)


@app.get("/api/estado")
def estado():
    return jsonify({
        "modo": ejecutor.MODO,
        "espacios_totales": ejecutor.TOTAL_ESPACIOS,
        "espacios_libres": ejecutor.espacios_libres(),
        "segundos_activo": round(time.time() - INICIO),
        "limites": {
            "tiempo_ejecucion": config.TIEMPO_EJECUCION,
            "tiempo_maximo": config.TIEMPO_EJECUCION_MAX,
            "procesos": config.MAX_PROCESOS if ejecutor.MODO == "sandbox" else None,
            "salida_bytes": config.MAX_SALIDA,
        },
    })


@app.post("/ejecutar")
@app.post("/api/ejecutar")
def ejecutar():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"ok": False, "etapa": "validacion",
                        "error": "Envía un JSON con 'codigo' y 'arquitectura'"}), 400

    resultado = ejecutor.ejecutar(
        codigo=datos.get("codigo", ""),
        arquitectura=datos.get("arquitectura", "x86_64"),
        entrada=datos.get("entrada", ""),
        limite_tiempo=datos.get("limite_tiempo"),
    )

    # Registro de una línea por ejecución (se ve con `docker compose logs`).
    ejec = resultado.get("ejecucion", {})
    app.logger.info(
        "ejecutar arq=%s etapa=%s ok=%s compilacion=%.3fs ejecucion=%.3fs total=%.3fs agotado=%s",
        datos.get("arquitectura"), resultado.get("etapa"), resultado.get("ok"),
        resultado.get("compilacion", {}).get("tiempo", 0), ejec.get("tiempo", 0),
        resultado.get("tiempo_total", 0), ejec.get("tiempo_agotado", False),
    )

    codigo_http = 200
    if resultado.get("etapa") == "validacion":
        codigo_http = 400
    elif resultado.get("etapa") == "cola":
        codigo_http = 503
    return jsonify(resultado), codigo_http


if __name__ == "__main__":
    # Solo para desarrollo. En el servidor se usa gunicorn (ver Dockerfile).
    logging.basicConfig(level=logging.INFO)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=False, threaded=True)
