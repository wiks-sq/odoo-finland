// Makes icon.png, banner.png and copies screenshots: node tools/assets.js PLAYWRIGHT_DIR SCREENSHOT_DIR
const {chromium}=require(process.argv[2]);const fs=require('fs');const S=process.argv[3];const path=require('path');const R=path.resolve(__dirname,'..');
const M={l10n_fi_ytj_lookup:{c:'#17457a',t:'Finnish company lookup',s:'Type a Y-tunnus. Get the name, address and VAT number.',shot:'partner',
 i:'<circle cx="54" cy="54" r="26"/><path d="M73 73l24 24"/><path d="M44 54h20M54 44v20" stroke-width="8"/>',pics:['lookup','partner','typed']},
l10n_fi_quickstart:{c:'#0f5c4d',t:'Finnish quick start',s:'Accounts, references, bank and e-invoicing on one page.',shot:'quick2',
 i:'<path d="M30 42l9 9 16-18M30 82l9 9 16-18M70 44h30M70 84h30"/>',pics:['quick2','quick_fi']},
monthly_health_report:{c:'#7a2e1d',t:'Monthly health report',s:'Failed jobs, stuck emails and disk space, in one email.',shot:'health',
 i:'<path d="M22 66h20l12-30 20 58 12-28h20"/>',pics:['health','health_fi']}};
(async()=>{const b=await chromium.launch();
for(const [m,d] of Object.entries(M)){const o=`${R}/${m}/static/description`;fs.mkdirSync(o,{recursive:true});
const svg=(z)=>`<svg width="${z}" height="${z}" viewBox="0 0 128 128" style="display:block"><rect width="128" height="128" rx="26" fill="${d.c}"/><g fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round">${d.i}</g></svg>`;
let p=await b.newPage({viewport:{width:128,height:128}});await p.setContent(`<body style="margin:0;background:transparent">${svg(128)}`);await p.screenshot({path:`${o}/icon.png`,omitBackground:true});await p.close();
p=await b.newPage({viewport:{width:560,height:280},deviceScaleFactor:2});const img=fs.readFileSync(`${S}/19_${d.shot}.png`).toString('base64');
await p.setContent(`<body style="margin:0;width:560px;height:280px;overflow:hidden;background:${d.c};color:#fff;font-family:Inter,'Noto Sans',Arial,sans-serif;position:relative">
<div style="position:absolute;left:28px;top:34px;width:218px"><h1 style="font-size:28px;line-height:1.12;margin:0 0 12px;letter-spacing:-.02em">${d.t}</h1><p style="font-size:15px;line-height:1.4;margin:0;opacity:.92">${d.s}</p></div>
<div style="position:absolute;left:28px;bottom:26px;font-size:13px;opacity:.85">Odoo 19 and 20 · Free</div>
<img src="data:image/png;base64,${img}" style="position:absolute;left:272px;top:34px;width:560px;border-radius:8px;box-shadow:0 8px 28px rgba(0,0,0,.35)">`);
await p.waitForTimeout(200);await p.screenshot({path:`${o}/banner.png`});await p.close();
for(const x of d.pics)fs.copyFileSync(`${S}/19_${x}.png`,`${o}/${x}.png`)}
await b.close()})();
