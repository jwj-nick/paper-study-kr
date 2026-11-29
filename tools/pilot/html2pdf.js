const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage();
  for (const f of process.argv.slice(2)) { await p.goto('file://' + f); await p.pdf({ path: f.replace(/\.html$/, '.pdf'), format: 'A4', printBackground: true }); }
  await b.close(); })();
