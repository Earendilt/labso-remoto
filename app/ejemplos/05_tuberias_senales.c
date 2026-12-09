/*
 * Tuberías y señales
 * ---------------------------------------------------------------
 * El hijo le envía un mensaje al padre por una tubería (pipe) y luego
 * le avisa con la señal SIGUSR1. El padre bloquea la señal antes de
 * fork() y la espera con sigsuspend() para evitar una condición de
 * carrera.
 */
#include <stdio.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
#include <sys/wait.h>

static volatile sig_atomic_t senal_recibida = 0;

static void manejador(int sig) {
    (void)sig;
    senal_recibida = 1;
}

int main(void) {
    int tubo[2];
    if (pipe(tubo) != 0) {
        perror("pipe");
        return 1;
    }

    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = manejador;
    sigaction(SIGUSR1, &sa, NULL);

    sigset_t bloqueo, anterior;
    sigemptyset(&bloqueo);
    sigaddset(&bloqueo, SIGUSR1);
    sigprocmask(SIG_BLOCK, &bloqueo, &anterior);

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return 1;
    }

    if (pid == 0) {
        close(tubo[0]);
        const char *mensaje = "hola papá, soy tu proceso hijo";
        if (write(tubo[1], mensaje, strlen(mensaje) + 1) < 0) perror("write");
        close(tubo[1]);
        kill(getppid(), SIGUSR1);
        _exit(0);
    }

    close(tubo[1]);
    char bufer[128] = {0};
    if (read(tubo[0], bufer, sizeof bufer - 1) < 0) perror("read");
    close(tubo[0]);
    printf("Padre: recibí por la tubería: \"%s\"\n", bufer);

    while (!senal_recibida) {
        sigsuspend(&anterior);
    }
    printf("Padre: recibí la señal SIGUSR1 del hijo\n");

    waitpid(pid, NULL, 0);
    return 0;
}
