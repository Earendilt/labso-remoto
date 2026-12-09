#!/bin/bash
# Actividad 1: compilar y ejecutar a mano un "hola mundo" en cada arquitectura.
#
# En Ubuntu 24.04 (o dentro del contenedor) primero instala:
#   sudo apt install gcc gcc-arm-linux-gnueabihf gcc-aarch64-linux-gnu \
#                    gcc-riscv64-linux-gnu qemu-user-static
#
# Uso:  bash scripts/prueba_manual.sh
set -u

DIR=$(mktemp -d)
trap 'rm -rf "$DIR"' EXIT

cat > "$DIR/hola.c" <<'EOF'
#include <stdio.h>
#include <sys/utsname.h>
int main(void) {
    struct utsname u;
    uname(&u);
    printf("Hola mundo desde %s\n", u.machine);
    return 0;
}
EOF

# arquitectura | compilador | emulador (vacío = nativo)
PRUEBAS=(
  "x86-64|gcc|"
  "ARMv7|arm-linux-gnueabihf-gcc|qemu-arm-static -cpu cortex-a7"
  "AArch64|aarch64-linux-gnu-gcc|qemu-aarch64-static -cpu cortex-a72"
  "RISC-V|riscv64-linux-gnu-gcc|qemu-riscv64-static"
)

for prueba in "${PRUEBAS[@]}"; do
  IFS='|' read -r nombre compilador emulador <<< "$prueba"
  echo "=== $nombre ==="
  if ! command -v "$compilador" >/dev/null; then
    echo "  FALTA el compilador $compilador"; continue
  fi
  echo "  \$ $compilador -static -O2 -o hola hola.c"
  "$compilador" -static -O2 -o "$DIR/hola-$nombre" "$DIR/hola.c" || continue
  echo "  \$ file hola  ->  $(file -b "$DIR/hola-$nombre" 2>/dev/null | cut -d, -f1-2)"
  echo "  \$ ${emulador:-(nativo)} ./hola"
  inicio=$(date +%s.%N)
  # shellcheck disable=SC2086
  salida=$($emulador "$DIR/hola-$nombre")
  fin=$(date +%s.%N)
  echo "  $salida"
  awk -v a="$inicio" -v b="$fin" 'BEGIN { printf "  tiempo: %.3f s\n\n", b - a }'
done
