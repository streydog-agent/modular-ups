// Build in an isolated working directory with @oai/artifact-tool and data.json.
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
import { readFile, writeFile } from "node:fs/promises";
import assert from "node:assert/strict";

const d = JSON.parse(await readFile("data.json", "utf8"));
const wb = Workbook.create();
const names = ["Summary", "Parts", "RFQs", "Cuts", "Demand", "Catalog", "Shop", "START.HERE"];
const sheets = Object.fromEntries(names.map(name => [name, wb.worksheets.add(name)]));
const {Summary, Parts, RFQs, Cuts, Demand, Catalog, Shop} = sheets;
const guide = sheets["START.HERE"];
const meta = {sheets: {}, direct: [], totals: [], business: []};
const fontName = "Helvetica Neue";
const ink = "#233B50", blue = "#336B87", pale = "#E7F0F4", muted = "#536A79";
const entry = "#FFF3D6", edit = "#164FAB", green = "#00703B", strong = "#172B3A";
const gray = "#F2F2F2", line = "#CDDCE5", red = "#913D25", amber = "#FFF0D9";
const usd = '"$"#,##0.00', unitRate = '"$"#,##0.00####', int = "#,##0", dt = "mm/dd/yy";
const qty = '#,##0.0#######', mm = '#,##0.0###';
const date = s => new Date(s.slice(0,10) + "T00:00:00Z");
const col = i => i <= 26 ? String.fromCharCode(i+64) : col(Math.floor((i-1)/26)) + col(1+(i-1)%26);
const rg = (s,ref) => s.getRange(ref);
const put = (s,ref,val) => { rg(s,ref).values = [[val]]; };
const formula = (s,ref,str) => { rg(s,ref).formulas = [[str]]; };
const grid = (s,ref,matrix) => { rg(s,ref).values = matrix; };
const num = (s,ref,pattern) => { const r=rg(s,ref); r.setNumberFormat(pattern); r.format.horizontalAlignment="right"; };
const align = (s,ref,how) => { rg(s,ref).format.horizontalAlignment=how; };
const fill = (s,ref,color) => { rg(s,ref).format.fill=color; };
const face = (s,ref,settings) => { rg(s,ref).format.font=settings; };
const rowHeight = (s,r,h) => { rg(s,"B"+r).format.rowHeight=h; };
const range = (c,a,b) => c+a+":"+c+b;
const full = (s,c,a,b) => s.name+"!$"+c+"$"+a+":$"+c+"$"+b;
const note = (s,address,txt) => { put(s,address,txt); face(s,address,{color:muted,italic:true}); };
const edge = (s,ref,where="top",shade=line) => {
  rg(s,ref).format.borders = {[where]:{style:"thin",color:shade}};
};
function rules(s,addr,type,op,value) {
  rg(s,addr).dataValidation = {rule:{type,operator:op,formula1:value}};
}
function editCells(s,ref) {
  fill(s,ref,entry);
  face(s,ref,{color:edit});
}
function warn(s,ref,condition,critical=false) {
  rg(s,ref).conditionalFormats.addCustom(condition,{
    fill:critical?"#FBE6E1":amber,font:{color:critical?"#982F28":red,bold:true}
  });
}
function section(s,r,label,start="B",end=null,soft=false) {
  const m=meta.sheets[s.name];
  const ref=start+r+":"+(end||m.end)+r;
  put(s,"A"+r,"x");
  face(s,"A"+r,{color:"#BAC8CF"});
  put(s,start+r,label);
  fill(s,ref,soft?pale:ink);
  face(s,ref,{bold:true,color:soft?ink:"#FFFFFF"});
  align(s,ref,"left");
}
function title(s, caption, widths, last, settings={}) {
  const end=col(widths.length+1);
  const {freeze=0,lock=2,filter=null,role="input",printArea=null,color=null}=settings;
  meta.sheets[s.name]={end,last,freeze,lock:freeze?lock:0,filter,role,printArea,
                      headers:[],links:{},single:[],result:[],prose:[],center:[]};
  s.showGridLines = false;
  if(color)s.tabColor=color;
  const region=rg(s,"A2:"+end+last);
  region.format.verticalAlignment="center";
  region.format.rowHeight=14;
  region.format.font={name:fontName,size:10,color:strong};
  widths.forEach((w,i)=>{rg(s,col(i+2)+"2").format.columnWidthPx=w;});
  rg(s,"A2").format.columnWidth=2.83203125;
  rowHeight(s,2,22);
  rowHeight(s,4,6);
  put(s,"B2",caption);
  face(s,"B2",{size:14,bold:true,color:ink});
  align(s,"B2","left");
  edge(s,"B2:"+end+"2","bottom");
  put(s,"B3",s.name);
  face(s,"B3",{color:blue,bold:true});
  if(freeze) {
    s.freezePanes.freezeRows(freeze);
    s.freezePanes.freezeColumns(lock);
  }
}
function header(s,n,labels,start=2) {
  const addr=col(start)+n+":"+col(start+labels.length-1)+n;
  grid(s,addr,[labels]);
  fill(s,addr,gray);
  face(s,addr,{bold:true,color:ink});
  align(s,addr,"center");
  meta.sheets[s.name].headers.push(addr);
}
function total(s,ref) {
  fill(s,ref,pale);
  face(s,ref,{bold:true,color:ink});
  edge(s,ref,"top",blue);
}
function link(s,ref,url) {
  if(!url)return;
  assert(/^https:\/\//.test(url));
  meta.sheets[s.name].links[ref]=url;
  face(s,ref,{color:"#165B89"});
}
function calc(s,colname,first,last,rule,pattern=null,cross=false) {
  const ref=range(colname,first,last);
  const formulas=Array.from({length:last-first+1},(_,i)=>[
    typeof rule==="function"?rule(i+first):rule.replaceAll("@",String(i+first))
  ]);
  rg(s,ref).formulas=formulas;
  face(s,ref,{color:cross?green:"#000000"});
  if(pattern)num(s,ref,pattern);
}
function lines(value,chars) {
  let rows=1, used=0;
  for(const word of String(value||"").split(" ")) {
    if(used&&used+word.length>chars){rows++;used=0;}
    used+=word.length+1;
  }
  return rows;
}
function wrap(s,colname,first,values,chars) {
  const end=first+values.length-1;
  rg(s,range(colname,first,end)).format.wrapText=true;
  values.forEach((v,i)=>{
    const rows=lines(v,chars);
    if(rows>1)rowHeight(s,first+i,14*rows+2);
  });
}
function status(s,column,start,last) {
  const addr=range(column,start,last);
  warn(s,addr,'=$'+column+start+'="Need quote"');
  warn(s,addr,'=AND($'+column+start+'<>"Need quote",$'+column+start+'<>"Listed",$'+column+start+'<>"Quoted")',true);
  align(s,addr,"right");
}
const pLast=d.items.length+7, qLast=d.rfqs.length+7, cLast=d.cuts.length+7;
const dLast=d.demand.length+7;
const sourceOrder = ["Power","Control","Inverter","Station","Harness","Load","Case"];
const drows=d.demand.slice().sort((a,b)=>sourceOrder.indexOf(a.owner)-sourceOrder.indexOf(b.owner));
const catalogRows=[];
const catalogLinks=[];
for(const o of d.offers) {
  const tiers=o.USD.split(" ").map(x=>x.split("@").map(Number));
  for(const [i,[start,rate]] of tiers.entries()) {
    const max=i===tiers.length-1?Math.max(start,Number(o.Stock)):tiers[i+1][0]-1;
    const next=catalogRows.length+8;
    catalogRows.push([o.Article,o.Supplier,o.SKU,Number(o.Pack),Number(o.MOQ),Number(o.Step),
      Number(o.Stock),start,max,rate,date(o.Observed),o.MPN,o.Maker,o.Form,o.Source,
      i===0?"Open item":null,o.Note]);
    catalogLinks.push([next,o,i===0]);
  }
}
const aLast=catalogRows.length+7;
const cat=c=>full(Catalog,c,8,aLast);
const parts=c=>full(Parts,c,8,pLast);
const lots=c=>full(RFQs,c,8,qLast);
const use=c=>full(Demand,c,8,dLast);
const cut=c=>full(Cuts,c,8,cLast);
const pRef=(c)=>"$"+c+"$8:$"+c+"$"+pLast;
const inputKeys=d.sleeve;
const inspectCell=(s,ref)=>rg(s,ref).values[0][0];
console.log("Input",pLast-7,"articles,",aLast-7,"tiers,",cLast-7,"cuts");


// Enter the drivers before calculating dependent schedules.
title(Summary,"450 W modular UPS purchasing plan",
      [210,152,140,138,201,146,136,139],39,
      {color:ink,role:"output",printArea:"B2:I39"});
grid(Summary,"B5:I5",[["Kits",1,null,"Goal per kit",2000,"Retail as of",date(d.date),"HOLD"]]);
for(const ref of ["C5","F5"])editCells(Summary,ref);
rules(Summary,"C5","whole","greaterThan",0);
rules(Summary,"F5","decimal","greaterThan",0);
num(Summary,"C5",int);
num(Summary,"F5",usd);
num(Summary,"H5",dt);
for(const ref of ["C5","E5","F5","G5"])align(Summary,ref,"center");
align(Summary,"I5","center");
face(Summary,"B5:I5",{bold:true});
fill(Summary,"I5","#F8E1DB");
face(Summary,"I5",{color:"#972C24",bold:true});
formula(Summary,"D5",'=IF(COUNT(C5)=0,"Enter kits",IF(OR(C5<1,C5<>INT(C5)),"Check kits",""))');
align(Summary,"D5","right");
warn(Summary,"C5:D5",'=$D$5<>""',true);
meta.sheets.Summary.center.push("C5","F5","I5");
note(Summary,"B6","One kit includes three stations and one inverter with factory GFCI outlets. No batteries. Purchasing and construction remain on hold.");

title(Demand,"Requirements by assembly and source",
      [324,114,170,108,136,136,150,226,410,480,518],dLast,
      {freeze:7,filter:"B7:L"+dLast});
section(Demand,5,"One-kit material requirements");
note(Demand,"B6","An article goes to Parts. A fabrication code goes to RFQs. Supplier-made stock is included in its fabrication quote.");
header(Demand,7,["Article or RFQ","Area","Process","Unit","Need / kit","Fitted / kit","Scope","Source","Part or value","Detail","Reference"]);
const demandMatrix=drows.map(r=>[r.key,r.owner,r.operation,r.unit,r.qty,r.fitted,r.group,r.source,r.article,r.spec,r.reference]);
grid(Demand,"B8:L"+dLast,demandMatrix);
rg(Demand,"B8:B"+dLast).setNumberFormat("@");
rg(Demand,"J8:L"+dLast).setNumberFormat("@");
align(Demand,"H8:H"+dLast,"center");
num(Demand,"F8:G"+dLast,qty);
align(Demand,"E8:E"+dLast,"center");
let lastGroup="";
for(let i=0;i<drows.length;i++) {
  const r=drows[i];
  if(r.owner!==lastGroup){edge(Demand,"B"+(i+8)+":L"+(i+8)); lastGroup=r.owner;}
}
for(let i=8;i<=dLast;i++){
  const r=drows[i-8];
  const lineCount=Math.max(lines(r.article,40),lines(r.spec,43),lines(r.reference,45));
  if(lineCount>1)rowHeight(Demand,i,14*lineCount+3);
}
rg(Demand,"J8:L"+dLast).format.wrapText=true;
for(const c of ["F","G"]){
  let start=8,unit=drows[0].unit;
  for(let i=9;i<=dLast+1;i++){
    const next=drows[i-8]?.unit;
    if(next!==unit){
      if(unit==="ea")num(Demand,range(c,start,i-1),int);
      start=i;unit=next;
    }
  }
}
console.log("Demand complete");
title(Catalog,"Distributor price breaks and stock",
      [276,250,350,111,90,81,112,106,112,125,112,276,398,176,256,132,468],aLast,
      {freeze:7,filter:"B7:R"+aLast});
section(Catalog,5,"Retail evidence in US dollars");
note(Catalog,"B6","Filter by article and order quantity. The last tier ends at observed stock or its first unit if stock was lower. Short stock stays unpriced.");
header(Catalog,7,["Article","Distributor","Order code","Pack size","MOQ","Step","In stock","From","Through","USD / pack",
                  "Seen","Listed MPN","Maker","Pack or case","Source","Product","Basis"]);
grid(Catalog,"B8:R"+aLast,catalogRows);
rg(Catalog,"B8:D"+aLast).setNumberFormat("@");
rg(Catalog,"M8:N"+aLast).setNumberFormat("@");
align(Catalog,"L8:L"+aLast,"center");
num(Catalog,"E8:E"+aLast,mm);
num(Catalog,"F8:J"+aLast,int);
num(Catalog,"K8:K"+aLast,unitRate);
num(Catalog,"L8:L"+aLast,dt);
align(Catalog,"L8:L"+aLast,"center");
warn(Catalog,"H8:H"+aLast,"=$H8<$F8",true);
for(const [n,o,first] of catalogLinks) {
  if(first){
    edge(Catalog,"B"+n+":R"+n);
    link(Catalog,"Q"+n,o.Product);
    link(Catalog,"P"+n,o.Evidence);
  }
}
console.log("Catalog complete");


title(Parts,"Order quantities and material costs",
      [315,148,76,151,99,137,134,140,234,330,149,120,110,125,135,130,
       114,85,75,121,128,133,234,330,880,104,124,138,118,110,119,168],
      pLast,{freeze:7,filter:"B7:AG"+pLast,role:"output",printArea:"B2:K"+pLast,color:blue});
put(Parts,"B5","Kits in scope");
formula(Parts,"C5",'=IF(Summary!$D$5="",Summary!$C$5,"")');
num(Parts,"C5",int);align(Parts,"C5","center");
face(Parts,"C5",{bold:true,color:green});
note(Parts,"D5","Filter Status for open items. Enter supplier terms in R to Y. Cash is in USD.");
align(Parts,"D5","left");
put(Parts,"AA5","Sleeve cuts");
put(Parts,"AB5",d.sleeveCount);
put(Parts,"AC5","Max mm");
put(Parts,"AD5",d.sleeveLength);
put(Parts,"AE5","Sleeve");
put(Parts,"AF5",inputKeys);
num(Parts,"AB5",int);
num(Parts,"AD5",mm);
for(const ref of ["AB5","AD5","AE5"])align(Parts,ref,"center");
section(Parts,6,"Retail stock or confirmed supplier quote","B","K");
section(Parts,6,"Material value at the active price","L","Q",true);
section(Parts,6,"Pack terms","R","T");
section(Parts,6,"Supplier quote for this exact pack count","U","Y",true);
section(Parts,6,"Sourcing and fit checks","Z","Z");
section(Parts,6,"Catalog match and cost rankings","AA","AG",true);
header(Parts,7,["Article","Need / kit","Unit","Need now","Packs","USD / pack","Cash","Status","Supplier","SKU or quote",
                "Group","Fitted USD","Trim USD","Extra USD","Extra qty","Fit / kit","Pack size","MOQ","Step",
                "Quote qty","Quote USD","Quote date","Quote source","Quote reference","What to confirm",
                "Stock","List USD","Source row","Tier hits","Fit rank","Extra rank","Use"]);
grid(Parts,"B8:B"+pLast,d.items.map(r=>[r.Article]));
grid(Parts,"D8:D"+pLast,d.items.map(r=>[r.Unit]));
grid(Parts,"L8:L"+pLast,d.items.map(r=>[r.Group]));
grid(Parts,"R8:T"+pLast,d.items.map(r=>[r.Pack,r.MOQ,r.Step]));
grid(Parts,"Z8:Z"+pLast,d.items.map(r=>[r.Advice]));
grid(Parts,"AG8:AG"+pLast,d.items.map(r=>[r.Purpose]));
for(const c of ["B","K","Y"])rg(Parts,range(c,8,pLast)).setNumberFormat("@");
align(Parts,"D8:D"+pLast,"center");
num(Parts,"R8:R"+pLast,mm);
num(Parts,"S8:U"+pLast,int);
num(Parts,"V8:V"+pLast,unitRate);
num(Parts,"W8:W"+pLast,dt);
editCells(Parts,"R8:Y"+pLast);
rules(Parts,"R8:R"+pLast,"decimal","greaterThan",0);
rules(Parts,"S8:U"+pLast,"whole","greaterThan",0);
rules(Parts,"V8:V"+pLast,"decimal","greaterThanOrEqual",0);
rules(Parts,"W8:W"+pLast,"date","greaterThan",0);
for(const [i,r] of d.items.entries()) {
  const n=i+8;
  if(i===0||d.items[i-1].Group!==r.Group)edge(Parts,"B"+n+":AG"+n);
  if(r.Info)link(Parts,"B"+n,r.Info);
}
const pcalc=(c,rule,format=null,cross=false)=>calc(Parts,c,8,pLast,rule,format,cross);
pcalc("C","=SUMIFS("+use("F")+","+use("B")+",$B@)",qty,true);
pcalc("Q","=SUMIFS("+use("G")+","+use("B")+",$B@)",qty,true);
pcalc("E",'=IF($C$5="","",ROUND(C@*$C$5,7))',qty);
pcalc("F",'=IF(OR(E@="",COUNT(R@:T@)<3),"",IF(OR(R@<=0,S@<1,T@<1,S@<>INT(S@),T@<>INT(T@),AND(D@="ea",R@<>INT(R@)),AND(B@=$AF$5,R@<$AD$5)),"",ROUNDUP(MAX(E@/R@,S@,IF(B@=$AF$5,$AB$5*$C$5/INT(R@/$AD$5),0))/T@,0)*T@))',int);
pcalc("AC",'=IF(COUNTIFS('+cat("B")+',$B@)>0,MATCH($B@,'+cat("B")+',0),0)',int,true);
pcalc("AA",'=IF(AC@=0,"",INDEX('+cat("H")+',AC@))',int,true);
const matches=cat("B")+',$B@,'+cat("E")+',R@,'+cat("F")+',S@,'+cat("G")+',T@,'+
              cat("I")+',"<="&F@,'+cat("J")+',">="&F@';
pcalc("AD",'=IF(OR(AC@=0,F@=""),"",COUNTIFS('+matches+'))',int,true);
pcalc("AB",'=IF(AD@=1,SUMIFS('+cat("K")+','+matches+'),"")',unitRate,true);
pcalc("I",'=IF(E@="","Check kits",IF(OR(C@<=0,Q@<=0,Q@>C@),"Check need",IF(COUNTA(R@:Y@)=0,"Need quote",IF(F@="","Check pack",IF(COUNTA(U@:Y@)=0,'+
       'IF(AC@=0,"Need quote",IF(F@>AA@,"Stock short",IF(AND(AD@=1,AB@>0),"Listed","Check terms"))),'+
       'IF(AND(COUNT(U@:W@)=3,U@=F@,V@>=0,W@>0,LEN(TRIM(X@))>0,LEN(TRIM(Y@))>0),"Quoted",IF(AND(U@>0,U@<>F@),"Requote","Check quote")))))))');
pcalc("G",'=IF(I@="Listed",AB@,IF(I@="Quoted",V@,""))',unitRate);
pcalc("H",'=IF(G@="","",ROUND(ROUND(F@*G@*100,8),0)/100)',usd);
for(const [c,field,manual] of [["J","C","X"],["K","D","Y"]]) {
  pcalc(c,'=IF(I@="Quoted",'+manual+'@,IF(AC@=0,"",INDEX('+cat(field)+',AC@)))',null,true);
  align(Parts,c+"8:"+c+pLast,"left");
}
pcalc("M",'=IF(G@="","",ROUND(ROUND(Q@*$C$5*G@*100/R@,8),0)/100)',usd);
pcalc("N",'=IF(G@="","",ROUND(ROUND(ROUND(E@*G@*100/R@,8),0)/100-M@,2))',usd);
pcalc("O",'=IF(G@="","",ROUND(H@-SUM(M@:N@),2))',usd);
pcalc("P",'=IF(G@="","",ROUND(F@*R@-E@,7))',qty);
for(const [c,cost] of [["AE","M"],["AF","O"]]){
  pcalc(c,'=IF(OR('+cost+'@="",'+cost+'@<=0),"",COUNTIFS('+pRef(cost)+',">"&'+cost+'@)+COUNTIFS($'+cost+'$8:'+cost+'@,'+cost+'@))',int);
}
let unitsStart=8;
for(let i=1;i<=d.items.length;i++){
  const u=d.items[i-1].Unit;
  if(u===d.items[i]?.Unit)continue;
  if(u==="ea")for(const c of ["C","E","P","Q","R"])num(Parts,range(c,unitsStart,i+7),int);
  unitsStart=i+8;
}
status(Parts,"I",8,pLast);
align(Parts,"L8:L"+pLast,"center");
warn(Parts,"R8:T"+pLast,'=AND($I8="Check pack",OR(R8="",R8<=0))',true);
warn(Parts,"U8:Y"+pLast,'=OR($I8="Check quote",$I8="Requote")',true);
face(Parts,"H8:H"+pLast,{bold:true});
meta.sheets.Parts.result.push("E8:I"+pLast,"M8:Q"+pLast);
meta.business.push(["Parts!F8:F"+pLast,"A pack count requires numeric pack size, MOQ and step. Sleeve packs must yield continuous blanks."],
                   ["Parts!I8:I"+pLast,"Charge dated quotes only at the quoted pack count with supplier and reference, or exactly one stocked matching retail tier."]);
console.log("Parts complete");


title(RFQs,"Fabrication, assembly and service quotes",
      [125,258,135,127,88,99,118,93,95,128,113,162,192,159,650,346,145],
      qLast,{freeze:7,filter:"B7:R"+qLast,role:"output",printArea:"B2:N"+qLast,color:blue});
put(RFQs,"B5","Kits");
formula(RFQs,"C5","=Parts!$C$5");
meta.direct.push("RFQs!C5");
num(RFQs,"C5",int);face(RFQs,"C5",{bold:true,color:green});
note(RFQs,"D5","Quote the full lot once for the selected kit count. WIRE-KIT replaces all wire purchases only in the shop route.");
section(RFQs,6,"Required lots","B","I");
section(RFQs,6,"Enter a documented batch quote","J","N",true);
section(RFQs,6,"Work to include in the quote","O","R");
header(RFQs,7,["Code","Work package","Status","Cash","Qty","Unit","Basis qty","Scale","Kits","Batch USD","Date","Supplier","Reference",
               "Category","Quote scope","Drawing or bill","Detail rows"]);
grid(RFQs,"B8:C"+qLast,d.rfqs.map(x=>[x.Code,x.Scope]));
grid(RFQs,"G8:I"+qLast,d.rfqs.map(x=>[x.Unit,Number(x.Quantity),x.Scale]));
grid(RFQs,"O8:Q"+qLast,d.rfqs.map(x=>[x.Group,x.Basis,x.Reference]));
editCells(RFQs,"J8:N"+qLast);
rules(RFQs,"J8:J"+qLast,"whole","greaterThan",0);
rules(RFQs,"K8:K"+qLast,"decimal","greaterThanOrEqual",0);
rules(RFQs,"L8:L"+qLast,"date","greaterThan",0);
calc(RFQs,"D",8,qLast,'=IF($C$5="","Check kits",IF(COUNTA(J@:N@)=0,"Need quote",IF(AND(COUNT(J@:L@)=3,J@=$C$5,K@>=0,L@>0,LEN(TRIM(M@))>0,LEN(TRIM(N@))>0),"Quoted",IF(AND(J@>0,J@<>$C$5),"Requote","Check quote"))))');
calc(RFQs,"E",8,qLast,'=IF(D@="Quoted",K@,"")',usd);
calc(RFQs,"F",8,qLast,'=IF($C$5="","",IF(I@="Kit",H@*$C$5,H@))',int);
calc(RFQs,"R",8,qLast,"=COUNTIFS("+use("B")+",$B@)",int,true);
num(RFQs,"H8:H"+qLast,int);
num(RFQs,"J8:J"+qLast,int);
num(RFQs,"K8:K"+qLast,usd);
num(RFQs,"L8:L"+qLast,dt);
status(RFQs,"D",8,qLast);
for(const ref of ["C5","G8:G"+qLast,"I8:I"+qLast])align(RFQs,ref,"center");
warn(RFQs,"J8:N"+qLast,'=OR($D8="Check quote",$D8="Requote")',true);
wrap(RFQs,"P",8,d.rfqs.map(v=>v.Basis),63);
for(const [i,r] of d.rfqs.entries()){
  if(i===0||d.rfqs[i-1].Group!==r.Group)edge(RFQs,"B"+(i+8)+":R"+(i+8));
}
face(RFQs,"B"+qLast+":C"+qLast,{bold:true,color:blue});
meta.business.push(["RFQs!D8:D"+qLast,"Require kit count, nonnegative batch amount, date, supplier and reference before including a quote."]);
meta.sheets.RFQs.result.push("D8:F"+qLast);
title(Cuts,"Wire blanks for the shop quote",
      [209,83,123,145,116,117,98,113,110,136,356,201],
      cLast,{freeze:7,filter:"B7:M"+cLast,role:"output",printArea:"B2:K"+cLast});
put(Cuts,"B5","Kits");
formula(Cuts,"C5","=Parts!$C$5");meta.direct.push("Cuts!C5");
num(Cuts,"C5",int);face(Cuts,"C5",{bold:true,color:green});
note(Cuts,"D5","Quote trial blanks from continuous stock. Integral leads and alternate postures are excluded. All lengths are in millimeters.");
section(Cuts,6,"One-kit cut schedule","B","I");
section(Cuts,6,"This run","J","K",true);
section(Cuts,6,"Connection and record","L","M");
header(Cuts,7,["Article","AWG","Area","Piece","Cuts / kit","Trial mm","± mm","Fit mm","Cuts now","Reserve mm","Endpoints","Source"]);
grid(Cuts,"B8:I"+cLast,d.cuts.map(r=>[r.key,r.awg,r.owner,r.piece,r.count,r.trial,r.tolerance,r.final]));
grid(Cuts,"L8:M"+cLast,d.cuts.map(r=>[r.ends,r.source]));
num(Cuts,"C8:C"+cLast,int);
align(Cuts,"C5","center");align(Cuts,"C8:C"+cLast,"center");
num(Cuts,"F8:F"+cLast,int);
num(Cuts,"G8:I"+cLast,mm);
calc(Cuts,"J",8,cLast,'=IF($C$5="","",F@*$C$5)',int);
calc(Cuts,"K",8,cLast,'=IF(J@="","",ROUND(J@*SUM(G@:H@),4))',mm);
for(const [i,r] of d.cuts.entries()) {
  if(i===0||d.cuts[i-1].key!==r.key)edge(Cuts,"B"+(i+8)+":M"+(i+8));
}
console.log("Quotes and cuts complete");


const libFirst=8+d.tools.length, libLast=libFirst+d.library.length-1;
title(Shop,"Tooling and JLCPCB assembly references",
      [245,236,245,152,159,158,132,137,120,270,522],
      libLast,{freeze:7,filter:"B7:L"+libLast});
note(Shop,"B5","Excluded from totals. Tools show individual purchase prices. JLCPCB rates use one kit before losses or fees. Confirm stock and assembly terms.");
section(Shop,6,"Shop tooling and assembly-only component listings");
header(Shop,7,["Article","Source","SKU","Route","Stock","Reference qty","Tier from","USD each","Seen","Maker","Use and qualification"]);
const benchMatrix = d.tools.map(r=>[r.Article,r.Supplier,r.SKU,"Tool purchase",Number(r.Stock),1,1,
  Number(r.USD.split("@")[1].split(" ")[0]),date(r.Observed),r.Maker,r.Basis]);
const libMatrix = d.library.map(r=>[r.Article,"JLCPCB",r.SKU,r.Line==="base"?"Basic":"Extended",
  r.Availability==="InStock"?"In stock":"Out of stock",r.Kit,r.Break,r.Unit,date(r.Observed),r.Maker,
  "Assembly only. Check availability for the full lot."]);
grid(Shop,"B8:L"+libLast,benchMatrix.concat(libMatrix));
num(Shop,"F8:F"+(libFirst-1),int);
rg(Shop,"B8:D"+libLast).setNumberFormat("@");
num(Shop,"G8:H"+libLast,int);
num(Shop,"I8:I"+(libFirst-1),usd);
num(Shop,"I"+libFirst+":I"+libLast,unitRate);
num(Shop,"J8:J"+libLast,dt);
align(Shop,"J8:J"+libLast,"center");
align(Shop,"F"+libFirst+":F"+libLast,"right");
warn(Shop,"F"+libFirst+":F"+libLast,'=$F'+libFirst+'="Out of stock"',true);
wrap(Shop,"L",8,d.tools.map(r=>r.Basis),50);
for(const [i,t] of d.tools.entries()){
  link(Shop,"C"+(8+i),t.Evidence);
  link(Shop,"D"+(8+i),t.Product);
}
edge(Shop,"B"+libFirst+":L"+libFirst);
for(const [i,t] of d.library.entries())link(Shop,"D"+(i+libFirst),t.Source);
console.log("Shop complete");


section(Summary,7,"Stock needed for this run");
header(Summary,8,["Material","Articles","Priced","Open","Fitted USD","Trim USD","Surplus USD","Buy USD"]);
grid(Summary,"B9:B14",d.groups.map(g=>[g]));
calc(Summary,"C",9,14,"=COUNTIFS("+parts("L")+",$B@)",int);
calc(Summary,"D",9,14,'=COUNTIFS('+parts("L")+',$B@,'+parts("I")+',"Listed")+COUNTIFS('+parts("L")+',$B@,'+parts("I")+',"Quoted")',int);
calc(Summary,"E",9,14,"=C@-D@",int);
for(const [c,field] of [["F","M"],["G","N"],["H","O"],["I","H"]]) {
  calc(Summary,c,9,14,'=IF($D@>0,SUMIFS('+parts(field)+','+parts("L")+',$B@),"")',usd);
  formula(Summary,c+"15",'=IF($D15>0,SUM('+c+'9:'+c+'14),"")');
}
put(Summary,"B15","Priced stock");
for(const c of ["C","D","E"])formula(Summary,c+"15","=SUM("+c+"9:"+c+"14)");
num(Summary,"C15:E15",int);
num(Summary,"F15:I15",usd);
total(Summary,"B15:I15");
meta.totals.push("Summary!C15:E15");
warn(Summary,"E9:E14","=$E9>0");
note(Summary,"B16","Fitted value covers installed quantities. Trim allows for rough cuts. Surplus is the value left after those cuts and order rounding.");
section(Summary,17,"Two ways to source wire");
header(Summary,18,["Purchasing route","Open parts","Open lots","Other stock","Wire USD","Services","Known USD","Full cost"]);
put(Summary,"B19","Buy retail stock");
put(Summary,"B20","Shop supplies cuts");
formula(Summary,"C19","=E15");
formula(Summary,"C20","=E15-E12");
const mainQuote=lots("O")+',"<>Alternative"';
const wireQuote=lots("O")+',"Alternative"';
formula(Summary,"D19",'=COUNTIFS('+mainQuote+','+lots("D")+',"<>Quoted")');
formula(Summary,"D20",'=D19+COUNTIFS('+wireQuote+','+lots("D")+',"<>Quoted")');
formula(Summary,"E19",'=IF(D15>D12,ROUND(I15-SUM(I12),2),"")');
formula(Summary,"E20","=E19");
formula(Summary,"F19","=I12");
formula(Summary,"F20",'=IF(COUNTIFS('+wireQuote+','+lots("D")+',"Quoted")>0,SUMIFS('+lots("E")+','+wireQuote+'),"")');
formula(Summary,"G19","=E38");
formula(Summary,"G20","=G19");
calc(Summary,"H",19,20,'=IF(COUNT(E@:G@)>0,SUM(E@:G@),"")',usd);
calc(Summary,"I",19,20,'=IF($D$5<>"","Check kits",IF(OR(C@>0,D@>0),"Unknown",H@))',usd);
num(Summary,"C19:D20",int);
num(Summary,"E19:H20",usd);
face(Summary,"H19:I20",{bold:true,color:ink});
warn(Summary,"I19:I20",'=OR($I19="Unknown",$I19="Check kits")');
meta.direct.push("Summary!C19","Summary!E20","Summary!F19","Summary!G19:G20");
grid(Summary,"B21:I21",[["Fitted plus trim",null,"Run goal",null,"Difference",null,"Stock short",null]]);
formula(Summary,"C21",'=IF(D15>0,SUM(F15:G15),"")');
formula(Summary,"E21",'=IF(AND($D$5="",COUNT(F5)>0,F5>0),C5*F5,"")');
formula(Summary,"G21",'=IF(COUNT(C21,E21)=2,C21-E21,"")');
formula(Summary,"I21",'=COUNTIFS('+parts("I")+',"Stock short")');
for(const c of ["C","E","G"])num(Summary,c+"21",usd);
num(Summary,"I21",int);
total(Summary,"B21:I21");
for(const ref of ["D21","F21","H21"])align(Summary,ref,"center");
warn(Summary,"G21",'=AND($G21<>"",$G21>0)');
note(Summary,"B22","Known costs omit open parts and lots. WIRE-KIT replaces retail wire. The goal comparison uses fitted value plus trim.");
section(Summary,23,"Largest fitted costs","B","E");
section(Summary,23,"Largest surplus costs","F","I",true);
header(Summary,24,["Article","Use","Group","Fitted USD","Article","Use","Group","Surplus USD"]);
for(const [c,rank,field] of [["B","AE","B"],["C","AE","AG"],["D","AE","L"],["E","AE","M"],
                             ["F","AF","B"],["G","AF","AG"],["H","AF","L"],["I","AF","O"]]) {
  calc(Summary,c,25,27,'=IF(COUNT('+parts(rank)+')<ROWS($A$25:$A@),"",INDEX('+parts(field)+',MATCH(ROWS($A$25:$A@),'+parts(rank)+',0)))',
       (c==="E"||c==="I")?usd:null);
}
align(Summary,"F25:F27","center");
rowHeight(Summary,28,6);
section(Summary,29,"Required quotes by category","B","E");
section(Summary,29,"Wire lengths and value","F","I",true);
header(Summary,30,["Category","Lots","Open","Quoted USD","Wire","Quantity","Unit","Value USD"]);
grid(Summary,"B31:B37",d.routes.map(x=>[x]));
calc(Summary,"C",31,37,'=COUNTIFS('+lots("O")+',$B@)',int);
calc(Summary,"D",31,37,'=COUNTIFS('+lots("O")+',$B@,'+lots("D")+',"<>Quoted")',int);
calc(Summary,"E",31,37,'=IF(C@>D@,SUMIFS('+lots("E")+','+lots("O")+',$B@),"")',usd);
put(Summary,"B38","Required lots");
formula(Summary,"C38","=SUM(C31:C37)");
formula(Summary,"D38","=SUM(D31:D37)");
formula(Summary,"E38",'=IF(C38>D38,SUM(E31:E37),"")');
num(Summary,"C38:D38",int);num(Summary,"E38",usd);
total(Summary,"B38:E38");
meta.totals.push("Summary!C38:D38");
warn(Summary,"D31:D37","=$D31>0");
grid(Summary,"F31:F36",[["Rough blanks"],["Fitted"],["Trim allowance"],["Total required"],["Excess stock"],["Total purchased"]]);
grid(Summary,"H31:H36",[["pieces"],["mm"],["mm"],["mm"],["mm"],["mm"]]);
align(Summary,"H31:H36","center");
formula(Summary,"G31",'=IF($D$5<>"","",SUM('+cut("J")+'))');
formula(Summary,"G32",'=IF($D$5<>"","",ROUND(SUMIFS('+parts("Q")+','+parts("L")+',$B$12)*$C$5,4))');
formula(Summary,"G33",'=IF($D$5<>"","",ROUND(G34-G32,4))');
formula(Summary,"G34",'=IF($D$5<>"","",ROUND(SUM('+cut("K")+'),4))');
formula(Summary,"G35",'=IF(E12>0,"",ROUND(SUMIFS('+parts("P")+','+parts("L")+',$B$12),4))');
formula(Summary,"G36",'=IF(E12>0,"",SUM(G34:G35))');
for(const [n,expr] of [[32,"F12"],[33,"G12"],[34,"SUM(F12:G12)"],[35,"H12"],[36,"I12"]]){
  formula(Summary,"I"+n,'=IF($E$12>0,"",'+expr+')');
}
num(Summary,"G31",int);num(Summary,"G32:G36",mm);num(Summary,"I32:I36",usd);
total(Summary,"F36:I36");
note(Summary,"F37","Wire values need prices on all 25 lines.");
note(Summary,"F38","Retail prices cover 24 full 100 ft spools and one wire by the inch.");
note(Summary,"B39","Enter kit count above. Open Parts for orders and RFQs for fabrication, assembly and delivery. START.HERE explains how to update a quote.");
meta.sheets.Summary.result.push("C9:I15","C19:I20","C31:E38","G31:G36","I32:I36");
meta.sheets.Summary.prose.push("B6","B16","B22","B39");
meta.business.push(["Summary!G21","Compare the priced run against its goal only when both values exist."],
                   ["Summary!B25:I27","Display a ranking only when the source contains enough positively valued lines."],
                   ["Summary!I32:I36","Show wire allocations only when prices cover every required wire article."]);
console.log("Summary complete");


title(guide,"Start here | For your agent (and you)",[220,681,663],28,
      {color:"#708773",role:"output",printArea:"B2:D28"});
section(guide,5,"Update the plan");
header(guide,6,["Where","What to enter or check","Expected result"]);
const help = [
  ["Summary C5 and F5","Enter a whole number of complete kits. The initial $2,000 goal per kit is a planning reference.","Demand and stock checks follow the kit count. A red input needs correction."],
  ["Parts B to Q","Filter Status for Need quote or Stock short. Underlined items open a listing, lookup or drawing.","Packs reflect order minimums. A blank cash amount marks missing coverage."],
  ["Parts R to T","Enter usable units per pack, minimum packs and the order increment. For wire, use millimeters per sale unit.","The formula rounds up to a full step. Changing catalog terms requires a matching quote."],
  ["Parts U to Y","Enter the pack count from F, USD per pack, date, supplier and quote reference. Use zero only for a documented inclusion.","Quoted replaces the listed price. A partial entry blocks that line. A changed pack count requires a new quote."],
  ["RFQs J to N","Enter the kit count, USD for the entire lot, date, supplier and quote number. Use zero with a reference for work included elsewhere.","Kit quantities scale with the build. Run quantities cover setup once. Changing the kit count invalidates old quotes."],
  ["RFQs and Cuts","Ask for a single WIRE-KIT materials quote for every listed cut. Keep preparation and assembly in their labor lots.","The shop route includes this quote in place of all wire lines. Both routes retain the other items and services."],
  ["Summary","Review open articles and lots by route. Refresh the dated evidence before any purchasing decision.","Full cost stays unknown until the route has no remaining gaps. Prices never release hardware."],
];
grid(guide,"B7:D13",help);
section(guide,15,"Read the source records");
header(guide,16,["Records","What they cover","What still needs confirmation"]);
const docs=[
  ["Demand","Seven boards have 1,490 fitted positions. Count three Power, three Control and one Inverter. Omit DNP, land and chassis sites.","Station also covers the chassis resistors and all four dock groups. Each fabrication code belongs to one RFQ."],
  ["Lead hardware","Each kit has three Mueller clip pairs, three 01500603Z holders and three sealed 19164-0077 splices.","Three 20 A fuses belong to the leads. The fourth 0314020.MXP belongs to the inverter. Factory holder tails are included."],
  ["Cuts","Reserve adds the positive tolerance to each trial cut. Clip leads use blue for A/high and orange for B/low.","Green/yellow is the fixed protective bond. Match material, gauge and color. Check continuous lengths and cutting loss."],
  ["Catalog","Unit prices are USD per sale unit. MOQ means minimum order quantity. Stock and order steps use these sale units.","Verify current stock, fees and increments. A one-unit step on a retail feed requires seller confirmation."],
  ["Shop","JLCPCB keeps library parts for assembly. Reference prices use one kit before losses. The seven tool prices are for comparison.","Confirm stock and losses. Quote press setup, JST and fine-wire tools under FIX-ELEC. Resolve Anderson die selection."],
  ["Assembly costs","Quote labor separately from materials. If the shop supplies a listed part, document the inclusion on that part line.","Use a zero-price quote only for items included in a documented lot. Verify each part is billed once."],
  ["Hardware hold","The 48 V DC appliance has factory GFCI outlets. TRC lists 110 V AC. Confirm the 120 V 60 Hz setting and mechanical fit.","Release decisions remain separate. No purchase, physical assembly, programming or energizing is authorized."],
  ["Supplier identity","Aratas formerly operated as Omron Components. Confirm markings and revision. Molex codes may show a leading zero and omit the dash.","Orders require exact manufacturer, device, packaging and finish. Verify DIN 7991 head dimensions and any fitted trim."],
  ["Catalog input","Retail links keep the original listing when a quote is active. Project files record the observation time and evidence digest.","Use the dated quote fields for replacements. Keep complete rows together when filtering or sorting."],
  ["Project basis","Station and Harness purchase tables, Case and Load bills, assembly exports and individual wire schedules supply the material demand.","Units are pieces, millimeters or milliliters as shown. For adhesives and solder use usable volume after process losses."],
];
grid(guide,"B17:D26",docs);
for(const [first,arr] of [[7,help],[17,docs]]){
  const last=first+arr.length-1;
  rg(guide,"B"+first+":D"+last).format.wrapText=true;
  face(guide,"B"+first+":B"+last,{bold:true,color:ink});
  for(const [i,row] of arr.entries()){
    const n=i+first;
    rowHeight(guide,n,30);
    if(i>0)edge(guide,"B"+n+":D"+n);
  }
}
link(guide,"B24","https://www.aratas.com/us-en/");
rowHeight(guide,14,7);rowHeight(guide,27,7);
note(guide,"B28","Blue text on pale yellow marks editable values. A dated listing is a planning estimate. Unpriced work has no amount until documented.");
meta.sheets[guide.name].prose.push("B7:D13","B17:D26","B28");
console.log("Guide complete");


wb.recalculate();
console.log("Recalculated");
const audit=await wb.inspect({kind:"region",sheetId:"Summary",range:"B8:I22",maxChars:2600,tableMaxRows:16,tableMaxCols:8});
console.log(audit.ndjson);
const bad=await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:10},maxChars:1200});
console.log(bad.ndjson);
const expected = {F15:2721.69,G15:15.43,H15:3053.92,I15:5791.04,D15:200,E15:61,I19:"Unknown",E19:2571.67,
                  G31:363,G32:38080.3065,G34:43001.4,G35:713918.6,G36:756920,I21:8,C38:38,D38:38};
