/*
 * E1 - Programa de CÁLCULO (uso intensivo de CPU)
 * Cuenta los números primos menores que N por división de prueba.
 * Casi no hace llamadas al sistema: mide el costo de traducir instrucciones.
 */
#include <stdio.h>
#include <time.h>

#define N 1000000

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    double inicio = ahora();
    long primos = 0;
    for (long n = 2; n < N; n++) {
        int es_primo = 1;
        for (long d = 2; d * d <= n; d++) {
            if (n % d == 0) { es_primo = 0; break; }
        }
        primos += es_primo;
    }
    printf("primos=%ld\n", primos);
    printf("tiempo_interno=%.6f\n", ahora() - inicio);
    return 0;
}
