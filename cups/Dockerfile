FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends cups cups-client cups-filters cups-ipp-utils \
    && rm -rf /var/lib/apt/lists/*

COPY cupsd.conf /etc/cups/cupsd.conf
COPY entrypoint.sh /usr/local/bin/cups-entrypoint
RUN chmod 0755 /usr/local/bin/cups-entrypoint

EXPOSE 631
ENTRYPOINT ["/usr/local/bin/cups-entrypoint"]