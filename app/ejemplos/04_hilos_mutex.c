/*
 * Hilos POSIX con mutex
 * ---------------------------------------------------------------
 * Cuatro hilos incrementan un contador compartido. El mutex protege
 * la sección crítica. Prueba a comentar las líneas de lock/unlock y
 * ejecuta varias veces: el resultado dejará de ser 400000 (condición
 * de carrera).
 */
#include <stdio.h>
#include <pthread.h>

#define NUM_HILOS 4
#define INCREMENTOS 100000

static long contador = 0;
static pthread_mutex_t candado = PTHREAD_MUTEX_INITIALIZER;

static void *trabajar(void *arg) {
    (void)arg;
    for (int i = 0; i < INCREMENTOS; i++) {
        pthread_mutex_lock(&candado);
        contador++;
        pthread_mutex_unlock(&candado);
    }
    return NULL;
}

int main(void) {
    pthread_t hilos[NUM_HILOS];

    for (int i = 0; i < NUM_HILOS; i++) {
        if (pthread_create(&hilos[i], NULL, trabajar, NULL) != 0) {
            perror("pthread_create");
            return 1;
        }
    }
    for (int i = 0; i < NUM_HILOS; i++) {
        pthread_join(hilos[i], NULL);
    }

    printf("Hilos creados: %d\n", NUM_HILOS);
    printf("Contador final: %ld (esperado %d)\n", contador, NUM_HILOS * INCREMENTOS);
    return 0;
}
