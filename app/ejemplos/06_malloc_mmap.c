/*
 * Memoria dinámica: malloc y mmap
 * ---------------------------------------------------------------
 * malloc() pide memoria a la biblioteca de C; mmap() se la pide
 * directamente al sistema operativo en páginas completas.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>

int main(void) {
    /* 1. malloc: un arreglo de un millón de enteros */
    size_t n = 1000000;
    int *arreglo = malloc(n * sizeof(int));
    if (arreglo == NULL) {
        perror("malloc");
        return 1;
    }
    long long suma = 0;
    for (size_t i = 0; i < n; i++) {
        arreglo[i] = (int)(i % 100);
        suma += arreglo[i];
    }
    printf("malloc: reservé %zu bytes, suma = %lld\n", n * sizeof(int), suma);
    free(arreglo);

    /* 2. mmap: una página anónima */
    long pagina = sysconf(_SC_PAGESIZE);
    char *region = mmap(NULL, (size_t)pagina, PROT_READ | PROT_WRITE,
                        MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (region == MAP_FAILED) {
        perror("mmap");
        return 1;
    }
    strcpy(region, "texto guardado en una página obtenida con mmap");
    printf("mmap: tamaño de página = %ld bytes\n", pagina);
    printf("mmap: contenido = \"%s\"\n", region);
    munmap(region, (size_t)pagina);
    return 0;
}
