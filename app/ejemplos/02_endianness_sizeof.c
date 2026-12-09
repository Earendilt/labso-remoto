/*
 * Endianness, tamaños de tipos y signo de char
 * ---------------------------------------------------------------
 * Ejecuta este programa en las cuatro arquitecturas y compara:
 *  - El orden de bytes (todas las de este laboratorio son little-endian).
 *  - sizeof(long) y sizeof(void*): 4 bytes en ARMv7 (32 bits), 8 en las de 64 bits.
 *  - Si char tiene signo: en x86-64 sí; en ARM y RISC-V, no (lo define la ABI).
 */
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>

int main(void) {
    union {
        uint32_t valor;
        unsigned char bytes[4];
    } prueba;

    prueba.valor = 0x01020304;

    printf("El entero 0x01020304 se guarda en memoria como: %02x %02x %02x %02x\n",
           prueba.bytes[0], prueba.bytes[1], prueba.bytes[2], prueba.bytes[3]);
    printf("Orden de bytes: %s\n",
           prueba.bytes[0] == 0x04 ? "little-endian" : "big-endian");

    printf("\nTamaños (bytes):\n");
    printf("  char      = %zu\n", sizeof(char));
    printf("  short     = %zu\n", sizeof(short));
    printf("  int       = %zu\n", sizeof(int));
    printf("  long      = %zu\n", sizeof(long));
    printf("  long long = %zu\n", sizeof(long long));
    printf("  void*     = %zu\n", sizeof(void *));
    printf("  size_t    = %zu\n", sizeof(size_t));
    printf("  float     = %zu\n", sizeof(float));
    printf("  double    = %zu\n", sizeof(double));

    char c = (char)200;
    printf("\nchar con signo: %s (char)200 = %d\n", (c < 0) ? "si" : "no", c);
    return 0;
}
