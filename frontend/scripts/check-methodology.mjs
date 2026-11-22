import {chromium} from '@playwright/test';
const browser=await chromium.launch({channel:'chrome',headless:true});const page=await browser.newPage({viewport:{width:1600,height:1100}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
await page.goto('http://127.0.0.1:5173/methodology');await page.locator('.method-toc').waitFor({timeout:30000});
if(await page.locator('.method-toc nav a').count()!==9)throw Error('Expected nine TOC links');
await page.locator('.method-toc a[href="#composite"]').click();await page.locator('#composite').waitFor();
await page.evaluate(()=>scrollTo(0,0));
await page.screenshot({path:'docs/screenshots/methodology-desktop.png',fullPage:true});
await page.getByText('Hạn chế và giả định',{exact:true}).click();
await page.setViewportSize({width:390,height:844});await page.screenshot({path:'docs/screenshots/methodology-mobile.png',fullPage:true});const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);const alerts=await page.locator('[role=alert]').allTextContents();console.log({errors,alerts,overflow});await browser.close();if(errors.length||alerts.length||overflow)process.exit(1);
