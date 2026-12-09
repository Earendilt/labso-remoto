#!/usr/bin/env python3
"""
E2. Tiempo de respuesta por etapa.

Factores: arquitectura y etapa (compilación, ejecución). Se usa el hola mundo
y cada arquitectura se repite N veces (30 por defecto), con un solo usuario.
Métricas: tiempo de compilación, de ejecución, total en el servidor y el
tiempo de ida y vuelta visto por el cliente (incluye HTTP y JSON).

Uso:  python3 experimentos/e2_respuesta.py [--repeticiones 30]
"""
import argparse
import csv
import os
import time

import cliente


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repeticiones", type=int, default=30)
    args = p.parse_args()

    codigo = cliente.leer_programa("app/ejemplos/01_hola_mundo.c")
    arquitecturas = cliente.arquitecturas_disponibles()
    ruta = os.path.join(cliente.carpeta_resultados(), "e2_respuesta.csv")
    print(f"E2 · {len(arquitecturas)} arquitecturas × {args.repeticiones} repeticiones")

    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquitectura", "repeticion", "compilacion", "ejecucion", "total_servidor", "ida_y_vuelta", "ok"])
        for arq in arquitecturas:
            cliente.ejecutar(codigo, arq)  # calentamiento
            for i in range(1, args.repeticiones + 1):
                r, ida_vuelta = cliente.ejecutar(codigo, arq)
                w.writerow([arq, i, r.get("compilacion", {}).get("tiempo", ""),
                            r.get("ejecucion", {}).get("tiempo", ""), r.get("tiempo_total", ""),
                            round(ida_vuelta, 4), int(bool(r.get("ok")))])
                f.flush()
                print(f"\r  {arq:8} {i:3}/{args.repeticiones}  {ida_vuelta:.3f} s", end="", flush=True)
                time.sleep(0.05)
            print()
    print(f"Datos guardados en {ruta}")


if __name__ == "__main__":
    main()
