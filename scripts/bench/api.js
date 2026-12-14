import http from 'k6/http';
import { check } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 30 },
    { duration: '30s', target: 30 },
    { duration: '5s', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<500'] },
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
};

const headers = { Authorization: `Bearer ${__ENV.TOKEN}`, 'Content-Type': 'application/json' };
const catalogue = JSON.stringify({ query: '{ products { productId name priceCents } }' });

export default function () {
  const orders = http.get('http://orders-service:8001/v1/orders?limit=20', { headers, tags: { name: 'commandes' } });
  check(orders, { 'commandes 200': (r) => r.status === 200 });
  const products = http.post('http://catalog-service:8004/v1/public/graphql', catalogue, { headers, tags: { name: 'catalogue' } });
  check(products, { 'catalogue 200': (r) => r.status === 200 });
}
