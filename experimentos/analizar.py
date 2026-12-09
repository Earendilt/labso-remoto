#!/usr/bin/env python3
"""
Analiza los CSV de E1, E2 y E3 y produce:
  resultados/resumen.md     tablas con media, desviación estándar e IC 95 %
  resultados/*.png          gráficas (si matplotlib está instalado)

Uso:  python3 experimentos/analizar.py
"""
import csv
import math
import os
import statistics
from collections import defaultdict

import cliente

ORDEN = ["x86_64", "armv7", "aarch64", "riscv64"]
NOMBRES = {"x86_64": "x86-64 (nativo)", "armv7": "ARMv7", "aarch64": "AArch64", "riscv64": "RISC-V"}

try:
    from scipy import stats as _stats

    def valor_t(gl):
        return float(_stats.t.ppf(0.975, gl))
except ImportError:  # tabla de t de Student para 95 % (dos colas)
    _TABLA_T = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
                9: 2.262, 10: 2.228, 15: 2.131, 20: 2.086, 25: 2.060, 29: 2.045, 30: 2.042,
                40: 2.021, 60: 2.000, 120: 1.980}

    def valor_t(gl):
        claves = [k for k in sorted(_TABLA_T) if k <= gl]
        return _TABLA_T[claves[-1]] if claves else _TABLA_T[1]


def resumen(valores):
    """Media, desviación estándar y semiancho del intervalo de confianza del 95 %."""
    n = len(valores)
    media = statistics.fmean(valores)
    de = statistics.stdev(valores) if n > 1 else 0.0
    ic = valor_t(n - 1) * de / math.sqrt(n) if n > 1 else 0.0
    return n, media, de, ic


def percentil(valores, p):
    orden = sorted(valores)
    k = (len(orden) - 1) * p / 100
    f, c = math.floor(k), math.ceil(k)
    return orden[f] if f == c else orden[f] + (orden[c] - orden[f]) * (k - f)


def leer(nombre):
    ruta = os.path.join(cliente.carpeta_resultados(), nombre)
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ordenar(arqs):
    return sorted(arqs, key=lambda a: ORDEN.index(a) if a in ORDEN else 99)


def fmt(x, dec=3):
    return f"{x:.{dec}f}"


# --- E1 -----------------------------------------------------------------------

def analizar_e1(md, graficas):
    filas = leer("e1_sobrecarga.csv")
    if not filas:
        return
    datos = defaultdict(list)
    internos = defaultdict(list)
    for f in filas:
        if f["ok"] == "1" and f["tiempo_ejecucion"]:
            datos[(f["programa"], f["arquitectura"])].append(float(f["tiempo_ejecucion"]))
            if f["tiempo_interno"]:
                internos[(f["programa"], f["arquitectura"])].append(float(f["tiempo_interno"]))

    md.append("## E1. Sobrecarga de la emulación\n")
    md.append("| Programa | Arquitectura | n | Media (s) | DE (s) | IC 95 % (s) | Factor emulado/nativo |")
    md.append("|---|---|---|---|---|---|---|")
    factores = defaultdict(dict)
    programas = sorted({p for p, _ in datos})
    for prog in programas:
        nativo = datos.get((prog, "x86_64"))
        media_nativa = statistics.fmean(nativo) if nativo else None
        for arq in ordenar({a for p, a in datos if p == prog}):
            n, media, de, ic = resumen(datos[(prog, arq)])
            factor = media / media_nativa if media_nativa else float("nan")
            factores[prog][arq] = factor
            md.append(f"| {prog} | {NOMBRES.get(arq, arq)} | {n} | {fmt(media)} | {fmt(de)} | "
                      f"{fmt(media - ic)} – {fmt(media + ic)} | {fmt(factor, 2)}× |")
    md.append("")

    if internos:
        md.append("Tiempo medido dentro del programa (sin el arranque de QEMU):\n")
        md.append("| Programa | Arquitectura | Media (s) | Factor |")
        md.append("|---|---|---|---|")
        for prog in programas:
            base = internos.get((prog, "x86_64"))
            base_m = statistics.fmean(base) if base else None
            for arq in ordenar({a for p, a in internos if p == prog}):
                m = statistics.fmean(internos[(prog, arq)])
                md.append(f"| {prog} | {NOMBRES.get(arq, arq)} | {fmt(m, 4)} | "
                          f"{fmt(m / base_m, 2) + '×' if base_m else '—'} |")
        md.append("")

    if graficas:
        plt = graficas
        fig, ax = plt.subplots(figsize=(8, 4.5))
        arqs = ordenar({a for _, a in datos})
        ancho = 0.8 / max(1, len(arqs))
        for i, arq in enumerate(arqs):
            medias, errores = [], []
            for prog in programas:
                v = datos.get((prog, arq), [0])
                _, m, _, ic = resumen(v)
                medias.append(m)
                errores.append(ic)
            pos = [j + i * ancho for j in range(len(programas))]
            ax.bar(pos, medias, ancho, yerr=errores, capsize=3, label=NOMBRES.get(arq, arq))
        ax.set_xticks([j + ancho * (len(arqs) - 1) / 2 for j in range(len(programas))])
        ax.set_xticklabels(programas)
        ax.set_ylabel("Tiempo de ejecución (s)")
        ax.set_title("E1. Tiempo de ejecución por arquitectura (media ± IC 95 %)")
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(os.path.join(cliente.carpeta_resultados(), "e1_sobrecarga.png"), dpi=150)
        plt.close(fig)


