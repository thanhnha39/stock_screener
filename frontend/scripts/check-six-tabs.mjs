import {chromium} from '@playwright/test';
import {mkdir,writeFile} from 'node:fs/promises';
const browser=await chromium.launch({channel:'chrome',headless:true});
const results=[];
await mkdir('docs/screenshots/six-tab-review',{recursive:true});
for(const [name,path,ready] of [
 ['ranking','/','.ranking tbody tr'],['stock','/stock?symbol=VIC&date=2026-11-10','.factor-table'],
 ['market','/market','.ms-kpis'],['validation','/validation','.lock-banner'],
 ['data','/data','.coverage-grid'],['methodology','/methodology','.method-toc']]){
 const page=await browser.newPage({viewport:{width:1600,height:1000}});const errors=[];const failed=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(r.url().includes(':8000')&&r.status()>=400)failed.push({url:r.url(),status:r.status()});});
 await page.goto('http://127.0.0.1:5173'+path);
 try{await page.locator(ready).first().waitFor({timeout:60000});}catch(e){errors.push('Ready: '+e.message);}
 await page.waitForTimeout(1500);
 const alerts=await page.locator('[role=alert]').allTextContents();
 const desktopOverflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 await page.screenshot({path:`docs/screenshots/six-tab-review/${name}-desktop.png`,fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.waitForTimeout(300);
 const mobileOverflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 await page.screenshot({path:`docs/screenshots/six-tab-review/${name}-mobile.png`,fullPage:true});
 results.push({name,errors,failed,alerts,desktopOverflow,mobileOverflow});await page.close();
}
const p=await browser.newPage();
await p.goto('http://127.0.0.1:5173/?date=2026-11-10&symbol=VIC&min_value=2000000000&w_momentum=0.4&w_liquidity=0.2&w_foreign=0.2&w_supply_demand=0.2');
await p.locator('.detail-link').waitFor({timeout:60000});
const link=await p.locator('.detail-link').getAttribute('href');
const rankRequest=p.waitForRequest(r=>r.url().includes(':8000/rank?'));
await p.locator('.detail-link').click();const request=(await rankRequest).url();
await p.locator('.factor-table').waitFor({timeout:60000});
results.push({name:'historical-custom-navigation',link,request,asof:await p.locator('.factor-table').innerText(),passed:link.includes('date=2026-11-10')&&request.includes('min_value=2000000000')&&request.includes('w_momentum=0.4')});
await browser.close();await writeFile('docs/six-tab-review-results.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));
if(results.some(r=>r.errors?.length||r.failed?.length||r.desktopOverflow||r.mobileOverflow||r.passed===false))process.exitCode=1;
