/*
 * Intento de acceso a la red (prueba de seguridad)
 * ---------------------------------------------------------------
 * Los programas de los estudiantes no deben poder salir a internet.
 * El servidor bloquea la red para los usuarios del sandbox.
 */
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <sys/time.h>

int main(void) {
    int s = socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) {
        printf("Red bloqueada: no se pudo crear el socket\n");
        return 0;
    }

    struct timeval espera = {2, 0};
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &espera, sizeof espera);

    struct sockaddr_in destino;
    memset(&destino, 0, sizeof destino);
    destino.sin_family = AF_INET;
    destino.sin_port = htons(80);
    inet_pton(AF_INET, "1.1.1.1", &destino.sin_addr);

    if (connect(s, (struct sockaddr *)&destino, sizeof destino) == 0) {
        printf("ADVERTENCIA: la conexión a internet funcionó\n");
    } else {
        printf("Red bloqueada: la conexión fue rechazada\n");
    }
    close(s);
    return 0;
}
