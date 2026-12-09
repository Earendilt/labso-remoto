"""
Ejecutor de LabSO Remoto: compila con GCC cruzado y ejecuta con QEMU.

Cada petición:
  1. Espera un espacio libre (máximo TRABAJOS_SIMULTANEOS a la vez).
  2. Crea un directorio temporal propio y guarda programa.c.
  3. Compila con el GCC de la arquitectura elegida (-static).
  4. Ejecuta el binario con QEMU en modo usuario (o directo si es x86-64).
  5. Corta el programa si se pasa del tiempo o de la salida permitida.
  6. Mata cualquier proceso que haya quedado vivo y borra el directorio.

Seguridad (en modo sandbox, es decir, dentro de Docker):
  - El código corre como un usuario sin privilegios, distinto para cada espacio.
  - prlimit fija límites del kernel: procesos (contiene la fork bomb),
    tiempo de CPU, tamaño de archivos y archivos abiertos.
  - Docker añade límites de memoria, CPU y PIDs con cgroups.
"""
import os
import pwd
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

import config

ARQUITECTURAS = config.arquitecturas_disponibles()


# --- Espacios de trabajo ----------------------------------------------------

class Espacio:
    """Un espacio de ejecución. En modo sandbox tiene su propio usuario."""

    def __init__(self, numero, usuario=None):
        self.numero = numero
        self.usuario = usuario
        self.uid = self.gid = None
        if usuario:
            info = pwd.getpwnam(usuario)
            self.uid, self.gid = info.pw_uid, info.pw_gid


def _crear_espacios():
    if config.USUARIOS_SANDBOX and os.geteuid() == 0:
        espacios = [Espacio(i, u) for i, u in enumerate(config.USUARIOS_SANDBOX)]
        modo = "sandbox"
    else:
        espacios = [Espacio(i) for i in range(config.TRABAJOS_SIMULTANEOS)]
        modo = "desarrollo"
    cola = queue.Queue()
    for e in espacios:
        cola.put(e)
    return cola, len(espacios), modo


_ESPACIOS, TOTAL_ESPACIOS, MODO = _crear_espacios()
os.makedirs(config.DIR_TRABAJOS, mode=0o711, exist_ok=True)

if MODO == "desarrollo":
    print("[LabSO] AVISO: modo desarrollo. El código NO se aísla en un usuario "
          "aparte y no hay límite de procesos. Usa Docker para el modo seguro.",
          file=sys.stderr)


def espacios_libres():
    return _ESPACIOS.qsize()


# --- Utilidades ---------------------------------------------------------------

def _con_limites(comando, espacio, segundos, nativo=False):
    """Antepone prlimit al comando para que el kernel aplique los límites."""
    limites = [
        "prlimit",
        f"--cpu={segundos + 1}",
        f"--fsize={config.MAX_ARCHIVO_MB * 1024 * 1024}",
        f"--nofile={config.MAX_ARCHIVOS_ABIERTOS}",
        "--core=0",
    ]
    if espacio.usuario:
        # RLIMIT_NPROC cuenta los procesos del usuario. Como cada espacio
        # tiene su propio usuario, una fork bomb no afecta a los demás.
        limites.append(f"--nproc={config.MAX_PROCESOS}")
    if nativo:
        # QEMU reserva mucho espacio virtual, así que RLIMIT_AS solo se aplica
        # al binario nativo. La memoria de QEMU la limita la cgroup de Docker.
        limites.append(f"--as={config.MEMORIA_NATIVA_MB * 1024 * 1024}")
    return limites + ["--"] + comando


def _entorno(directorio):
    return {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": directorio,
        "TMPDIR": directorio,
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
    }


