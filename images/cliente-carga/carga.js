// Carga continua da loja Cafe Planalto, a partir da filial (pela WAN).
// Mix por iteracao: ~78% GET /api/produtos, ~20% POST /api/pedidos, ~2% GET / (pagina).
// Sem thresholds: falhas (loja fora, DNS caido) so aparecem nas metricas do k6, nunca abortam o teste.
import http from 'k6/http';

const BASE = __ENV.LOJA_URL || 'http://loja.cafeplanalto.lab';
const RPS = parseInt(__ENV.CARGA_RPS || '10', 10);
const PRODUTOS_N = parseInt(__ENV.CARGA_PRODUTOS_N || '8', 10);
const TIMEOUT = '5s';

export const options = {
  scenarios: {
    loja: {
      executor: 'constant-arrival-rate',
      rate: RPS,
      timeUnit: '1s',
      duration: '8760h',
      preAllocatedVUs: Math.max(10, RPS * 2),
      maxVUs: 500,
    },
  },
  userAgent: 'CafePlanalto-CargaK6/1.0',
  // Cada requisicao abre conexao nova e resolve o nome de novo (sem reaproveitar conexao keep-alive).
  noConnectionReuse: true,
  // Sem cache de DNS do k6: a queda do DNS aparece como erro logo na requisicao seguinte.
  dns: { ttl: '0' },
};

export default function () {
  const r = Math.random();
  if (r < 0.78) {
    http.get(`${BASE}/api/produtos`, { timeout: TIMEOUT, tags: { rota: 'produtos' } });
  } else if (r < 0.98) {
    const corpo = JSON.stringify({
      produto_id: 1 + Math.floor(Math.random() * PRODUTOS_N),
      quantidade: 1 + Math.floor(Math.random() * 3),
    });
    http.post(`${BASE}/api/pedidos`, corpo, {
      headers: { 'Content-Type': 'application/json' },
      timeout: TIMEOUT,
      tags: { rota: 'pedidos' },
    });
  } else {
    http.get(`${BASE}/`, { timeout: TIMEOUT, tags: { rota: 'pagina' } });
  }
}
