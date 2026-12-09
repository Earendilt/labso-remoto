/*
 * E1 - Programa de ENTRADA/SALIDA
 * Escribe y lee 8 MB en bloques de 4 KB (unas 4000 llamadas al sistema).
 * El trabajo lo hace el kernel anfitrión, así que la sobrecarga de QEMU
 * debería ser menor que en el programa de cálculo.
 */
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>

#define BLOQUE 4096
#define TOTAL (8 * 1024 * 1024)

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    double inicio = ahora();
    char bufer[BLOQUE];
    memset(bufer, 'x', sizeof bufer);

    int fd = open("es_prueba.bin", O_CREAT | O_WRONLY | O_TRUNC, 0644);
    if (fd < 0) { perror("open"); return 1; }
    for (int i = 0; i < TOTAL / BLOQUE; i++) {
        if (write(fd, bufer, BLOQUE) != BLOQUE) { perror("write"); return 1; }
    }
    fsync(fd);
    close(fd);

    long total = 0;
    ssize_t n;
    fd = open("es_prueba.bin", O_RDONLY);
    while ((n = read(fd, bufer, BLOQUE)) > 0) total += n;
    close(fd);
    unlink("es_prueba.bin");

    printf("bytes_leidos=%ld\n", total);
    printf("tiempo_interno=%.6f\n", ahora() - inicio);
    return 0;
}
