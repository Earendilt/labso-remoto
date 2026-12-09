#!/bin/sh
# Prepara el contenedor antes de arrancar el servidor web.
set -e

# 1. Bloquear la red para los usuarios que ejecutan el código de los estudiantes
#    (UIDs 2001-2008). Requiere la capacidad NET_ADMIN (ver docker-compose.yml).
if iptables -A OUTPUT -m owner --uid-owner 2001-2008 -j REJECT 2>/dev/null; then
    echo "[LabSO] Red bloqueada para los usuarios sandbox (iptables)."
else
    echo "[LabSO] AVISO: no se pudo aplicar iptables; los programas podrían usar la red." >&2
    echo "[LabSO]        Revisa que el contenedor tenga cap_add: NET_ADMIN." >&2
fi

# 2. Carpeta de trabajos: solo root puede listarla; cada ejecución crea la suya.
mkdir -p "${LABSO_DIR_TRABAJOS:-/trabajos}"
chmod 711 "${LABSO_DIR_TRABAJOS:-/trabajos}"

# 3. Mostrar qué arquitecturas quedaron instaladas.
for programa in gcc arm-linux-gnueabihf-gcc aarch64-linux-gnu-gcc riscv64-linux-gnu-gcc \
                qemu-arm-static qemu-aarch64-static qemu-riscv64-static; do
    if command -v "$programa" >/dev/null 2>&1; then
        echo "[LabSO] OK      $programa"
    else
        echo "[LabSO] FALTA   $programa" >&2
    fi
done

exec "$@"
