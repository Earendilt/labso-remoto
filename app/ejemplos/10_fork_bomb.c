/*
 * Fork bomb (prueba de seguridad)
 * ---------------------------------------------------------------
 * Crea procesos sin parar. En un computador sin protección lo deja
 * sin respuesta. En el laboratorio, el límite de procesos por usuario
 * (RLIMIT_NPROC) y el de la cgroup del contenedor (pids-limit) lo
 * contienen, y el límite de tiempo lo termina.
 */
#include <stdio.h>
#include <unistd.h>

int main(void) {
    printf("Iniciando fork bomb...\n");
    fflush(stdout);
    int fallos = 0;
    while (1) {
        if (fork() < 0) {
            fallos++;
            if (fallos == 1) {
                printf("fork() falló: el límite de procesos funcionó\n");
                fflush(stdout);
            }
        }
    }
    return 0;
}