const same=(a,b)=>typeof b==="number"?Number.isFinite(a)&&Math.abs(a-b)<0.000001:(a??"")===(b??"");
const errors=[];
for(const [ref,amount] of Object.entries(expected)){
  const got=inspectCell(Summary,ref);
  if(!same(got,amount))errors.push([ref,got,amount]);
}
for(const [i,line] of d.items.entries()){
  for(const [c,field] of Object.entries({C:"Need",E:"Need",F:"Packs",H:"CashUSD",I:"Status",M:"FittedUSD",N:"TrimUSD",O:"ExcessUSD",P:"ExcessQty",Q:"Fitted",AA:"Stock"})){
    const got=inspectCell(Parts,c+(8+i));
    if(!same(got,line[field]))errors.push([line.Article,c+(8+i),got,line[field]]);
  }
}
console.log("Failures",errors.length,JSON.stringify(errors.slice(0,20)));
console.log("Sample",JSON.stringify(rg(Parts,"B8:AG8").values));
console.log("Drivers",JSON.stringify(rg(Summary,"B25:I27").values));
await writeFile("meta.json",JSON.stringify(meta));
if(errors.length)throw new Error("Price reconciliation failed");
if(!process.env.NO_RENDER){
  const views=[["Summary","A1:I39"],["Parts","A1:K19"],["Parts","L4:Y16"],["Parts","Z4:AG14"],
    ["RFQs","A1:N14"],["RFQs","O4:R16"],["Cuts","A1:M17"],["Demand","A1:L16"],["Demand","B601:L612"],
    ["Catalog","A1:K16"],["Catalog","L4:R15"],["Shop","A1:L18"],["START.HERE","A1:D28"]];
  for(const [sheetName,area] of views){
    if(process.env.RENDER_ONLY&&!process.env.RENDER_ONLY.split(",").includes(sheetName))continue;
    const blob=await wb.render({sheetName,range:area,scale:1});
    await writeFile(sheetName+"-"+area.replace(":","-")+".png",new Uint8Array(await blob.arrayBuffer()));
    console.log("Rendered",sheetName,area);
  }
}
console.log("Exporting");
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save("Purchasing.xlsx");
console.log("Export complete");
