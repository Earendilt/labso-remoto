# LabSO Remoto

Laboratorio web multiarquitectura basado en QEMU para el curso de Sistemas Operativos y Laboratorio (Universidad de Antioquia).

Desde el navegador, el estudiante escribe un programa en C, elige la arquitectura (**x86-64, ARMv7, AArch64 o RISC-V**) y ve la salida sin tener el hardware. El servidor compila con GCC cruzado (`-static`) y ejecuta con **QEMU en modo usuario** dentro de un contenedor Docker con límites de recursos.

| Arquitectura | Compilador | Emulador | Equivale a |
|---|---|---|---|
| x86-64 | `gcc` | ninguno (nativo) | PC o servidor |
| ARMv7 (32 bits) | `arm-linux-gnueabihf-gcc` | `qemu-arm-static -cpu cortex-a7` | Raspberry Pi 2 |
| AArch64 (64 bits) | `aarch64-linux-gnu-gcc` | `qemu-aarch64-static -cpu cortex-a72` | Raspberry Pi 4 de 64 bits |
| RISC-V (64 bits) | `riscv64-linux-gnu-gcc` | `qemu-riscv64-static` | placas RV64GC |

---

## 1. Puesta en marcha rápida

Requisitos: un servidor Ubuntu (22.04 o 24.04) con Docker y el plugin `docker compose`.

```bash
git clone <url-del-repositorio> labso-remoto
cd labso-remoto
docker compose up -d --build        # la primera vez tarda unos minutos
```

Abre **http://IP-DEL-SERVIDOR:8000**. Al arrancar, el registro (`docker compose logs`) muestra qué compiladores y emuladores encontró y si se pudo bloquear la red:

```
[LabSO] Red bloqueada para los usuarios sandbox (iptables).
[LabSO] OK      aarch64-linux-gnu-gcc
[LabSO] OK      qemu-aarch64-static
...
```

Comprueba que todo funciona:

```bash
python3 pruebas/test_funcional.py   # 44 pruebas (11 programas × 4 arquitecturas)
```

Si prefieres usar `make`: `make arrancar`, `make pruebas`, `make experimentos`, `make logs`.

### Instalar Docker en Ubuntu (si no lo tienen)

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker $USER      # cerrar sesión y volver a entrar
```

### En Windows (Docker Desktop)

Así se desarrolló y midió el proyecto. Requisitos: Windows 10/11 de 64 bits con virtualización activada, **Docker Desktop** (versión AMD64, con WSL 2) y unos 5 GB libres en disco.

1. Instalar Docker Desktop desde docker.com y abrirlo hasta que diga *Engine running*.
2. Descargar el repositorio (botón **Code → Download ZIP** en GitHub, o `git clone`) y descomprimirlo.
3. Abrir PowerShell en la carpeta del proyecto y ejecutar:
   ```powershell
   docker compose up -d --build
   ```
4. Abrir **http://localhost:8000**. Para apagarlo: `docker compose down`.

No hace falta instalar Python en Windows: las pruebas y los experimentos se pueden correr con la misma imagen.

```powershell
# Validación funcional (44 pruebas)
docker run --rm --entrypoint python3 -v "${PWD}:/w" -w /w -e LABSO_URL=http://host.docker.internal:8000 labso-remoto pruebas/test_funcional.py

# Experimentos (n = 10) y análisis
docker run --rm --entrypoint python3 -v "${PWD}:/w" -w /w/experimentos -e LABSO_URL=http://host.docker.internal:8000 labso-remoto e1_sobrecarga.py --repeticiones 10
docker run --rm --entrypoint python3 -v "${PWD}:/w" -w /w/experimentos -e LABSO_URL=http://host.docker.internal:8000 labso-remoto e2_respuesta.py --repeticiones 10
docker run --rm --entrypoint python3 -v "${PWD}:/w" -w /w/experimentos -e LABSO_URL=http://host.docker.internal:8000 labso-remoto e3_carga.py --peticiones 20
docker run --rm --entrypoint python3 -v "${PWD}:/w" -w /w/experimentos labso-remoto analizar.py
```

Para registrar CPU y RAM durante E3, en otra ventana de PowerShell (detener con Ctrl + C al terminar):

```powershell
while ($true) { $t = Get-Date -Format "HH:mm:ss.fff"; $s = docker stats --no-stream --format "{{.CPUPerc}};{{.MemUsage}}" labso-remoto; "$t;$s" | Add-Content resultados/stats.txt }
```

Los resultados obtenidos (CSV, `stats.txt` y `resumen.md`) están en la carpeta `resultados/`.

---

## 2. Estructura del proyecto

```
labso-remoto/
├── app/                        Servidor (lo que va dentro del contenedor)
│   ├── app.py                  Rutas de Flask: /, /ejecutar, /api/...
│   ├── ejecutor.py             Compila, ejecuta con QEMU, aplica límites, limpia
│   ├── config.py               Arquitecturas y límites (variables de entorno)
│   ├── ejemplos/               Programas de ejemplo = batería de validación
│   └── static/                 Página web: index.html, app.js, estilos.css
├── docker/entrypoint.sh        Bloquea la red de los sandbox y arranca gunicorn
├── Dockerfile                  Ubuntu 24.04 + GCC cruzados + qemu-user-static + Flask
├── docker-compose.yml          Puerto, límites de cgroups y endurecimiento
├── scripts/prueba_manual.sh    Actividad 1: hola mundo a mano en cada arquitectura
├── pruebas/test_funcional.py   Validación funcional (actividad 6)
├── experimentos/               E1, E2, E3 y analizar.py (actividad 7)
├── docs/guia_laboratorio.md    Guía de práctica para los estudiantes
├── resultados/                 Datos y resumen de las pruebas y experimentos
└── Makefile                    Atajos
```

### Cómo fluye una petición

```
Navegador ──POST /ejecutar──▶ Flask (app.py)
                                │
                                ▼
                    ejecutor.ejecutar()
   1. espera un espacio libre (máx. 8 a la vez; si no, cola)
   2. crea /trabajos/<arq>-XXXX/programa.c  (dueño: usuario labsoN, permisos 700)
   3. prlimit ... <arq>-gcc -static -O2 -pthread programa.c     (como labsoN)
   4. prlimit ... qemu-<arq>-static -cpu ... ./programa         (como labsoN)
   5. corta por tiempo o por exceso de salida
   6. kill -9 -1 como labsoN (mata todo lo que haya quedado) y borra el directorio
                                │
                                ▼
          JSON: mensajes de GCC, stdout, stderr, código de salida, tiempos
