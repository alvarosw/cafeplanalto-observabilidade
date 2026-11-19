#!/bin/sh
# Entrypoint do Alertmanager (Cafe Planalto).
# O Alertmanager nao expande variaveis de ambiente no arquivo de configuracao. Por isso este
# script gera /etc/alertmanager/alertmanager.yml a partir do modelo montado em
# /etc/alertmanager/src/alertmanager.yml.tmpl, trocando os @PLACEHOLDERS@ pelas variaveis do
# .env, que sao as mesmas do Zabbix (ZBX_SMTP_*, ALERTA_EMAIL_PARA).
# Sem SMTP configurado, usa o receptor nulo (alertmanager.sem-email.yml) e avisa no log.
# A senha vai para um arquivo (smtp_auth_password_file), nao para o YAML; a variavel e removida
# do ambiente antes de o servico iniciar. Depois, o servico roda como nobody.
set -eu

SRC=/etc/alertmanager/src
DST=/etc/alertmanager/alertmanager.yml
SENHA=/etc/alertmanager/smtp_password
AUTH=/etc/alertmanager/auth.parcial

# Texto entre aspas duplas YAML: escapa \ e ".
esc_yaml() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }
# Texto para o lado de substituicao do sed (delimitador |): escapa \, & e |.
esc_sed() { printf '%s' "$1" | sed -e 's/[\\&|]/\\&/g'; }

if [ -z "${ZBX_SMTP_SERVER:-}" ] || [ -z "${ALERTA_EMAIL_PARA:-}" ]; then
    echo "[alertmanager] AVISO: ZBX_SMTP_SERVER ou ALERTA_EMAIL_PARA vazio no .env: e-mail DESLIGADO (receptor nulo)." >&2
    cp "$SRC/alertmanager.sem-email.yml" "$DST"
else
    SEGURANCA=$(printf '%s' "${ZBX_SMTP_SECURITY:-STARTTLS}" | tr 'a-z' 'A-Z')
    case "$SEGURANCA" in
        STARTTLS) PORTA_PADRAO=587; REQUIRE_TLS=true ;;
        NONE)     PORTA_PADRAO=25;  REQUIRE_TLS=false ;;
        SSL)
            # SMTPS (TLS desde a conexao, geralmente 465) nao existe no Alertmanager: so STARTTLS.
            echo "[alertmanager] AVISO: ZBX_SMTP_SECURITY=SSL nao e suportado pelo Alertmanager (use STARTTLS na 587). E-mail DESLIGADO." >&2
            cp "$SRC/alertmanager.sem-email.yml" "$DST"
            unset ZBX_SMTP_PASSWORD
            exec setuidgid nobody /bin/alertmanager "$@"
            ;;
        *) echo "[alertmanager] ERRO: ZBX_SMTP_SECURITY invalido ($SEGURANCA): use STARTTLS, SSL ou NONE." >&2; exit 1 ;;
    esac

    SERVIDOR="$ZBX_SMTP_SERVER"
    PORTA="${ZBX_SMTP_PORT:-$PORTA_PADRAO}"
    REMETENTE="${ZBX_SMTP_FROM:-${ZBX_SMTP_USER:-alertas@cafeplanalto.lab}}"

    if [ -n "${ZBX_SMTP_USER:-}" ]; then
        printf '        auth_username: "%s"\n        auth_password_file: %s\n' "$(esc_yaml "$ZBX_SMTP_USER")" "$SENHA" > "$AUTH"
        printf '%s' "${ZBX_SMTP_PASSWORD:-}" > "$SENHA"
        chmod 600 "$SENHA"
    else
        : > "$AUTH"
    fi

    grep -q '^@AUTENTICACAO@$' "$SRC/alertmanager.yml.tmpl" || { echo "[alertmanager] ERRO: marcador @AUTENTICACAO@ ausente no modelo" >&2; exit 1; }
    sed -e "s|@SMTP_SERVIDOR@|$(esc_sed "$(esc_yaml "$SERVIDOR")")|g" \
        -e "s|@SMTP_PORTA@|$(esc_sed "$(esc_yaml "$PORTA")")|g" \
        -e "s|@SMTP_REQUIRE_TLS@|$REQUIRE_TLS|g" \
        -e "s|@SMTP_REMETENTE@|$(esc_sed "$(esc_yaml "$REMETENTE")")|g" \
        -e "s|@ALERTA_DESTINO@|$(esc_sed "$(esc_yaml "$ALERTA_EMAIL_PARA")")|g" \
        "$SRC/alertmanager.yml.tmpl" > "$DST.tmp"
    # Insere o bloco de autenticacao (vazio sem usuario) no lugar do marcador
    sed -n '1,/^@AUTENTICACAO@$/p' "$DST.tmp" | sed '$d' > "$DST"
    cat "$AUTH" >> "$DST"
    sed -n '/^@AUTENTICACAO@$/,$p' "$DST.tmp" | sed '1d' >> "$DST"
    rm -f "$DST.tmp" "$AUTH"
    echo "[alertmanager] e-mail: servidor ${SERVIDOR}:${PORTA} STARTTLS_obrigatorio=${REQUIRE_TLS} destino=${ALERTA_EMAIL_PARA} autenticacao=$([ -n "${ZBX_SMTP_USER:-}" ] && echo sim || echo nao)"
fi

chown 65534:65534 "$DST"
[ -f "$SENHA" ] && chown 65534:65534 "$SENHA"
unset ZBX_SMTP_PASSWORD
exec setuidgid nobody /bin/alertmanager "$@"
