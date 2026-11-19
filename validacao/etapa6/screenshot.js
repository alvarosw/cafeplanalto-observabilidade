// Captura de tela do Grafana (validacao etapa 4) com Playwright headless.
// Adaptado de validacao/etapa3/screenshot.js: login pelo formulario do Grafana (/login), depois o dashboard.
// Credencial vem da variavel GF_PASS (nao fica gravada aqui).
// Execucao: docker run --rm --entrypoint node --network host --shm-size=1g -e GF_PASS=... \
//   -v <etapa4>:/work mcp-hub-playwright:latest /work/screenshot.js <url-base> <saida.png> "<caminho-ui>" [espera_ms]
const pwModulo = process.env.PW_MODULO ||
  '/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright-core';
const { chromium } = require(pwModulo);

const [, , base, saida, caminho, esperaArg] = process.argv;
const espera = parseInt(esperaArg || '8000', 10);

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || '/root/.cache/ms-playwright/chromium-1246/chrome-linux64/chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const context = await browser.newContext({ viewport: { width: 1600, height: parseInt(process.env.ALTURA||"1000",10) } });
  const page = await context.newPage();
  try {
    await page.goto(base + '/login', { waitUntil: 'load', timeout: 90000 });
    await page.fill('input[name=user]', 'admin');
    await page.fill('input[name=password]', process.env.GF_PASS || '');
    await Promise.all([
      page.waitForLoadState('load').catch(() => {}),
      page.click('button[type=submit]'),
    ]);
    await page.waitForTimeout(3000);
    await page.goto(base + '/' + caminho, { waitUntil: 'load', timeout: 90000 });
    await page.waitForTimeout(espera);
    await page.screenshot({ path: saida, fullPage: false });
    console.log('screenshot_ok', saida, 'url=' + page.url());
  } catch (e) {
    console.error('screenshot_erro', e.message);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
