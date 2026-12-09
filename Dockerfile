# LabSO Remoto - imagen con GCC cruzado, QEMU en modo usuario y Flask.
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LANG=C.UTF-8

# Compiladores cruzados + QEMU modo usuario + Python/Flask + utilidades:
#  - prlimit (util-linux) aplica límites del kernel a cada ejecución
#  - procps da /bin/kill y ps; iptables bloquea la red de los usuarios sandbox
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc libc6-dev \
        gcc-arm-linux-gnueabihf libc6-dev-armhf-cross \
        gcc-aarch64-linux-gnu  libc6-dev-arm64-cross \
        gcc-riscv64-linux-gnu  libc6-dev-riscv64-cross \
        qemu-user-static \
        python3 python3-flask gunicorn \
        util-linux procps iptables file \
    && rm -rf /var/lib/apt/lists/*

# Un usuario sin privilegios por cada espacio de ejecución simultánea.
# UIDs fijos (2001-2008) para que la regla de iptables sea predecible.
RUN for i in 1 2 3 4 5 6 7 8; do \
        useradd --uid 200$i --no-create-home --shell /usr/sbin/nologin labso$i; \
    done

WORKDIR /srv/labso
COPY app/ /srv/labso/
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 755 /usr/local/bin/entrypoint.sh && chmod -R a-w /srv/labso

ENV LABSO_USUARIOS_SANDBOX=labso1,labso2,labso3,labso4,labso5,labso6,labso7,labso8 \
    LABSO_DIR_TRABAJOS=/trabajos

EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
# Un solo proceso (-w 1) con varios hilos: la cola de espacios de trabajo vive
# en memoria y debe ser compartida por todas las peticiones.
CMD ["gunicorn", "-w", "1", "--threads", "32", "-b", "0.0.0.0:8000", "--timeout", "120", "app:app"]
