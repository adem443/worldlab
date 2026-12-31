// node shot.js in.html out.png width height [transparent]
const {chromium}=require('playwright');(async()=>{const [,,i,o,w,h,t]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:+w,height:+h}});await p.goto('file://'+require('path').resolve(i));await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o,omitBackground:!!t});await b.close()})()
