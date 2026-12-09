/*
 * E1 - Programa de MEMORIA
 * Reserva 32 MB, los recorre con distintos saltos y los copia con memcpy.
 * Mide el costo de emular accesos a memoria (cargas y almacenamientos).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define TAM (32 * 1024 * 1024)
#define PASADAS 4

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    double inicio = ahora();
    unsigned char *a = malloc(TAM);
    unsigned char *b = malloc(TAM);
    if (!a || !b) { perror("malloc"); return 1; }

    for (size_t i = 0; i < TAM; i++) a[i] = (unsigned char)i;

    unsigned long suma = 0;
    size_t saltos[] = {1, 64, 4096};
    for (int p = 0; p < PASADAS; p++) {
        for (int s = 0; s < 3; s++) {
            for (size_t i = 0; i < TAM; i += saltos[s]) suma += a[i];
        }
        memcpy(b, a, TAM);
        suma += b[p];
    }
    printf("suma=%lu\n", suma);
    printf("tiempo_interno=%.6f\n", ahora() - inicio);
    free(a);
    free(b);
    return 0;
}
