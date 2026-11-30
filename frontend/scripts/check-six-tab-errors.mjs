import {chromium} from '@playwright/test';
const b=await chromium.launch({channel:'chrome',headless:true});const results=[];
for(const path of ['/','/stock?symbol=VIC','/market','/validation','/data','/methodology']){
 const p=await b.newPage();const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.route('http://127.0.0.1:8000/**',r=>r.fulfill({status:503,contentType:'application/json',body:'{}'}));
 await p.goto('http://127.0.0.1:5173'+path);await p.locator('[role=alert],.empty').first().waitFor({timeout:15000});
 results.push({path,errors,handled:true});await p.close();
}
const p=await b.newPage();await p.goto('http://127.0.0.1:5173/');await p.locator('.ranking tbody tr').first().waitFor({timeout:30000});await p.locator('.filters input').first().fill('ZZZZZZ');await p.locator('.ranking .empty').waitFor();results.push({emptySearch:true});console.log(JSON.stringify(results));await b.close();if(results.some(r=>r.errors?.length))process.exit(1);