def _matar_grupo(proceso):
    """Mata el grupo de procesos creado para el comando."""
    try:
        os.killpg(proceso.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


_KILL = shutil.which("kill")


def _limpiar_usuario(espacio):
    """
    En modo sandbox, mata TODOS los procesos del usuario del espacio, incluso
    los que escaparon del grupo con setsid(). kill(-1) ejecutado como ese
    usuario solo alcanza sus propios procesos.
    """
    if not espacio.usuario:
        return
    if _KILL:
        comando = [_KILL, "-9", "-1"]
    else:
        comando = [sys.executable, "-c",
                   "import os,signal\ntry: os.kill(-1, signal.SIGKILL)\nexcept OSError: pass"]
    for _ in range(2):
        subprocess.run(comando, user=espacio.uid, group=espacio.gid, extra_groups=[],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)


def _lector(flujo, destino, limite, excedido):
    """Lee un flujo guardando como máximo `limite` bytes."""
    total = 0
    while True:
        bloque = flujo.read(4096)
        if not bloque:
            break
        if total < limite:
            destino.append(bloque[: limite - total])
        total += len(bloque)
        if total > limite:
            excedido.set()
    flujo.close()


def _correr(comando, directorio, espacio, segundos, entrada=b""):
    """
    Ejecuta un comando con límite de tiempo y de salida.
    Devuelve un diccionario con código, salidas, tiempo y banderas.
    """
    opciones = {}
    if espacio.usuario:
        opciones = {"user": espacio.uid, "group": espacio.gid, "extra_groups": []}

    inicio = time.perf_counter()
    proceso = subprocess.Popen(
        comando,
        cwd=directorio,
        env=_entorno(directorio),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,  # grupo de procesos propio para matarlo entero
        **opciones,
    )

    salida, errores = [], []
    excedido = threading.Event()
    hilos = [
        threading.Thread(target=_lector, args=(proceso.stdout, salida, config.MAX_SALIDA, excedido), daemon=True),
        threading.Thread(target=_lector, args=(proceso.stderr, errores, config.MAX_SALIDA, excedido), daemon=True),
    ]
    for h in hilos:
        h.start()

    try:
        if entrada:
            proceso.stdin.write(entrada)
        proceso.stdin.close()
    except (BrokenPipeError, OSError):
        pass

    tiempo_agotado = False
    limite = inicio + segundos
    while proceso.poll() is None:
        if excedido.is_set():
            break
        if time.perf_counter() > limite:
            tiempo_agotado = True
            break
        time.sleep(0.005)
    tiempo = time.perf_counter() - inicio

    _matar_grupo(proceso)
    proceso.wait()
    for h in hilos:
        h.join(timeout=2)

    codigo = proceso.returncode
    senal = None
    if codigo is not None and codigo < 0:
        try:
            senal = signal.Signals(-codigo).name
        except ValueError:
            senal = f"señal {-codigo}"
    if tiempo_agotado or excedido.is_set():
        senal = None  # la matamos nosotros; no fue un error del programa

    return {
        "codigo": codigo,
        "senal": senal,
        "stdout": b"".join(salida).decode("utf-8", errors="replace"),
        "stderr": b"".join(errores).decode("utf-8", errors="replace"),
        "tiempo": round(tiempo, 4),
        "tiempo_agotado": tiempo_agotado,
        "salida_truncada": excedido.is_set(),
    }


# --- Función principal --------------------------------------------------------

def ejecutar(codigo, arquitectura, entrada="", limite_tiempo=None):
    """Compila y ejecuta `codigo` (C) en la arquitectura indicada."""
    arq = ARQUITECTURAS.get(arquitectura)
    if arq is None:
        return {"ok": False, "etapa": "validacion", "error": f"Arquitectura desconocida: {arquitectura}"}
    if not arq["disponible"]:
        return {"ok": False, "etapa": "validacion",
                "error": f"La arquitectura {arq['nombre']} no está instalada en este servidor"}
    if not codigo or not codigo.strip():
        return {"ok": False, "etapa": "validacion", "error": "El código está vacío"}
    if len(codigo.encode()) > config.MAX_CODIGO:
        return {"ok": False, "etapa": "validacion",
                "error": f"El código supera el máximo de {config.MAX_CODIGO // 1024} KB"}
    entrada_bytes = (entrada or "").encode()
    if len(entrada_bytes) > config.MAX_ENTRADA:
        return {"ok": False, "etapa": "validacion",
                "error": f"La entrada supera el máximo de {config.MAX_ENTRADA // 1024} KB"}

    segundos = config.TIEMPO_EJECUCION
    if limite_tiempo:
        try:
            segundos = max(1, min(int(limite_tiempo), config.TIEMPO_EJECUCION_MAX))
        except (TypeError, ValueError):
            pass

    inicio_total = time.perf_counter()
    try:
        espacio = _ESPACIOS.get(timeout=config.TIEMPO_ESPERA_TURNO)
    except queue.Empty:
        return {"ok": False, "etapa": "cola",
                "error": "El servidor está ocupado. Intenta de nuevo en unos segundos."}
    espera = time.perf_counter() - inicio_total

    directorio = tempfile.mkdtemp(prefix=f"{arquitectura}-", dir=config.DIR_TRABAJOS)
    try:
        if espacio.usuario:
            os.chown(directorio, espacio.uid, espacio.gid)
        os.chmod(directorio, 0o700)
        with open(os.path.join(directorio, "programa.c"), "w", encoding="utf-8") as f:
            f.write(codigo)

        # 1. Compilar
        comando_gcc = [arq["ruta_compilador"], *config.OPCIONES_GCC,
                       "-o", "programa", "programa.c", "-lm"]
        compilacion = _correr(_con_limites(comando_gcc, espacio, config.TIEMPO_COMPILACION),
                              directorio, espacio, config.TIEMPO_COMPILACION)
        respuesta = {
            "arquitectura": arquitectura,
            "nombre_arquitectura": arq["nombre"],
            "compilacion": {
                "exito": compilacion["codigo"] == 0,
                "mensajes": compilacion["stderr"] + compilacion["stdout"],
                "tiempo": compilacion["tiempo"],
                "tiempo_agotado": compilacion["tiempo_agotado"],
            },
            "espera_en_cola": round(espera, 4),
        }
        if compilacion["codigo"] != 0:
            respuesta.update(ok=False, etapa="compilacion",
                             tiempo_total=round(time.perf_counter() - inicio_total, 4))
            return respuesta

        # 2. Ejecutar
        if arq["ruta_emulador"]:
            comando = [arq["ruta_emulador"], *arq["opciones_qemu"], "./programa"]
            nativo = False
        else:
            comando = ["./programa"]
            nativo = True
        ejecucion = _correr(_con_limites(comando, espacio, segundos, nativo=nativo),
                            directorio, espacio, segundos, entrada_bytes)
        ejecucion["limite_tiempo"] = segundos

        respuesta.update(
            ok=ejecucion["codigo"] == 0 and not ejecucion["tiempo_agotado"] and not ejecucion["salida_truncada"],
            etapa="ejecucion",
            ejecucion=ejecucion,
            tiempo_total=round(time.perf_counter() - inicio_total, 4),
        )
        return respuesta
    finally:
        _limpiar_usuario(espacio)
        shutil.rmtree(directorio, ignore_errors=True)
        _ESPACIOS.put(espacio)
