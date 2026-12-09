/*
 * Hola mundo multiarquitectura
 * ---------------------------------------------------------------
 * Usa la llamada al sistema uname() para preguntarle al "kernel"
 * en qué máquina está corriendo. Bajo QEMU en modo usuario, QEMU
 * intercepta la llamada y responde con la arquitectura emulada
 * (aarch64, armv7l, riscv64...), no con la del servidor real.
 */
#include <stdio.h>
#include <sys/utsname.h>

int main(void) {
    struct utsname u;

    if (uname(&u) != 0) {
        perror("uname");
        return 1;
    }

    printf("Hola mundo desde %s\n", u.machine);
    printf("Sistema operativo: %s (kernel %s)\n", u.sysname, u.release);
    return 0;
}