```

---

## 3. API

### `POST /ejecutar`

```bash
curl -X POST http://localhost:8000/ejecutar \
  -H "Content-Type: application/json" \
  -d '{"arquitectura":"aarch64",
       "codigo":"#include <stdio.h>\nint main(){printf(\"%zu\\n\", sizeof(long));}",
       "entrada":"",
       "limite_tiempo":5}'
```

| Campo | Obligatorio | Descripción |
|---|---|---|
| `codigo` | sí | Código fuente en C (máx. 64 KB) |
| `arquitectura` | sí | `x86_64`, `armv7`, `aarch64` o `riscv64` |
| `entrada` | no | Texto para stdin (máx. 16 KB) |
| `limite_tiempo` | no | Segundos de ejecución (1 a `LABSO_TIEMPO_MAX`, por defecto 5) |

Respuesta (resumida):

```json
{
  "ok": true,
  "etapa": "ejecucion",
  "arquitectura": "aarch64",
  "compilacion": {"exito": true, "mensajes": "", "tiempo": 0.21},
  "ejecucion": {"codigo": 0, "stdout": "8\n", "stderr": "", "tiempo": 0.03,
                "tiempo_agotado": false, "salida_truncada": false, "senal": null},
  "espera_en_cola": 0.0,
  "tiempo_total": 0.25
}
```

`etapa` indica dónde terminó: `validacion` (HTTP 400), `cola` (servidor lleno, HTTP 503), `compilacion` (error de GCC) o `ejecucion`.

### Otras rutas

| Ruta | Qué devuelve |
|---|---|
| `GET /api/arquitecturas` | Lista de arquitecturas y si están instaladas |
| `GET /api/ejemplos`, `GET /api/ejemplos/<id>` | Programas de ejemplo |
| `GET /api/estado` | Modo (`sandbox`/`desarrollo`), espacios libres y límites |

---

## 4. Seguridad y límites

Cada capa protege algo distinto; las pruebas `09_bucle_infinito`, `10_fork_bomb` y `11_acceso_red` las verifican.

| Riesgo | Protección | Dónde |
|---|---|---|
| Bucle infinito | Límite de tiempo real (5 s por defecto) + `RLIMIT_CPU` | `ejecutor.py` |
| Fork bomb | `RLIMIT_NPROC=32` por usuario sandbox + `pids_limit: 512` del contenedor | `ejecutor.py`, compose |
| Un programa afecta a otro | Cada espacio usa su propio usuario (`labso1`…`labso8`) y directorio `700` | `Dockerfile`, `ejecutor.py` |
| Procesos que quedan vivos | `kill -9 -1` ejecutado como el usuario del espacio al terminar | `ejecutor.py` |
| Salida infinita | Se guardan 64 KB y se detiene el programa | `ejecutor.py` |
| Archivos enormes | `RLIMIT_FSIZE=32 MB` y `/trabajos` en tmpfs de 512 MB | `ejecutor.py`, compose |
| Consumo de memoria | `mem_limit: 2g` (cgroup); `RLIMIT_AS=512 MB` solo para x86-64 nativo | compose, `config.py` |
| Acceso a internet | `iptables` rechaza el tráfico de los UID 2001–2008 | `entrypoint.sh` |
| Modificar el servidor | `read_only`, `cap_drop: ALL`, `no-new-privileges` | compose |
| Saturación | Cola con máximo 8 ejecuciones simultáneas | `ejecutor.py` |

**Limitación conocida:** QEMU reserva mucho espacio virtual al arrancar, así que `RLIMIT_AS` rompe la emulación. Para las arquitecturas emuladas, la memoria la controla solo la cgroup del contenedor; si un programa la agota, el OOM killer del kernel lo termina.

### Variables de entorno (en `docker-compose.yml`)

| Variable | Defecto | Uso |
|---|---|---|
| `LABSO_TIEMPO_EJECUCION` | 5 | Segundos por defecto |
| `LABSO_TIEMPO_MAX` | 30 | Máximo que puede pedir el cliente |
| `LABSO_TIEMPO_COMPILACION` | 20 | Límite para GCC |
| `LABSO_MAX_PROCESOS` | 32 | `RLIMIT_NPROC` por usuario sandbox |
| `LABSO_MAX_SALIDA` | 65536 | Bytes de stdout y de stderr |
| `LABSO_MAX_ARCHIVO_MB` | 32 | `RLIMIT_FSIZE` |
| `LABSO_MEMORIA_NATIVA_MB` | 512 | `RLIMIT_AS` para x86-64 |
| `LABSO_USUARIOS_SANDBOX` | `labso1,…,labso8` | Un usuario por ejecución simultánea |

---

## 5. Pruebas y experimentos

Con el servidor arrancado, desde el mismo equipo (o con `LABSO_URL=http://servidor:8000`):

