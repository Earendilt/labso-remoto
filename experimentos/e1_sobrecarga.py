#!/usr/bin/env python3
"""
E1. Sobrecarga de la emulación.

Factores: arquitectura (x86-64 nativo, ARMv7, AArch64, RISC-V) y programa
(cálculo, memoria, E/S). Cada combinación se repite N veces (30 por defecto).
Métrica: tiempo de ejecución en segundos, medido por el servidor (incluye el
arranque de QEMU) y por el propio programa (tiempo_interno, sin el arranque).
El factor emulado/nativo lo calcula analizar.py.

Uso:  python3 experimentos/e1_sobrecarga.py [--repeticiones 30]
"""
import argparse
import csv
import os
import re
import time

import cliente

PROGRAMAS = ["calculo", "memoria", "es"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repeticiones", type=int, default=30)
    p.add_argument("--limite", type=int, default=30, help="límite de tiempo por ejecución (s)")
    args = p.parse_args()

    arquitecturas = cliente.arquitecturas_disponibles()
    ruta = os.path.join(cliente.carpeta_resultados(), "e1_sobrecarga.csv")
    print(f"E1 · {len(arquitecturas)} arquitecturas × {len(PROGRAMAS)} programas × {args.repeticiones} repeticiones")

    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquitectura", "programa", "repeticion", "tiempo_ejecucion", "tiempo_interno", "ok"])
        for programa in PROGRAMAS:
            codigo = cliente.leer_programa(f"experimentos/programas/{programa}.c")
            for arq in arquitecturas:
                cliente.ejecutar(codigo, arq, args.limite)  # calentamiento, no se guarda
                for i in range(1, args.repeticiones + 1):
                    r, _ = cliente.ejecutar(codigo, arq, args.limite)
                    e = r.get("ejecucion", {})
                    interno = re.search(r"tiempo_interno=([\d.]+)", e.get("stdout", ""))
                    w.writerow([arq, programa, i, e.get("tiempo", ""),
                                interno.group(1) if interno else "", int(bool(r.get("ok")))])
                    f.flush()
                    print(f"\r  {programa:8} {arq:8} {i:3}/{args.repeticiones}  {e.get('tiempo', 0):.3f} s",
                          end="", flush=True)
                    time.sleep(0.05)
                print()
    print(f"Datos guardados en {ruta}")


if __name__ == "__main__":
    main()
