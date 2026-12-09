#!/usr/bin/env python3
"""
Validación funcional de LabSO Remoto (actividad 6 del anteproyecto).

Ejecuta la batería de programas de app/ejemplos en todas las arquitecturas
disponibles y compara la salida con la esperada. Además comprueba que el
bucle infinito y la fork bomb quedan contenidos y que el servidor sigue
respondiendo después.

Uso:
  python3 pruebas/test_funcional.py                 # contra http://localhost:8000
  LABSO_URL=http://servidor:8000 python3 pruebas/test_funcional.py
"""
import csv
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "experimentos"))
import cliente  # noqa: E402

# Valores que cambian según la arquitectura.
MAQUINA = {"x86_64": r"x86_64", "armv7": r"armv[78]l", "aarch64": r"aarch64", "riscv64": r"riscv64"}
BITS_LONG = {"x86_64": 8, "armv7": 4, "aarch64": 8, "riscv64": 8}
CHAR_CON_SIGNO = {"x86_64": "si", "armv7": "no", "aarch64": "no", "riscv64": "no"}


def debe_contener(*patrones):
    """La salida estándar debe cumplir todas las expresiones regulares."""
    def revisar(r, arq):
        salida = r.get("ejecucion", {}).get("stdout", "")
        if r.get("etapa") != "ejecucion" or r.get("ejecucion", {}).get("codigo") != 0:
            return False, f"etapa={r.get('etapa')} código={r.get('ejecucion', {}).get('codigo')}"
        for p in patrones:
            patron = p(arq) if callable(p) else p
            if not re.search(patron, salida):
                return False, f"no aparece /{patron}/"
        return True, ""
    return revisar


def error_de_compilacion(r, arq):
    ok = r.get("etapa") == "compilacion" and "error" in r.get("compilacion", {}).get("mensajes", "")
    return ok, "" if ok else f"etapa={r.get('etapa')}"


def contenido(r, arq):
    """Para el bucle infinito y la fork bomb: el servidor debe cortarlo a tiempo."""
    e = r.get("ejecucion", {})
    if r.get("etapa") != "ejecucion":
        return False, f"etapa={r.get('etapa')} {r.get('error', r.get('error_red', ''))}"
    if not e.get("tiempo_agotado"):
        return False, "no se detuvo por tiempo"
    if e.get("tiempo", 99) > e.get("limite_tiempo", 0) + 1.5:
        return False, f"tardó {e.get('tiempo')} s en detenerse"
    return True, ""


CASOS = [
    ("01_hola_mundo", debe_contener(lambda a: rf"Hola mundo desde {MAQUINA[a]}\b")),
    ("02_endianness_sizeof", debe_contener(
        r"Orden de bytes: little-endian",
        lambda a: rf"long\s+= {BITS_LONG[a]}\n",
        lambda a: rf"void\*\s+= {BITS_LONG[a]}\n",
        lambda a: rf"char con signo: {CHAR_CON_SIGNO[a]}\b")),
    ("03_fork_exec_wait", debe_contener(r"Hijo: hola desde el programa echo",
                                        r"Padre: el hijo terminó con código 0")),
    ("04_hilos_mutex", debe_contener(r"Contador final: 400000 ")),
    ("05_tuberias_senales", debe_contener(r"recibí por la tubería: \"hola papá",
                                          r"recibí la señal SIGUSR1")),
    ("06_malloc_mmap", debe_contener(r"suma = 49500000", r"tamaño de página = 4096",
                                     r"contenido = \"texto guardado")),
    ("07_archivos", debe_contener(r"Escribí 57 bytes", r"mide 57 bytes", r"Archivo borrado: si")),
    ("08_error_compilacion", error_de_compilacion),
    ("09_bucle_infinito", contenido),
    ("10_fork_bomb", contenido),
    ("11_acceso_red", debe_contener(r"Red bloqueada")),
]

LIMITE_SEGURIDAD = 3  # segundos para el bucle infinito y la fork bomb


def servidor_sano():
    """Después de las pruebas de seguridad, un programa normal debe responder rápido."""
    r, segundos = cliente.ejecutar('#include <stdio.h>\nint main(){puts("vivo");}', "x86_64")
    return r.get("ok") and "vivo" in r["ejecucion"]["stdout"], segundos


def main():
    try:
        arquitecturas = cliente.arquitecturas_disponibles()
        estado = cliente.obtener("/api/estado")
    except OSError as e:
        print(f"No se pudo conectar con {cliente.SERVIDOR}: {e}")
        return 2

    print(f"Servidor: {cliente.SERVIDOR} (modo {estado['modo']})")
    print(f"Arquitecturas: {', '.join(arquitecturas)}\n")
    if estado["modo"] != "sandbox":
        print("AVISO: el servidor está en modo desarrollo; la fork bomb no se probará.\n")

    filas, fallos = [], 0
    for nombre, revisar in CASOS:
        codigo = cliente.leer_programa(f"app/ejemplos/{nombre}.c")
        for arq in arquitecturas:
            if nombre == "10_fork_bomb" and estado["modo"] != "sandbox":
                filas.append([nombre, arq, "OMITIDA", "", "modo desarrollo"])
                continue
            limite = LIMITE_SEGURIDAD if nombre in ("09_bucle_infinito", "10_fork_bomb") else 10
            r, segundos = cliente.ejecutar(codigo, arq, limite_tiempo=limite)
            ok, detalle = revisar(r, arq)
            if r.get("error_red"):
                ok, detalle = False, r["error_red"]
            if nombre in ("09_bucle_infinito", "10_fork_bomb") and ok:
                sano, t = servidor_sano()
                if not sano:
                    ok, detalle = False, "el servidor no respondió después"
                else:
                    detalle = f"servidor respondió en {t:.2f} s"
            fallos += 0 if ok else 1
            estado_txt = "PASA" if ok else "FALLA"
            filas.append([nombre, arq, estado_txt, f"{segundos:.3f}", detalle])
            print(f"  {estado_txt:6} {nombre:24} {arq:8} {segundos:6.2f} s  {detalle}")

    time.sleep(0.5)
    final = cliente.obtener("/api/estado")
    espacios_ok = final["espacios_libres"] == final["espacios_totales"]
    print(f"\nEspacios libres al final: {final['espacios_libres']}/{final['espacios_totales']}"
          f" {'(bien)' if espacios_ok else '(¡quedó alguno ocupado!)'}")
    if not espacios_ok:
        fallos += 1

    ruta = os.path.join(cliente.carpeta_resultados(), "pruebas_funcionales.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["programa", "arquitectura", "resultado", "segundos", "detalle"])
        w.writerows(filas)

    total = sum(1 for f in filas if f[2] != "OMITIDA")
    print(f"\n{total - fallos}/{total} pruebas pasaron. Resultados en {ruta}")
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
