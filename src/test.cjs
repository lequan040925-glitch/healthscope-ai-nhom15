const {chromium}=require('playwright'),path=require('path'),assert=require('node:assert/strict'),fs=require('fs'),url=require('url')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
 const page=await browser.newPage({viewport:{width:1340,height:930}}),errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 const root=path.resolve(__dirname,'..')
 const go=f=>page.goto(url.pathToFileURL(path.join(root,f)).href)
 await go('01_Demo_HealthScope.html')
 const check=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false)
 assert.equal(await page.evaluate(()=>D.length),851)
 await page.screenshot({path:path.join(__dirname,'demo.png'),fullPage:true})
 await page.locator('nav button').first().click()
 for(let i=0;i<6;i++){await page.locator('.question').nth(i).click();await check()}
 await page.evaluate(()=>{choose('2018-01-01');jump(1)})
 await page.waitForSelector('#line svg')
 await page.getByText('Đỉnh kỳ').click()
 assert.equal(await page.evaluate(()=>D[i].n),172)
 const test=await page.evaluate(()=>{let count=0;for(const g of [0,10,20,50])for(let m=0;m<=60;m++){growth=g;goal=m;const s=scenarios();if(s.calc(s.best).days>m||s.calc(s.best-1).days<=m)throw Error('minimum failed');count++}growth=0;goal=15;return [count,scenarios().best,scenarios().calc(25),scenarios().calc(75)]})
 console.log(test)
 assert.equal(test[1],68);assert.equal(test[2].excess,1847);assert.equal(test[3].excess,693)
 await page.locator('nav button').nth(2).click()
 await page.locator('#growth').press('ArrowRight')
 assert.equal(await page.locator('#vgrowth').textContent(),'1')
 await page.getByText('Lập báo cáo →').click()
 assert.ok((await page.locator('.paper').innerText()).includes('tăng 1%'))
 await page.evaluate(()=>{growth=0;report()})
 const buf=await page.pdf({format:'A4',preferCSSPageSize:true})
 console.log('Print pages',buf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length)
 for(const w of [375,768,1440]){await page.setViewportSize({width:w,height:900});for(let j=0;j<4;j++){await page.locator('nav button').nth(j).click(); await check()}}
 if(fs.existsSync(path.join(root,'02_Thiet_ke_HealthScope.html'))){
 await go('02_Thiet_ke_HealthScope.html')
 console.log('Sections',await page.locator('h2').count())
 await page.screenshot({path:path.join(__dirname,'doc.png')})
 await check();await page.setViewportSize({width:375,height:800});await check()
 }
 assert.deepEqual(errors,[]);console.log('All checks passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
