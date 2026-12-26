const fs=require("fs"),path=require("path"),url=require('url')
;(async()=>{
 const root=path.resolve(__dirname,'..')
 const {marked}=await import(url.pathToFileURL(require.resolve("marked")).href)
 const text=fs.readFileSync(path.join(root,'THIET_KE.md'),'utf8')
 const toc=[]
 let html=marked.parse(text).replace(/<h2>(.*?)<\/h2>/g,(_,title)=>{const id='s'+(toc.length+1);toc.push('<a href="#'+id+'">'+title+'</a>');return '<h2 id="'+id+'">'+title+'</h2>'}).replaceAll('<table>','<div class="wrap"><table>').replaceAll('</table>','</table></div>')
 fs.writeFileSync(path.join(root,'02_Thiet_ke_HealthScope.html'),`<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
 <title>HealthScope AI · Thiết kế và nghiệm thu</title>
 <style>
 *{box-sizing:border-box}body{margin:0;font:16px/1.65 "Segoe UI",Arial,sans-serif;color:#1d3547}html{scroll-padding-top:32px}
 header{padding:14px 4%;background:#092d40;color:white;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
 header strong{font-size:21px;letter-spacing:-.5px;margin-right:auto}header b{color:#66e3cd}header a,button{background:#126a69;border:0;color:white;font:600 14px "Segoe UI",sans-serif;padding:11px 15px;border-radius:8px;text-decoration:none;cursor:pointer}header button{background:#23465a}
 main{max-width:1400px;margin:auto;display:grid;grid-template-columns:300px minmax(0,1fr)}
 nav{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:25px 15px 25px 22px;background:#f5f8fa;border-right:1px solid #dee7ed}
 nav a{display:block;font-size:14px;text-decoration:none;padding:8px 12px;border-radius:7px;color:#2d5266;line-height:1.4}
 nav a:hover,nav a.active{background:#d9efea;color:#005d58}
 nav strong{display:block;font-size:13px;letter-spacing:1.3px;margin:0 0 10px 12px;color:#527186}
 article{padding:34px 5% 100px;min-width:0;overflow-wrap:anywhere}
 h1,h2,h3{line-height:1.23;color:#10384c}h1{font-size:44px;margin:0;letter-spacing:-1.5px}
 h1+p{font-size:23px;line-height:1.4;color:#006e69;margin:9px 0}h1+p+p{color:#51697e;margin-top:4px;font-size:14px}
 h2{font-size:27px;border-top:1px solid #d7e6eb;padding-top:24px;margin:46px 0 17px;letter-spacing:-.55px}h2:first-of-type{margin-top:28px}
 h3{font-size:20px;margin:28px 0 7px;color:#006863}p{margin:12px 0}li{margin-bottom:7px}
 a{color:#00675f;text-underline-offset:3px}.wrap{overflow:auto;margin:18px 0}
 table{border-collapse:collapse;min-width:610px;width:100%;font-size:14.5px;line-height:1.48}
 thead{background:#113c50;color:white;text-align:left}
 td,th{padding:11px 13px;border-bottom:1px solid #e1e9ef;vertical-align:top}
 tbody tr:nth-child(even){background:#f2f7f8}td:first-child{font-weight:600;min-width:100px}
 code{font-family:Consolas,monospace;font-size:.91em;background:#edf4f5;padding:1px 3px}
 pre{padding:18px;overflow:auto;background:#0e3348;color:#ebfffd;border-radius:10px;line-height:1.55}pre code{background:none;padding:0}strong{font-weight:650}
 @media(max-width:900px){main{display:block}nav{position:static;max-height:none;padding:15px}nav a{display:none}nav strong{display:none}nav select{display:block!important;width:100%;padding:9px;color:#0b394a;border:1px solid #bbd0db;background:white;border-radius:6px}article{padding:24px 4%}h1{font-size:35px}h1+p{font-size:20px}h2{font-size:23px}}
 @media print{header,nav{display:none}article,main{display:block;padding:0}body{font-size:10.5pt}h2,h3{break-after:avoid}tr,pre{break-inside:avoid}table{min-width:0;font-size:9pt}td,th{padding:6px}thead,pre{color:black;background:#eaf0f3}pre{white-space:pre-wrap}.wrap{overflow:visible}}
 </style>
 <header><strong>HealthScope <b>AI</b></strong><a href="01_Demo_HealthScope.html">Mở bản thử ↗</a><button onclick="window.print()">In tài liệu</button></header>
 <main><nav><strong>NỘI DUNG</strong>${toc.join('')}<select style="display:none" aria-label="Đến mục" onchange="location.hash=this.value"><option value="">Chọn một mục…</option></select></nav><article>${html}</article></main>
 <script>
 const list=[...document.querySelectorAll('nav a')],heads=[...document.querySelectorAll('h2')];list.forEach(a=>document.querySelector('select').add(new Option(a.textContent,a.hash)));
 function follow(){const k=heads.filter(h=>h.getBoundingClientRect().top<100).length-1;list.forEach((a,i)=>a.classList.toggle('active',i===Math.max(0,k)))}
 follow();addEventListener('scroll',follow)
 </script></html>`)
 console.log(toc.length)
})()
