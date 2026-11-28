/* Digital Nouveau architecture-philosophy KB — vault arch-philosophy-kb (thinkers + themes graph) */
const PH={PEOPLE:[],DOCS:[]};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
let filterQ='',openId=null;
const bar=s=>'▰'.repeat(Math.round(s*5))+'▱'.repeat(5-Math.round(s*5));
const pkey=k=>PH.PEOPLE.find(p=>p.key===k);

function relRow(r){
  const t=pkey(r.to);
  const label=t?`<span class="clk" onclick="event.stopPropagation();openPerson('${r.to}')">${esc(t.name)}</span>`
               :`<span class="dim">${esc(r.to.replace(/-/g,' '))} <i>planned</i></span>`;
  return `<div class="l">&gt;&nbsp; ${esc(r.type||'rel')} → ${label} <span class="sbar" title="${r.strength}">${bar(r.strength)}</span>${r.evidence?`<div class="l dime">${esc(r.evidence)}</div>`:''}</div>`;
}
function lines(arr,cls){return (arr||[]).map(x=>`<div class="l ${cls||''}">&gt;&nbsp; <b>${esc(x.type)}</b> — ${esc(x.text)}${x.evidence?` <span class="dime">${esc(x.evidence)}</span>`:''}</div>`).join('')}
function personPanel(p){
 return (p.thesis?`<div class="h">CORE THESIS</div><div class="l thesis">${esc(p.thesis)}</div>`:'')
 +(p.problem?`<div class="h">PROBLEM</div><div class="l">${esc(p.problem)}</div>`:'')
 +(p.motivation?`<div class="h">MOTIVATION</div><div class="l">${esc(p.motivation)}</div>`:'')
 +(p.contributions.length?`<div class="h">CONTRIBUTIONS</div>`+lines(p.contributions):'')
 +(p.limitations.length?`<div class="h">LIMITATIONS</div>`+lines(p.limitations,'dime'):'')
 +(p.futures.length?`<div class="h">OPEN DIRECTIONS</div>`+lines(p.futures):'')
 +(p.rels.length?`<div class="h">CONNECTIONS</div>`+p.rels.map(relRow).join(''):'');
}
function matchesText(s){return !filterQ||s.toLowerCase().includes(filterQ)}
function render(){
 const people=PH.PEOPLE.filter(p=>matchesText(p.name+' '+(p.thesis||'')));
 const groups={seed:[],outsider:[]};
 people.forEach(p=>(groups[p.group]=groups[p.group]||[]).push(p));
 let html='';
 const sec=(title,arr)=>{ if(!arr.length)return;
  html+=`<div class="zone-title sect">${title}</div>`+arr.map(p=>
   `<div class="row click" id="row-${p.key}" onclick="toggle('${p.key}')"><span>${esc(p.name)}</span><span class="ry">${p.rels.length} links</span></div>
    <div class="panel" id="p-${p.key}">${personPanel(p)}</div>`).join('')+'<br>';};
 sec('SEED THINKERS',groups.seed||[]);
 sec('OUTSIDERS',groups.outsider||[]);
 const docs=PH.DOCS.filter(d=>matchesText(d.title+' '+d.html.slice(0,400)));
 if(docs.length){
  html+=`<div class="zone-title sect">THEMES</div>`+docs.filter(d=>d.section==='themes').map(docRow).join('')+'<br>';
  html+=`<div class="zone-title sect">CONNECTIONS &amp; SYNTHESIS</div>`+docs.filter(d=>d.section!=='themes').map(docRow).join('');
 }
 document.getElementById('ph-body').innerHTML=html||'<div class="l">&gt;&nbsp; <span class="dim">no matches</span></div>';
 document.getElementById('ph-count').textContent=PH.PEOPLE.length+' thinkers · '+PH.DOCS.length+' field docs';
 openId=null;
}
function docRow(d,i){
 return `<div class="row click" onclick="toggle('doc-${d.key}')"><span>${esc(d.title)}</span><span class="ry">doc</span></div>
  <div class="panel" id="p-doc-${d.key}"><div class="phdoc">${d.html}</div>${d.bib?`<div class="h">BIBLIOGRAPHY</div><div class="bibbox">${d.bib}</div>`:''}</div>`;
}
// --- books registry cross-linking ---
const BIDX={};
function bnorm(t){t=(t||'').replace(/\((1[5-9]\d{3}|20\d{2})\)/g,'');t=t.toLowerCase().replace(/[^\w\s]/g,' ');return t.replace(/\s+/g,' ').trim()}
function linkifyBib(){document.querySelectorAll('.bibbox em, .bibbox i').forEach(t=>{const em=t;if(em.dataset.lk)return;
 const k=BIDX[bnorm(em.textContent)];if(k){em.innerHTML=`<a href="/books/#${k}" onclick="event.stopPropagation()">${em.innerHTML}</a>`;em.dataset.lk='1'}})}
function toggle(id){
 const p=document.getElementById('p-'+id);if(!p)return;
 if(openId&&openId!==id){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open')}
 if(openId===id){p.classList.remove('open');openId=null;return}
 p.classList.add('open');openId=id;
}
function openPerson(k){
 filterQ='';const f=document.getElementById('ph-filter');if(f)f.value='';render();
 toggle(k);
 const el=document.getElementById('p-'+k);
 if(el)setTimeout(()=>el.scrollIntoView({block:'center',behavior:'smooth'}),60);
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&openId){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open');openId=null}
 if(e.key==='/'&&document.activeElement.id!=='ph-filter'){e.preventDefault();document.getElementById('ph-filter').focus()}
});
fetch('/assets/data/philosophy-v1.json').then(r=>r.json()).then(D=>{
 PH.PEOPLE=D.PEOPLE;PH.DOCS=D.DOCS;
 document.getElementById('ph-filter').addEventListener('input',e=>{filterQ=e.target.value.toLowerCase().trim();render()});
 render();
 fetch('/assets/data/books-v1.json').then(r=>r.json()).then(D=>{D.BOOKS.forEach(b=>{BIDX[bnorm(b.title)]=encodeURIComponent(b.key)});linkifyBib()}).catch(()=>{});
}).catch(()=>{document.getElementById('ph-body').innerHTML='<div class="l">&gt;&nbsp; philosophy data unavailable</div>'});