```bash
python3 pruebas/test_funcional.py                     # validación funcional
cd experimentos
python3 e1_sobrecarga.py                              # 3 programas × 4 arq × 30 rep.
python3 e2_respuesta.py                               # compilación vs. ejecución, 30 rep.
python3 e3_carga.py --contenedor labso-remoto         # 1, 5, 10 y 20 usuarios simultáneos
python3 analizar.py                                   # tablas y gráficas
```

Todo queda en `resultados/`: los CSV crudos, `resumen.md` (media, desviación estándar e IC 95 % con t de Student, factor emulado/nativo, mediana y p95) y las gráficas `e1_sobrecarga.png`, `e2_respuesta.png` y `e3_carga.png` (requieren `matplotlib`; sin él se generan solo las tablas).

Recomendaciones para que los datos sean comparables: correr los experimentos en el servidor final, sin otras cargas, y ejecutar el cliente en la misma máquina para que la red no influya (excepto si quieren medir precisamente la red).

| Experimento | Programas | Qué esperar |
|---|---|---|
| E1 | `experimentos/programas/calculo.c`, `memoria.c`, `es.c` | El cálculo es el más afectado por la emulación; la E/S casi no, porque el trabajo lo hace el kernel anfitrión |
| E2 | `01_hola_mundo.c` | En programas cortos domina la compilación, no la ejecución |
| E3 | `01_hola_mundo.c` rotando arquitecturas | Con más usuarios que espacios aparece espera en cola; la mediana sube gradualmente |

---

## 6. Desarrollo sin Docker

Para probar la página o el backend en un portátil (solo x86-64 si no tienen los compiladores cruzados):

```bash
sudo apt install python3-flask gcc
cd app && python3 app.py      # http://localhost:8000
```

En este **modo desarrollo** el código corre con tu propio usuario y sin límite de procesos: **no ejecutes la fork bomb**. Para tener las cuatro arquitecturas sin Docker:

```bash
sudo apt install gcc-arm-linux-gnueabihf gcc-aarch64-linux-gnu gcc-riscv64-linux-gnu qemu-user-static
bash scripts/prueba_manual.sh
```

---

## 7. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| Una arquitectura sale “No disponible” | Falta el compilador o QEMU | Revisar `docker compose logs`; en Debian 13 o Ubuntu 25.x el paquete se llama `qemu-user` y los binarios no llevan `-static` (el código ya busca ambos nombres) |
| `AVISO: no se pudo aplicar iptables` | Falta `NET_ADMIN` o el módulo `xt_owner` | Verificar `cap_add: NET_ADMIN`; en el anfitrión `sudo modprobe xt_owner` |
| La prueba `11_acceso_red` falla | Lo anterior | Igual que arriba |
| Todas las ejecuciones dan “servidor ocupado” | Un espacio no se liberó | Ver `/api/estado`; reiniciar con `docker compose restart` |
| `qemu: uncaught target signal 11` | El programa del estudiante hizo un acceso inválido a memoria | Es el equivalente a “Segmentation fault”: error del programa, no del laboratorio |
| Gunicorn con varios workers da errores raros | La cola de espacios vive en memoria de un proceso | Mantener `-w 1` y subir `--threads` |

---

## 8. Trabajo futuro (fuera del alcance del MVP)

Terminal interactiva, depuración con GDB (`qemu-<arq> -g 1234` + `gdb-multiarch`), cuentas de usuario y arranque de Raspberry Pi OS completo con QEMU en modo sistema (`qemu-system-aarch64 -M raspi3b`).

## Referencias

- Arpaci-Dusseau, R. H., y Arpaci-Dusseau, A. C. (2023). *Operating Systems: Three Easy Pieces*.
- QEMU Project. *QEMU User Mode Emulation*. qemu.org/docs/master/user/main.html
- Silberschatz, A., Galvin, P. B., y Gagne, G. (2018). *Operating System Concepts* (10.ª ed.).
