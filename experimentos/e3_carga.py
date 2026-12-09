#!/usr/bin/env python3
"""
E3. Carga con usuarios simultáneos.

Factor: usuarios simultáneos (1, 5, 10, 20). Cada usuario virtual envía
--peticiones programas seguidos (hola mundo, rotando las arquitecturas).
Métricas: tiempo de respuesta (mediana y p95), errores, y uso de CPU y RAM
del contenedor (si se indica --contenedor, se lee con `docker stats`).

Uso:
  python3 experimentos/e3_carga.py --contenedor labso-remoto
  python3 experimentos/e3_carga.py --usuarios 1 5 10 20 --peticiones 10
"""
import argparse
import csv
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import cliente


class Monitor(threading.Thread):
    """Toma una muestra de `docker stats` cada segundo mientras corre la prueba."""

    def __init__(self, contenedor):
        super().__init__(daemon=True)
        self.contenedor = contenedor
        self.muestras = []
        self.detener = threading.Event()
        self.etiqueta = ""

    def run(self):
        while not self.detener.is_set():
            try:
                salida = subprocess.run(
                    ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}};{{.MemUsage}}", self.contenedor],
                    capture_output=True, text=True, timeout=10,
                ).stdout.strip()
                cpu, memoria = salida.split(";")
                usada = memoria.split("/")[0].strip()
                self.muestras.append((self.etiqueta, time.time(), float(cpu.rstrip("%")), _a_mib(usada)))
            except (ValueError, OSError, subprocess.SubprocessError):
                pass
            self.detener.wait(1)


def _a_mib(texto):
    unidades = {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024, "kB": 1 / 1024, "MB": 1, "GB": 1024, "B": 1 / 1024 / 1024}
    for u, f in unidades.items():
        if texto.endswith(u):
            return float(texto[: -len(u)]) * f
    return float("nan")


def usuario_virtual(id_usuario, peticiones, codigo, arquitecturas):
    resultados = []
    for i in range(peticiones):
        arq = arquitecturas[(id_usuario + i) % len(arquitecturas)]
        r, segundos = cliente.ejecutar(codigo, arq)
        error = "" if r.get("ok") else (r.get("error_red") or r.get("error") or r.get("etapa", "desconocido"))
        resultados.append((id_usuario, i + 1, arq, round(segundos, 4),
                           r.get("espera_en_cola", ""), int(bool(r.get("ok"))), error))
    return resultados


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--usuarios", type=int, nargs="+", default=[1, 5, 10, 20])
    p.add_argument("--peticiones", type=int, default=10, help="peticiones por usuario")
    p.add_argument("--contenedor", help="nombre del contenedor para medir CPU y RAM")
    args = p.parse_args()

    codigo = cliente.leer_programa("app/ejemplos/01_hola_mundo.c")
    arquitecturas = cliente.arquitecturas_disponibles()
    carpeta = cliente.carpeta_resultados()

    monitor = None
    if args.contenedor:
        monitor = Monitor(args.contenedor)
        monitor.start()

    ruta = os.path.join(carpeta, "e3_carga.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["usuarios", "usuario", "peticion", "arquitectura", "tiempo_respuesta",
                    "espera_en_cola", "ok", "error"])
        for n in args.usuarios:
            if monitor:
                monitor.etiqueta = str(n)
            print(f"  {n:3} usuarios simultáneos × {args.peticiones} peticiones…", end="", flush=True)
            inicio = time.perf_counter()
            with ThreadPoolExecutor(max_workers=n) as grupo:
                trabajos = [grupo.submit(usuario_virtual, u, args.peticiones, codigo, arquitecturas)
                            for u in range(n)]
                filas = [fila for t in trabajos for fila in t.result()]
            for fila in filas:
                w.writerow([n, *fila])
            errores = sum(1 for fila in filas if not fila[5])
            print(f" {time.perf_counter() - inicio:.1f} s, {errores} errores")
            time.sleep(3)  # pausa entre niveles

    if monitor:
        monitor.detener.set()
        monitor.join()
        ruta_rec = os.path.join(carpeta, "e3_recursos.csv")
        with open(ruta_rec, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["usuarios", "marca_tiempo", "cpu_porcentaje", "memoria_mib"])
            w.writerows(monitor.muestras)
        print(f"Recursos guardados en {ruta_rec}")
    print(f"Datos guardados en {ruta}")


if __name__ == "__main__":
    main()
