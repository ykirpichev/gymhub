const {chromium}=require("playwright");
const assert=require("node:assert/strict");
(async()=>{
 const b=await chromium.launch();
 try{
 const p=await b.newPage({viewport:{width:375,height:820}});
 p.setDefaultTimeout(6000);
 await p.goto(process.argv[2]+"/#/gym/usaaio-round-1/diagnostic/labs");
 await p.waitForSelector("#example");
 assert.deepEqual(await p.evaluate(()=>[roundLabs.descent(2,1).loss,roundLabs.neuron(1,2).slope,
  roundLabs.neuron(2,3).slope,roundLabs.conv(2,1,0).sum,roundLabs.conv(2,1,8).sum]),[0,0,9,1,16]);
 await p.fill(".diagnostic input","2.25");
 await p.press(".diagnostic input","Enter");
 await p.getByText("Correct.",{exact:false}).waitFor();
 await p.click("[data-lab='1']");
 await p.click("#example");
 await p.getByText("giving 6.",{exact:false}).waitFor();
 await p.click("[data-lab='2']");
 await p.click("#move");
 await p.click("#example");
 await p.getByText("2 + 3 + 6 + 7 = 18",{exact:false}).waitFor();
 await p.click("#reset");
 await p.getByText("Window 1 of 9").waitFor();
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
