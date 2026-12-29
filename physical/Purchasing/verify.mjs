// Nonpersistent stress tests on a reimported copy. Never export this object.
import {readFile} from "node:fs/promises";
import {FileBlob, SpreadsheetFile} from "@oai/artifact-tool";
import assert from "node:assert/strict";
const data=JSON.parse(await readFile("data.json","utf8"));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(process.argv[2] || "Purchasing.xlsx"));
const [summary,parts,quotes,cuts,catalog]=["Summary","Parts","RFQs","Cuts","Catalog"].map(
  name=>book.worksheets.getItem(name));
const range=(sheet,addr)=>sheet.getRange(addr);
const get=(sheet,addr)=>range(sheet,addr).values[0][0];
const set=(sheet,addr,v)=>{range(sheet,addr).values=[[v]];};
const row=article=>8+data.items.findIndex(x=>x.Article===article);
const equal=(a,b)=>typeof b==="number"?Number.isFinite(a)&&Math.abs(a-b)<1e-6:(a??"")===(b??"");
function expect(sheet,addr,expected){
  const v=get(sheet,addr);
  assert(equal(v,expected),sheet.name+"!"+addr+" returned "+JSON.stringify(v)+", expected "+JSON.stringify(expected));
}
function recalc(label){
  book.recalculate();
  console.log(label,JSON.stringify([get(summary,"I15"),get(summary,"I19"),get(summary,"E15"),get(summary,"D38")]));
}
function scenario(kits){
  set(summary,"C5",kits);
  recalc("Kits "+kits);
  const input=kits===1?data.items:data.scenarios[String(kits)];
  const map=new Map(input.map(x=>[x.Article,x]));
  assert.equal(map.size,data.items.length);
  const matrix=range(parts,"B8:Q"+(data.items.length+7)).values;
  const failures=[];
  for(const a of matrix){
    const r=map.get(a[0]);assert(r);
    for(const [k,name] of Object.entries({3:"Need",4:"Packs",6:"CashUSD",7:"Status",11:"FittedUSD",12:"TrimUSD",13:"ExcessUSD",14:"ExcessQty"})){
      if(!equal(a[k],r[name]))failures.push([r.Article,name,a[k],r[name]]);
    }
  }
  if(failures.length)console.log("First mismatches",JSON.stringify(failures.slice(0,10)));
  assert.equal(failures.length,0);
  for(const [ref,k] of Object.entries({I15:"CashUSD",F15:"FittedUSD",G15:"TrimUSD",H15:"ExcessUSD"})){
    expect(summary,ref,input.reduce((acc,r)=>acc+(r[k]||0),0));
  }
  expect(summary,"E15",input.filter(r=>r.CashUSD===null).length);
  expect(summary,"I19","Unknown");
  expect(summary,"G31",363*kits);
  expect(summary,"G34",43001.4*kits);
  expect(cuts,"C5",kits);
  expect(quotes,"C5",kits);
  expect(quotes,"F8",3*kits);
  expect(quotes,"F11",2);
}
scenario(1);
scenario(2);
expect(parts,"I8","Stock short");
expect(parts,"H8","");
scenario(5);
expect(parts,"F"+row(data.sleeve),13);
for(const n of [null,0,-1,1.2,"invalid"]){
  set(summary,"C5",n);recalc("Invalid kits");
  for(const ref of ["G31","I15","H19"])expect(summary,ref,"");
  expect(summary,"I19","Check kits");
  expect(parts,"E8","");
  expect(parts,"I8","Check kits");
  expect(summary,"C15",261);
}
scenario(1);
const d=new Date("2026-12-29T00:00:00Z");
const a=row("0451006.MRL"),b=row("NTS-450-148GFCI");
assert(a>=8&&b===8);
const update=(r,v)=>{range(parts,"R"+r+":Y"+r).values=[v];};
const lot=(r,v)=>{range(quotes,"J"+r+":N"+r).values=[v];};
const alt=8+data.rfqs.findIndex(x=>x.Code==="WIRE-KIT");
update(a,[2,1,1,2,0,d,"Test","Z"]);
update(b,[1,1,1,1,500,d,"Test","T"]);
lot(8,[1,9,d,"Test","A"]);
lot(alt,[1,25,d,"Test","B"]);
recalc("Synthetic quotes");
expect(parts,"I"+a,"Quoted");expect(parts,"H"+a,0);
expect(parts,"F"+a,2);expect(parts,"P"+a,1);
expect(parts,"I8","Quoted");expect(parts,"H8",500);
expect(summary,"B25","NTS-450-148GFCI");
expect(summary,"D38",37);expect(summary,"E15",60);
expect(summary,"H19",5791.04-165.37+500+9);
expect(summary,"H20",2571.67-165.37+500+9+25);
expect(summary,"I19","Unknown");
set(parts,"V"+a,null);
set(quotes,"K8",0);
recalc("Missing versus zero");
expect(parts,"I"+a,"Check quote");expect(parts,"H"+a,"");
expect(quotes,"D8","Quoted");expect(quotes,"E8",0);
expect(summary,"E15",61);
set(summary,"C5",2);recalc("Stale quantities");
expect(parts,"I8","Requote");expect(parts,"H8","");
expect(quotes,"D8","Requote");expect(quotes,"D"+alt,"Requote");expect(summary,"D38",38);
set(summary,"C5",1);
set(parts,"U8",1);set(parts,"W8",null);
set(parts,"R"+a,0);
recalc("Incomplete terms");
expect(parts,"I"+a,"Check pack");expect(parts,"F"+a,"");
expect(parts,"I8","Check quote");
const ctr=row("STM32G474RET6");
const catalogRow=range(catalog,"B8:B"+(7+data.offers.reduce((n,x)=>n+x.USD.split(" ").length,0))).values
  .findIndex(r=>r[0]==="STM32G474RET6")+8;
