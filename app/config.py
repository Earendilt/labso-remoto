"""
Configuración de LabSO Remoto.

Todo se puede cambiar con variables de entorno (ver docker-compose.yml),
así no hay que tocar el código para ajustar límites en el servidor.
"""
import os
import shutil


def _entero(nombre, defecto):
    try:
        return int(os.environ.get(nombre, defecto))
    except ValueError:
        return defecto


# --- Arquitecturas soportadas ---------------------------------------------
# "emulador": None significa que el binario corre directamente (nativo).
# Los nombres de QEMU se buscan en orden: primero el *-static y luego el normal.
ARQUITECTURAS = {
    "x86_64": {
        "nombre": "x86-64",
        "descripcion": "Nativa: PC o servidor (sin emulación)",
        "compilador": "gcc",
        "emulador": None,
        "opciones_qemu": [],
    },
    "armv7": {
        "nombre": "ARMv7 (32 bits)",
        "descripcion": "Como una Raspberry Pi 2 (Cortex-A7)",
        "compilador": "arm-linux-gnueabihf-gcc",
        "emulador": ["qemu-arm-static", "qemu-arm"],
        "opciones_qemu": ["-cpu", "cortex-a7"],
    },
    "aarch64": {
        "nombre": "AArch64 (ARM 64 bits)",
        "descripcion": "Como una Raspberry Pi 4 de 64 bits (Cortex-A72)",
        "compilador": "aarch64-linux-gnu-gcc",
        "emulador": ["qemu-aarch64-static", "qemu-aarch64"],
        "opciones_qemu": ["-cpu", "cortex-a72"],
    },
    "riscv64": {
        "nombre": "RISC-V (64 bits)",
        "descripcion": "Arquitectura abierta RV64GC",
        "compilador": "riscv64-linux-gnu-gcc",
        "emulador": ["qemu-riscv64-static", "qemu-riscv64"],
        "opciones_qemu": [],
    },
}

# Opciones de GCC iguales para todas las arquitecturas.
# -static: el binario no necesita las bibliotecas de la arquitectura emulada.
OPCIONES_GCC = ["-std=gnu11", "-O2", "-static", "-pthread", "-Wall", "-Wno-unused-result"]

# --- Límites ---------------------------------------------------------------
TIEMPO_EJECUCION = _entero("LABSO_TIEMPO_EJECUCION", 5)       # s por defecto
TIEMPO_EJECUCION_MAX = _entero("LABSO_TIEMPO_MAX", 30)        # s, tope si la petición pide más
TIEMPO_COMPILACION = _entero("LABSO_TIEMPO_COMPILACION", 20)  # s
TIEMPO_ESPERA_TURNO = _entero("LABSO_ESPERA_TURNO", 60)       # s esperando un espacio libre
MAX_CODIGO = _entero("LABSO_MAX_CODIGO", 64 * 1024)           # bytes de código fuente
MAX_ENTRADA = _entero("LABSO_MAX_ENTRADA", 16 * 1024)         # bytes de stdin
MAX_SALIDA = _entero("LABSO_MAX_SALIDA", 64 * 1024)           # bytes de stdout y de stderr
MAX_PROCESOS = _entero("LABSO_MAX_PROCESOS", 32)              # RLIMIT_NPROC por usuario sandbox
MAX_ARCHIVO_MB = _entero("LABSO_MAX_ARCHIVO_MB", 32)          # RLIMIT_FSIZE
MAX_ARCHIVOS_ABIERTOS = _entero("LABSO_MAX_ARCHIVOS", 64)     # RLIMIT_NOFILE
MEMORIA_NATIVA_MB = _entero("LABSO_MEMORIA_NATIVA_MB", 512)   # RLIMIT_AS solo para x86-64 nativo

# Carpeta temporal donde se crea un directorio por cada ejecución.
DIR_TRABAJOS = os.environ.get("LABSO_DIR_TRABAJOS", "/tmp/labso-trabajos")

# Usuarios sin privilegios que ejecutan el código (uno por espacio de trabajo).
# Si la lista está vacía o el servidor no corre como root, se usa el modo
# desarrollo: no hay cambio de usuario ni límite de procesos.
USUARIOS_SANDBOX = [
    u.strip() for u in os.environ.get("LABSO_USUARIOS_SANDBOX", "").split(",") if u.strip()
]
# Número de ejecuciones simultáneas (en modo sandbox, igual al número de usuarios).
TRABAJOS_SIMULTANEOS = _entero("LABSO_TRABAJOS_SIMULTANEOS", 4)

CARPETA_EJEMPLOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplos")


def buscar_programa(candidatos):
    """Devuelve la ruta del primer programa encontrado en el PATH, o None."""
    for nombre in candidatos:
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    return None


def arquitecturas_disponibles():
    """Revisa qué compiladores y emuladores están instalados."""
    resultado = {}
    for clave, arq in ARQUITECTURAS.items():
        compilador = buscar_programa([arq["compilador"]])
        emulador = None
        if arq["emulador"]:
            emulador = buscar_programa(arq["emulador"])
        disponible = compilador is not None and (arq["emulador"] is None or emulador is not None)
        resultado[clave] = {
            **arq,
            "ruta_compilador": compilador,
            "ruta_emulador": emulador,
            "disponible": disponible,
        }
    return resultado
