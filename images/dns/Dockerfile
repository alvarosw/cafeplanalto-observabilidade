# DNS interno do Cafe Planalto: CoreDNS sobre Alpine (o oficial nao tem shell nem `ip`).
FROM alpine:3.20

RUN apk add --no-cache coredns iproute2 bind-tools curl

COPY Corefile /etc/coredns/Corefile
COPY db.cafeplanalto.lab /etc/coredns/db.cafeplanalto.lab

EXPOSE 53/udp 53/tcp 8080/tcp 9153/tcp
ENTRYPOINT ["/usr/bin/coredns"]
CMD ["-conf", "/etc/coredns/Corefile"]
