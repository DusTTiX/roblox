// usage: node render.js in.svg out.png [bg] [w] [h] [scale]
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [inp, out, bg = '#3a3f4b', w = '1400', h = '900', sc = '1'] = process.argv.slice(2);
  const svg = fs.readFileSync(inp, 'utf8');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +sc });
  await p.setContent(`<html><body style="margin:0;background:${bg}">
    <div style="width:${w}px;height:${h}px">${svg.replace('<svg ', '<svg style="width:100%;height:100%" ')}</div></body></html>`);
  await p.screenshot({ path: out, omitBackground: bg === 'transparent' });
  await b.close();
})();
