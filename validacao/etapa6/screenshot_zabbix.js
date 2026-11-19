// Captura de tela do Zabbix (validacao etapa 3) com Playwright headless.
// Executado dentro da imagem local mcp-hub-playwright:latest (ver validacao/etapa3/evidencias/*.txt):
//   docker run --rm --entrypoint node --network clab-mgmt --shm-size=1g -v <etapa3>:/work mcp-hub-playwright:latest \
//     /work/screenshot.js <url-base> <saida.png> "<caminho-ui>" [espera_ms]
// Ex.: /work/screenshot.js http://172.30.0.200:8080 /work/evidencias/T03-hosts.png "zabbix.php?action=host.view" 4000
// Faz login (campos name/password, botao Sign in), abre o caminho e tira o PNG com viewport 1600x1000.
const pwModulo = process.env.PW_MODULO ||
  '/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright-core';
const { chromium } = require(pwModulo);

const [, , base, saida, caminho, esperaArg] = process.argv;
const espera = parseInt(esperaArg || '4000', 10);

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || '/root/.cache/ms-playwright/chromium-1246/chrome-linux64/chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  try {
    await page.goto(base + '/index.php', { waitUntil: 'load', timeout: 60000 });
    await page.fill('input[name=name]', 'Admin');
    await page.fill('input[name=password]', 'zabbix');
    await Promise.all([
      page.waitForLoadState('load').catch(() => {}),
      page.click('button[type=submit], button#enter'),
    ]);
    await page.goto(base + '/' + caminho, { waitUntil: 'load', timeout: 60000 });
    await page.waitForTimeout(espera);
    await page.screenshot({ path: saida });
    console.log('screenshot_ok', saida, 'url=' + page.url());
  } catch (e) {
    console.error('screenshot_erro', e.message);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
