import {chromium} from '@playwright/test';
const browser=await chromium.launch({channel:'chrome',headless:true});const page=await browser.newPage({viewport:{width:1600,height:1100}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
await page.goto('http://127.0.0.1:5173/validation');await page.locator('.lock-banner').waitFor({timeout:30000});
await page.screenshot({path:'docs/screenshots/validation-desktop.png',fullPage:true});await page.setViewportSize({width:390,height:844});await page.screenshot({path:'docs/screenshots/validation-mobile.png',fullPage:true});
const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);console.log({errors,overflow,charts:await page.locator('.chart-card').count()});await browser.close();if(errors.length||overflow)process.exit(1);
