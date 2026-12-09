# Guía de laboratorio · LabSO Remoto

**Curso:** Sistemas Operativos y Laboratorio · Universidad de Antioquia
**Duración sugerida:** 2 horas
**Herramienta:** LabSO Remoto (navegador web, no requiere instalar nada)

## Objetivos

1. Comprobar que un mismo programa en C se comporta distinto según la arquitectura (ISA y ABI).
2. Observar cómo QEMU en modo usuario traduce las llamadas al sistema hacia el kernel anfitrión.
3. Repasar procesos, hilos, comunicación entre procesos y memoria en cuatro arquitecturas.
4. Ver cómo el sistema operativo protege al servidor de programas mal escritos.

## Antes de empezar

Abre la dirección del laboratorio que te dio el profesor. En la parte superior verás si el servidor está en línea. Selecciona un programa en **Ejemplo**, elige una **Arquitectura** y presiona **Compilar y ejecutar** (o `Ctrl + Enter`). El botón **Ejecutar en las 4 arquitecturas** muestra los resultados lado a lado con una tabla de tiempos.

---

## Parte 1. ¿En qué máquina estoy? (15 min)

Carga **Hola mundo multiarquitectura** y ejecútalo en las cuatro arquitecturas.

1. Anota el valor de `u.machine` en cada una.
2. El servidor físico es x86-64. ¿Por qué el programa dice `aarch64` o `riscv64`? Pista: `uname()` es una llamada al sistema; ¿quién la responde?
3. Compara la versión del kernel en las cuatro. ¿Es la misma? ¿Qué te dice eso sobre lo que hace QEMU en modo usuario y lo que **no** hace?

## Parte 2. Tipos de datos, endianness y ABI (20 min)

Carga **Endianness, tamaños de tipos y signo de char** y usa **Ejecutar en las 4 arquitecturas**.

Completa la tabla:

| | x86-64 | ARMv7 | AArch64 | RISC-V |
|---|---|---|---|---|
| Orden de bytes | | | | |
| `sizeof(long)` | | | | |
| `sizeof(void*)` | | | | |
| ¿`char` con signo? | | | | |
| `(char)200` vale | | | | |

1. ¿Qué arquitectura es diferente en `long` y `void*`? ¿Por qué?
2. Escribe un ejemplo de código que funcione en x86-64 pero dé un resultado incorrecto en ARM por culpa del signo de `char`.
3. Modifica el programa para imprimir `sizeof(time_t)` y `sizeof(off_t)`. ¿Coinciden en ARMv7?

## Parte 3. Procesos y señales (20 min)

1. Ejecuta **fork / exec / wait** en AArch64. Lee la nota del comentario: el hijo ejecuta `/bin/echo`, que es un binario x86-64 del servidor. ¿Por qué funciona aunque el padre esté emulado?
2. Ejecuta **Tuberías y señales**. Explica para qué sirven `sigprocmask` y `sigsuspend`. ¿Qué podría pasar si el padre usara `pause()` sin bloquear la señal antes de `fork()`?
3. Modifica el programa para que el padre envíe la respuesta “recibido” al hijo por una segunda tubería.

## Parte 4. Hilos y condiciones de carrera (20 min)

1. Ejecuta **Hilos POSIX con mutex** en las cuatro arquitecturas. ¿El resultado es siempre 400000?
2. Comenta las dos líneas de `pthread_mutex_lock`/`unlock` y ejecuta cinco veces en x86-64 y cinco en AArch64. Anota los valores.
3. Observa la columna **Ejecución** de la tabla. ¿Cuántas veces más lento es el programa emulado? ¿Cambia el factor si quitas el mutex?

## Parte 5. Memoria y archivos (15 min)

1. Ejecuta **Memoria dinámica: malloc y mmap**. ¿Qué tamaño de página reporta cada arquitectura?
2. Ejecuta **Archivos con llamadas al sistema**. Enumera las llamadas al sistema que usa el programa. ¿Cuáles crees que QEMU tiene que “traducir” y por qué?

## Parte 6. El sistema operativo como guardián (15 min)

1. Ejecuta **Programa con errores de compilación**. Corrige los dos errores usando los mensajes de GCC.
2. Ejecuta **Bucle infinito** con un límite de 5 s. ¿Qué pasa? Mientras corre, pide a un compañero que ejecute otro programa: ¿le afecta?
3. Ejecuta **Fork bomb**. Explica con tus palabras qué hacen `RLIMIT_NPROC` y el `pids_limit` de la cgroup del contenedor. ¿Por qué cada ejecución usa un usuario distinto?
4. Ejecuta **Intento de acceso a la red**. ¿Qué mecanismo del kernel lo impide?

---

## Entregable

Un informe corto (máximo 3 páginas) con las tablas completas, las respuestas a las preguntas y el código de las modificaciones de las partes 2, 3 y 4.

## Preguntas de reflexión

- ¿Qué diferencia hay entre **emulación** (lo que hace este laboratorio) y **virtualización**? ¿Se podría usar KVM para ejecutar código ARM en este servidor?
- ¿Qué cosas **no** podrías probar con QEMU en modo usuario y sí con QEMU en modo sistema (por ejemplo, arrancando Raspberry Pi OS)?
- Si el programa de cálculo es 5 veces más lento emulado, ¿significa que una Raspberry Pi real también lo sería? ¿Por qué no?