# --- E2 -----------------------------------------------------------------------

def analizar_e2(md, graficas):
    filas = leer("e2_respuesta.csv")
    if not filas:
        return
    etapas = ["compilacion", "ejecucion", "total_servidor", "ida_y_vuelta"]
    datos = defaultdict(lambda: defaultdict(list))
    for f in filas:
        if f["ok"] == "1":
            for e in etapas:
                datos[f["arquitectura"]][e].append(float(f[e]))

    md.append("## E2. Tiempo de respuesta por etapa (hola mundo, 1 usuario)\n")
    md.append("| Arquitectura | Etapa | n | Media (s) | DE (s) | IC 95 % (s) |")
    md.append("|---|---|---|---|---|---|")
    for arq in ordenar(datos):
        for e in etapas:
            n, m, de, ic = resumen(datos[arq][e])
            md.append(f"| {NOMBRES.get(arq, arq)} | {e.replace('_', ' ')} | {n} | {fmt(m)} | {fmt(de)} | "
                      f"{fmt(m - ic)} – {fmt(m + ic)} |")
    md.append("")

    if graficas:
        plt = graficas
        arqs = ordenar(datos)
        comp = [statistics.fmean(datos[a]["compilacion"]) for a in arqs]
        ejec = [statistics.fmean(datos[a]["ejecucion"]) for a in arqs]
        fig, ax = plt.subplots(figsize=(7, 4))
        etiquetas = [NOMBRES.get(a, a) for a in arqs]
        ax.barh(etiquetas, comp, label="Compilación")
        ax.barh(etiquetas, ejec, left=comp, label="Ejecución")
        ax.set_xlabel("Tiempo medio (s)")
        ax.set_title("E2. Tiempo por etapa")
        ax.invert_yaxis()
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(os.path.join(cliente.carpeta_resultados(), "e2_respuesta.png"), dpi=150)
        plt.close(fig)


# --- E3 -----------------------------------------------------------------------

def analizar_e3(md, graficas):
    filas = leer("e3_carga.csv")
    if not filas:
        return
    tiempos = defaultdict(list)
    errores = defaultdict(int)
    total = defaultdict(int)
    for f in filas:
        n = int(f["usuarios"])
        total[n] += 1
        if f["ok"] == "1":
            tiempos[n].append(float(f["tiempo_respuesta"]))
        else:
            errores[n] += 1

    recursos = defaultdict(lambda: ([], []))
    for f in leer("e3_recursos.csv") or []:
        try:
            recursos[int(f["usuarios"])][0].append(float(f["cpu_porcentaje"]))
            recursos[int(f["usuarios"])][1].append(float(f["memoria_mib"]))
        except ValueError:
            pass

    md.append("## E3. Carga con usuarios simultáneos\n")
    md.append("| Usuarios | Peticiones | Mediana (s) | p95 (s) | Media (s) | Errores | CPU media / máx (%) | RAM máx (MiB) |")
    md.append("|---|---|---|---|---|---|---|---|")
    for n in sorted(total):
        t = tiempos[n] or [float("nan")]
        cpu, ram = recursos.get(n, ([], []))
        cpu_txt = f"{statistics.fmean(cpu):.0f} / {max(cpu):.0f}" if cpu else "—"
        ram_txt = f"{max(ram):.0f}" if ram else "—"
        md.append(f"| {n} | {total[n]} | {fmt(statistics.median(t))} | {fmt(percentil(t, 95))} | "
                  f"{fmt(statistics.fmean(t))} | {errores[n]} ({100 * errores[n] / total[n]:.1f} %) | "
                  f"{cpu_txt} | {ram_txt} |")
    md.append("")

    if graficas:
        plt = graficas
        ns = sorted(tiempos)
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(ns, [statistics.median(tiempos[n]) for n in ns], marker="o", label="Mediana")
        ax.plot(ns, [percentil(tiempos[n], 95) for n in ns], marker="s", label="p95")
        ax.set_xlabel("Usuarios simultáneos")
        ax.set_ylabel("Tiempo de respuesta (s)")
        ax.set_title("E3. Tiempo de respuesta bajo carga")
        ax.set_xticks(ns)
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(os.path.join(cliente.carpeta_resultados(), "e3_carga.png"), dpi=150)
        plt.close(fig)


def main():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        plt = None
        print("matplotlib no está instalado: se generan solo las tablas.")

    md = ["# Resultados de los experimentos de LabSO Remoto\n",
          "Media, desviación estándar (DE) e intervalo de confianza del 95 % (t de Student).\n"]
    analizar_e1(md, plt)
    analizar_e2(md, plt)
    analizar_e3(md, plt)

    ruta = os.path.join(cliente.carpeta_resultados(), "resumen.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print("\n".join(md))
    print(f"\nResumen guardado en {ruta}")


if __name__ == "__main__":
    main()
