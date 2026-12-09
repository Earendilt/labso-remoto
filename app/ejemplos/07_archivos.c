/*
 * Archivos con llamadas al sistema
 * ---------------------------------------------------------------
 * open / write / close / stat / read / unlink. Cada una es una
 * llamada al sistema que QEMU traduce de la ABI emulada a la del
 * kernel anfitrión.
 */
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

int main(void) {
    const char *nombre = "datos.txt";
    const char *texto = "Linea 1: sistemas operativos\nLinea 2: laboratorio remoto\n";

    int fd = open(nombre, O_CREAT | O_WRONLY | O_TRUNC, 0644);
    if (fd < 0) {
        perror("open");
        return 1;
    }
    ssize_t escritos = write(fd, texto, strlen(texto));
    close(fd);
    printf("Escribí %zd bytes en %s\n", escritos, nombre);

    struct stat info;
    stat(nombre, &info);
    printf("stat dice que el archivo mide %lld bytes\n", (long long)info.st_size);

    char bufer[256] = {0};
    fd = open(nombre, O_RDONLY);
    ssize_t leidos = read(fd, bufer, sizeof bufer - 1);
    close(fd);
    printf("Leí %zd bytes:\n%s", leidos, bufer);

    unlink(nombre);
    printf("Archivo borrado: %s\n", access(nombre, F_OK) != 0 ? "si" : "no");
    return 0;
}
