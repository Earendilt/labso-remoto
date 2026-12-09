/*
 * fork / exec / wait
 * ---------------------------------------------------------------
 * El padre crea un hijo con fork(). El hijo reemplaza su imagen con
 * execl() y el padre espera con waitpid() a que termine.
 *
 * Nota: /bin/echo es un binario del servidor. Bajo QEMU en modo
 * usuario, exec() se le pasa al kernel anfitrión, así que echo corre
 * de forma nativa mientras el padre sigue emulado.
 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>

int main(void) {
    printf("Padre: voy a crear un proceso hijo\n");
    fflush(stdout);  /* vaciar el búfer antes de fork() para no duplicar texto */

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return 1;
    }

    if (pid == 0) {
        printf("Hijo: voy a ejecutar /bin/echo con exec\n");
        fflush(stdout);
        execl("/bin/echo", "echo", "Hijo: hola desde el programa echo", (char *)NULL);
        perror("execl");  /* solo se llega aquí si exec falla */
        _exit(127);
    }

    int estado;
    waitpid(pid, &estado, 0);
    if (WIFEXITED(estado)) {
        printf("Padre: el hijo terminó con código %d\n", WEXITSTATUS(estado));
    }
    return 0;
}
