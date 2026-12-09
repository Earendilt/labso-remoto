/*
 * Bucle infinito (prueba de seguridad)
 * ---------------------------------------------------------------
 * El servidor debe cortar este programa al llegar al límite de
 * tiempo y seguir atendiendo a los demás usuarios.
 */
#include <stdio.h>

int main(void) {
    printf("Entrando en un bucle infinito...\n");
    fflush(stdout);
    volatile unsigned long vueltas = 0;
    while (1) {
        vueltas++;
    }
    return 0;
}
