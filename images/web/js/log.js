// Conversao de tempos do nginx (segundos) para milissegundos no log JSON.
// Usado por js_set em nginx.conf. Nunca lanca erro: falta de valor vira null ou 0.
function duracao_ms(r) {
    var v = parseFloat(r.variables.request_time);
    return isNaN(v) ? "0" : String(Math.round(v * 100000) / 100);
}

function upstream_ms(r) {
    var v = r.variables.upstream_response_time;
    if (!v || v === "-") {
        return "null";
    }
    // Com retentativas o nginx separa os tempos por virgula e dois-pontos; somamos os valores
    var total = 0;
    var partes = v.split(",");
    for (var i = 0; i < partes.length; i++) {
        var t = parseFloat(partes[i]);
        if (!isNaN(t)) {
            total += t;
        }
    }
    return String(Math.round(total * 100000) / 100);
}

export default { duracao_ms, upstream_ms };
