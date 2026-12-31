"use strict";
const $ = id => document.getElementById(id);
const SEVS = ["BLOCKER","CRITICAL","MAJOR","MINOR","INFO","UNKNOWN"];
const COLORS = {BLOCKER:"#e87886",CRITICAL:"#ef9a68",MAJOR:"#e0c36b",MINOR:"#6facf0",INFO:"#a6aebf",UNKNOWN:"#aa96df"};
const STATES = {pending:"A revisar",confirmed:"Confirmado",false_positive:"Falso positivo",resolved:"Resolvido",accepted:"Risco aceito"};
const STORAGE = "securescan-workspace-v1";
let issues = [], decisions = {}, selected = null, feedbackTimer;
const current = id => decisions[id]?.state || "pending";
function feedback(message){$("feedback").textContent=message;clearTimeout(feedbackTimer);feedbackTimer=setTimeout(()=>$("feedback").textContent="",6500);}
function save(){try{localStorage.setItem(STORAGE,JSON.stringify({issues,decisions}));return true;}catch{feedback("Armazenamento local indisponível; alterações ficam somente nesta sessão.");return false;}}
function restore(){try{const raw=localStorage.getItem(STORAGE);if(!raw)return false;const state=JSON.parse(raw);if(!Array.isArray(state.issues)||!state.decisions||typeof state.decisions!=="object")return false;issues=state.issues;decisions=state.decisions;return true;}catch{return false;}}
function elem(tag,text,className){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(className)node.className=className;return node;}
function badge(sev){const tag=elem("span",sev,"tag");tag.style.color=COLORS[sev]||COLORS.UNKNOWN;return tag;}
function setProjects(){const old=$("project").value;$("project").replaceChildren(new Option("Todos",""));const names=[...new Set(issues.map(x=>x.project))].sort();for(const p of names)$("project").append(new Option(p,p));if(names.includes(old))$("project").value=old;}
function filtered(){
  const term=$("search").value.trim().toLowerCase(), project=$("project").value, sev=$("severity").value, status=$("status-filter").value;
  return issues.filter(x=>(!project||x.project===project)&&(!sev||x.severity===sev)&&(!status||current(x.id)===status)&&(!term||[x.message,x.rule,x.project,x.component,x.key].some(v=>String(v).toLowerCase().includes(term)))).sort((a,b)=>Number(current(a.id)!=="pending")-Number(current(b.id)!=="pending")||(b.priority.score??-1)-(a.priority.score??-1)||a.key.localeCompare(b.key));
}
function renderStats(){
  const pending=issues.filter(x=>current(x.id)==="pending").length;
  $("total").textContent=issues.length;$("pending").textContent=pending;$("urgent").textContent=issues.filter(x=>["Urgente","Alta"].includes(x.priority.label)&&["pending","confirmed"].includes(current(x.id))).length;$("reviewed").textContent=issues.length-pending;$("progress").textContent=(issues.length?Math.round(100*(issues.length-pending)/issues.length):0)+"% da base triada";
  $("distribution").replaceChildren();$("severity-legend").replaceChildren();
  for(const severity of SEVS){const n=issues.filter(x=>x.severity===severity).length;if(n){const segment=elem("div",undefined,"segment");segment.style.width=(100*n/issues.length)+"%";segment.style.background=COLORS[severity];segment.title=severity+": "+n;$("distribution").append(segment);}const item=elem("span");const dot=elem("i");dot.style.background=COLORS[severity];item.append(dot,document.createTextNode(severity+" "+n));$("severity-legend").append(item);}
  $("status-bars").replaceChildren();for(const [state,label] of Object.entries(STATES)){const group=elem("div");group.append(elem("strong",issues.filter(x=>current(x.id)===state).length),elem("small",label));$("status-bars").append(group);}
}
function renderList(){
  const rows=filtered();$("count").textContent=rows.length+" de "+issues.length+" alertas";$("list").replaceChildren();
  if(!rows.length){$("list").append(elem("p","Nenhum alerta corresponde aos filtros."));return;}
  for(const x of rows){const btn=elem("button",undefined,"alert"+(selected===x.id?" selected":""));btn.type="button";btn.setAttribute("aria-pressed",String(selected===x.id));const left=elem("div"),right=elem("div",undefined,"right");left.append(elem("div",x.message,"alert-title"),elem("p",x.project+" · "+x.key+" · "+x.rule),elem("small",STATES[current(x.id)]));right.append(badge(x.severity),elem("small",x.priority.label));btn.append(left,right);btn.addEventListener("click",()=>{selected=x.id;renderList();renderDetail();if(window.innerWidth<=900)$("detail").scrollIntoView({block:"start",behavior:"smooth"});});$("list").append(btn);}
}
function renderDetail(){
  const x=issues.find(x=>x.id===selected);$("detail-empty").hidden=!!x;$("detail").hidden=!x;if(!x)return;
  $("key").textContent=x.key;$("severity-tag").textContent=x.severity;$("severity-tag").style.color=COLORS[x.severity]||COLORS.UNKNOWN;$("message").textContent=x.message;$("location").textContent=x.component+(x.line?":"+x.line:"");$("detail-project").textContent=x.project;$("kind").textContent=x.kind;$("rule").textContent=x.rule;$("source-status").textContent=x.source_status;$("score").textContent=x.priority.score===null?x.priority.label:x.priority.score+"/100 · "+x.priority.label;$("basis").textContent=x.priority.basis;$("decision-status").value=current(x.id);$("reason").value="";
  const history=decisions[x.id]?.history||[];$("history").replaceChildren();
  if(!history.length)$("history").append(elem("p","Ainda não há decisões registradas."));
  for(const entry of [...history].reverse()){const item=elem("article");item.append(elem("strong",STATES[entry.state]),elem("p",entry.reason),elem("small",new Date(entry.at).toLocaleString("pt-BR")));$("history").append(item);}
}
function render(){setProjects();renderStats();renderList();renderDetail();}
async function demo(){const result=await fetch("/api/demo");if(!result.ok)throw new Error("Não foi possível carregar a demonstração.");const data=await result.json();issues=data.issues;decisions={};selected=issues[0]?.id||null;save();render();}
function csvValue(value){let str=String(value??"");if(/^[\s]*[=+@-]/.test(str)||/^[\t\r\n]/.test(str))str="'"+str;return '"'+str.replaceAll('"','""')+'"';}
$("download").addEventListener("click",()=>{const headers=["chave","projeto","regra","componente","linha","mensagem","severidade","tipo","prioridade","status","ultima_justificativa"];const rows=filtered().map(x=>[x.key,x.project,x.rule,x.component,x.line,x.message,x.severity,x.kind,x.priority.score,STATES[current(x.id)],decisions[x.id]?.history?.at(-1)?.reason||""]);const csv=[headers,...rows].map(row=>row.map(csvValue).join(",")).join("\r\n");const url=URL.createObjectURL(new Blob(["\ufeff",csv],{type:"text/csv;charset=utf-8"}));const a=elem("a");a.href=url;a.download="securescan-triagem.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);feedback(rows.length+" alertas exportados.");});
$("import").addEventListener("click",()=>$("file").click());
$("file").addEventListener("change",async()=>{const file=$("file").files[0];$("file").value="";if(!file)return;if(file.size>2*1024*1024){feedback("O arquivo deve ter até 2 MB.");return;}
  try{const response=await fetch("/api/import",{method:"POST",headers:{"Content-Type":"application/json"},body:await file.text()});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Falha na importação.");const map=new Map(issues.map(x=>[x.id,x]));let novel=0;for(const x of result.issues){if(!map.has(x.id))novel++;map.set(x.id,x);}if(map.size>3000)throw new Error("Limite local de 3.000 alertas. Exporte a fila ou restaure a demonstração.");issues=[...map.values()];if(!selected)selected=issues[0]?.id||null;const stored=save();render();if(stored)feedback(novel+" novos alertas; "+(result.issues.length-novel)+" atualizados; "+result.duplicates+" duplicados no arquivo. Decisões existentes preservadas.");}catch(err){feedback(err.message);}});
$("decision").addEventListener("submit",e=>{e.preventDefault();if(!selected)return;const state=$("decision-status").value,reason=$("reason").value.trim();if(!reason){feedback("Informe uma justificativa.");return;}const old=decisions[selected]?.history||[];if(old.length>=100){feedback("Limite de 100 decisões por alerta atingido.");return;}decisions[selected]={state,history:[...old,{state,reason,at:new Date().toISOString()}]};const stored=save();render();if(stored)feedback("Decisão registrada neste navegador.");});
$("reset").addEventListener("click",async()=>{if(!window.confirm("Restaurar a base fictícia? Alertas importados e decisões locais serão substituídos."))return;try{await demo();feedback("Demonstração restaurada.");}catch(err){feedback(err.message);}});
for(const id of ["project","severity","status-filter"])$(id).addEventListener("change",renderList);$("search").addEventListener("input",renderList);
$("clear").addEventListener("click",()=>{for(const id of ["project","severity","status-filter","search"])$(id).value="";renderList();});
(async()=>{try{if(restore()){selected=issues[0]?.id||null;render();}else await demo();}catch(err){feedback(err.message);}})();
