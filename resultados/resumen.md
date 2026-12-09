# Resultados de los experimentos de LabSO Remoto

Media, desviación estándar (DE) e intervalo de confianza del 95 % (t de Student).

## E1. Sobrecarga de la emulación

| Programa | Arquitectura | n | Media (s) | DE (s) | IC 95 % (s) | Factor emulado/nativo |
|---|---|---|---|---|---|---|
| calculo | x86-64 (nativo) | 10 | 0.163 | 0.005 | 0.159 – 0.166 | 1.00× |
| calculo | ARMv7 | 10 | 3.791 | 0.184 | 3.659 – 3.923 | 23.28× |
| calculo | AArch64 | 10 | 0.227 | 0.006 | 0.223 – 0.231 | 1.39× |
| calculo | RISC-V | 10 | 0.188 | 0.018 | 0.176 – 0.201 | 1.16× |
| es | x86-64 (nativo) | 10 | 0.007 | 0.000 | 0.007 – 0.007 | 1.00× |
| es | ARMv7 | 10 | 0.022 | 0.000 | 0.022 – 0.023 | 3.15× |
| es | AArch64 | 10 | 0.022 | 0.000 | 0.022 – 0.023 | 3.14× |
| es | RISC-V | 10 | 0.019 | 0.003 | 0.017 – 0.021 | 2.67× |
| memoria | x86-64 (nativo) | 10 | 0.082 | 0.007 | 0.077 – 0.087 | 1.00× |
| memoria | ARMv7 | 10 | 0.359 | 0.024 | 0.342 – 0.377 | 4.38× |
| memoria | AArch64 | 10 | 0.377 | 0.018 | 0.364 – 0.390 | 4.60× |
| memoria | RISC-V | 10 | 0.365 | 0.011 | 0.358 – 0.373 | 4.46× |

Tiempo medido dentro del programa (sin el arranque de QEMU):

| Programa | Arquitectura | Media (s) | Factor |
|---|---|---|---|
| calculo | x86-64 (nativo) | 0.1567 | 1.00× |
| calculo | ARMv7 | 3.7758 | 24.10× |
| calculo | AArch64 | 0.2124 | 1.36× |
| calculo | RISC-V | 0.1753 | 1.12× |
| es | x86-64 (nativo) | 0.0038 | 1.00× |
| es | ARMv7 | 0.0065 | 1.72× |
| es | AArch64 | 0.0061 | 1.62× |
| es | RISC-V | 0.0062 | 1.64× |
| memoria | x86-64 (nativo) | 0.0780 | 1.00× |
| memoria | ARMv7 | 0.3440 | 4.41× |
| memoria | AArch64 | 0.3621 | 4.64× |
| memoria | RISC-V | 0.3518 | 4.51× |

## E2. Tiempo de respuesta por etapa (hola mundo, 1 usuario)

| Arquitectura | Etapa | n | Media (s) | DE (s) | IC 95 % (s) |
|---|---|---|---|---|---|
| x86-64 (nativo) | compilacion | 10 | 0.049 | 0.002 | 0.047 – 0.051 |
| x86-64 (nativo) | ejecucion | 10 | 0.007 | 0.002 | 0.005 – 0.008 |
| x86-64 (nativo) | total servidor | 10 | 0.056 | 0.003 | 0.054 – 0.058 |
| x86-64 (nativo) | ida y vuelta | 10 | 0.067 | 0.004 | 0.064 – 0.069 |
| ARMv7 | compilacion | 10 | 0.049 | 0.003 | 0.047 – 0.051 |
| ARMv7 | ejecucion | 10 | 0.016 | 0.002 | 0.015 – 0.018 |
| ARMv7 | total servidor | 10 | 0.066 | 0.004 | 0.063 – 0.069 |
| ARMv7 | ida y vuelta | 10 | 0.077 | 0.004 | 0.074 – 0.080 |
| AArch64 | compilacion | 10 | 0.057 | 0.005 | 0.053 – 0.060 |
| AArch64 | ejecucion | 10 | 0.016 | 0.002 | 0.014 – 0.018 |
| AArch64 | total servidor | 10 | 0.073 | 0.007 | 0.068 – 0.078 |
| AArch64 | ida y vuelta | 10 | 0.084 | 0.006 | 0.079 – 0.089 |
| RISC-V | compilacion | 10 | 0.084 | 0.014 | 0.074 – 0.094 |
| RISC-V | ejecucion | 10 | 0.014 | 0.004 | 0.011 – 0.017 |
| RISC-V | total servidor | 10 | 0.099 | 0.018 | 0.086 – 0.111 |
| RISC-V | ida y vuelta | 10 | 0.111 | 0.019 | 0.098 – 0.124 |

## E3. Carga con usuarios simultáneos

| Usuarios | Peticiones | Mediana (s) | p95 (s) | Media (s) | Errores | CPU media / máx (%) | RAM máx (MiB) |
|---|---|---|---|---|---|---|---|
| 1 | 5 | 0.071 | 0.096 | 0.076 | 0 (0.0 %) | — | — |
| 5 | 25 | 0.217 | 0.320 | 0.237 | 0 (0.0 %) | — | — |
| 10 | 50 | 0.619 | 0.896 | 0.628 | 0 (0.0 %) | — | — |
| 20 | 100 | 1.188 | 1.405 | 1.082 | 0 (0.0 %) | — | — |
