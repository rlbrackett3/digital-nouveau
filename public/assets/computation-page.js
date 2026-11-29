/* Digital Nouveau computation KB — vault knowledge/dra-lab/{grasshopper,design-tools} */
const COMP={ENTRIES:[]};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
let filterQ='',filterGroup='all',openId=null;

function matches(e){
 const hay=(e.title+' '+e.tags.join(' ')+' '+e.body_html.replace(/<[^>]*>/g,' ')).toLowerCase();
 return !filterQ||hay.includes(filterQ);
}
function panel(e){
 return `<div class="h">UPDATED</div><div class="l">&gt;&nbsp; ${esc(e.updated)}</div>`+
 (e.tags.length?`<div class="h">TAGS</div><div class="l">&gt;&nbsp; ${e.tags.map(t=>`<span class="dim">${esc(t)}</span>`).join('  ')}</div>`:'')+
 `<div class="h">NOTE</div><div class="det phdoc">${e.body_html}</div>`+
 (e.bib?`<div class="h">BIBLIOGRAPHY</div><div class="l">${e.bib}</div>`:'');
}
function render(){
 const rows=COMP.ENTRIES.filter(matches);
 document.getElementById('lib-count').textContent=rows.length+' of '+COMP.ENTRIES.length+' notes';
 let html='';
 const groups=[...new Set(COMP.ENTRIES.map(e=>e.group))];
 for(const g of groups){
  const arr=rows.filter(e=>e.group===g);
  if(filterGroup!=='all'&&filterGroup!==g)continue;
  html+=`<div class="zone-title sect">${esc(g)}</div>`+(arr.length?arr.map(e=>
   `<div class="row click" onclick="toggle('${e.key}')"><span>${esc(e.title)} <span class="dim">&nbsp;${e.tags.slice(0,3).map(t=>'#'+esc(t)).join(' ')}</span></span><span class="ry">${esc(e.updated)}</span></div>
    <div class="panel" id="p-${e.key}">${panel(e)}</div>`).join(''):'<div class="l">&nbsp; <span class="dim">no matches</span></div>')+'<br>';
 }
 document.getElementById('library').innerHTML=html||'<div class="l">&gt;&nbsp; <span class="dim">no matches</span></div>';
 openId=null;
}
function toggle(id){
 const p=document.getElementById('p-'+id);if(!p)return;
 if(openId&&openId!==id){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open')}
 if(openId===id){p.classList.remove('open');openId=null;return}
 p.classList.add('open');openId=id;
}
function setGroup(g){filterGroup=g;document.querySelectorAll('.tchip').forEach(c=>c.classList.toggle('on',c.dataset.g===g));render()}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&openId){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open');openId=null}
 if(e.key==='/'&&document.activeElement.id!=='comp-filter'){e.preventDefault();document.getElementById('comp-filter').focus()}
});
fetch('/assets/data/computation-v1.json').then(r=>r.json()).then(D=>{
 COMP.ENTRIES=D.ENTRIES;
 document.getElementById('groups').innerHTML=['all',...new Set(COMP.ENTRIES.map(e=>e.group))].map(g=>
  `<span class="tchip${g==='all'?' on':''}" data-g="${esc(g)}" onclick="setGroup('${esc(g)}')">${esc(g)}</span>`).join('');
 document.getElementById('comp-filter').addEventListener('input',ev=>{filterQ=ev.target.value.toLowerCase().trim();render()});
 render();
}).catch(()=>{document.getElementById('library').innerHTML='<div class="l">&gt;&nbsp; computation data unavailable</div>'});