assert(catalogRow>=8);
expect(catalog,"I"+(catalogRow+1),10);
set(catalog,"I"+(catalogRow+1),1);
recalc("Duplicate price tier");
expect(parts,"I"+ctr,"Check terms");expect(parts,"H"+ctr,"");
set(catalog,"I"+(catalogRow+1),10);
set(catalog,"B"+catalogRow,"Missing");
recalc("Missing price tier");
expect(parts,"I"+ctr,"Check terms");expect(parts,"H"+ctr,"");

// Close the gaps with synthetic unit quotes in memory. Confirm both alternatives
// become complete and remain distinct when only a retail wire line is reopened.
set(catalog,"B"+catalogRow,"STM32G474RET6");
let extra=0;
const model=data.items.map(t=>{
  if(t.Status==="Listed")return [t.Pack,t.MOQ,t.Step,null,null,null,null,null];
  const n=Math.ceil(t.Need);
  extra+=n;
  return [1,1,1,n,1,d,"Test",t.Article];
});
range(parts,"R8:Y"+(data.items.length+7)).values=model;
range(quotes,"J8:N"+(data.rfqs.length+7)).values=data.rfqs.map(
  r=>[1,r.Code==="WIRE-KIT"?25:1,d,"Test",r.Code]);
recalc("Both routes complete");
expect(summary,"E15",0);expect(summary,"D38",0);
expect(summary,"I19",5791.04+extra+38);
expect(summary,"I20",2571.67+extra+38+25);
const wire=row("Alpha 6719 Red");
set(parts,"R"+wire,null);
recalc("Retail wire quote incomplete");
expect(summary,"C19",1);expect(summary,"C20",0);
expect(summary,"I19","Unknown");expect(summary,"I20",2571.67+extra+38+25);
expect(summary,"G36","");expect(summary,"I36","");
set(summary,"F5",null);
set(quotes,"N"+alt,null);
recalc("Incomplete alternative and no goal");
expect(summary,"I20","Unknown");expect(summary,"E21","");expect(summary,"G21","");
console.log("All saved-copy scenarios passed.");
