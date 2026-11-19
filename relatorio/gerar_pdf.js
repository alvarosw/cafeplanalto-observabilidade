// Gera relatorio/relatorio.pdf a partir de relatorio/relatorio.html com o Chromium do Playwright.
// Execucao (dentro do contêiner, com o repositorio montado em /work):
//   docker run --rm --entrypoint node -v <repo>:/work mcp-hub-playwright:latest /work/relatorio/gerar_pdf.js
const path = require('path');
const { chromium } = require(process.env.PW_MODULO || '/usr/local/lib/node_modules/@playwright/mcp/node_modules/playwright-core');

const HTML = process.env.RELATORIO_HTML || '/work/relatorio/relatorio.html';
const PDF = process.env.RELATORIO_PDF || '/work/relatorio/relatorio.pdf';

(async () => {
  const browser = await chromium.launch({
    executablePath: '/root/.cache/ms-playwright/chromium-1246/chrome-linux64/chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
  });
  try {
    const page = await browser.newPage();
    await page.goto('file://' + HTML, { waitUntil: 'load' });
    await page.emulateMedia({ media: 'print' });
    await page.evaluate(() => document.fonts && document.fonts.ready);
    await page.pdf({
      path: PDF,
      format: 'A4',
      printBackground: true,
      preferCSSPageSize: false,
      margin: { top: '18mm', bottom: '20mm', left: '18mm', right: '18mm' },
      displayHeaderFooter: true,
      headerTemplate: '<span></span>',
      footerTemplate:
        '<div style="width:100%;font-family:Liberation Sans,Arial,sans-serif;font-size:7.5pt;color:#555;' +
        'padding:0 18mm;display:flex;justify-content:space-between;">' +
        '<span>Café Planalto: monitoramento e observabilidade</span>' +
        '<span>página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>',
    });
    console.log('PDF gerado em', path.resolve(PDF));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
