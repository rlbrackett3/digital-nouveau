/* Digital Nouveau research library — vault arch-rep-kb reading notes (foundations/adjacent/contemporary) */
const RS={RESEARCH:[]};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
let filterQ='',onlyVerified=false,openId=null;
const TITLES={foundations:'FOUNDATIONS',adjacent:'ADJACENT',contemporary:'CONTEMPORARY'};

function panel(n){
 return (n.thesis?`<div class="h">CORE THESIS</div><div class="l thesis">${esc(n.thesis)}</div>`:'')
 +(n.problem&&n.problem!==n.thesis?`<div class="h">PROBLEM</div><div class="l">${esc(n.problem)}</div>`:'')
 +(n.contribs.length?`<div class="h">CONTRIBUTIONS</div>`+n.contribs.map(c=>`<div class="l">&gt;&nbsp; <b>${esc(c.type)}</b> — ${esc(c.text)}</div>`).join(''):'')
 +(n.venue||n.year||n.doi?`<div class="h">SOURCE</div><div class="l">&gt;&nbsp; ${esc(n.authors.join('; '))} · ${esc(n.year||'n.d.')} · ${esc(n.venue||'')}${n.doi?` · <a href="https://doi.org/${encodeURIComponent(n.doi)}" target="_blank" rel="noopener">doi</a>`:''} <span class="dim">${esc(TITLES[n.tier]||n.tier)}${n.status?' · '+esc(n.status):''}</span></div>`:'')
 +(n.body_html?`<div class="h">NOTES</div><div class="phdoc">${n.body_html}</div>`:'')
 +(n.bib?`<div class="h">BIBLIOGRAPHY</div><div class="bibbox">${n.bib}</div>`:'');
}
// --- books registry cross-linking ---
const BIDX={};
function bnorm(t){t=(t||'').replace(/\((1[5-9]\d{3}|20\d{2})\)/g,'');t=t.toLowerCase().replace(/[^\w\s]/g,' ');return t.replace(/\s+/g,' ').trim()}
function linkifyBib(){document.querySelectorAll('.bibbox em, .bibbox i').forEach(t=>{const em=t;if(em.dataset.lk)return;
 const k=BIDX[bnorm(em.textContent)];if(k){em.innerHTML=`<a href="/books/#${k}" onclick="event.stopPropagation()">${em.innerHTML}</a>`;em.dataset.lk='1'}})}
function matches(n){
 if(onlyVerified&&n.status!=='verified')return false;
 return !filterQ||(n.title+' '+n.authors.join(' ')+' '+(n.venue||'')).toLowerCase().includes(filterQ);
}
function render(){
 const rows=RS.RESEARCH.filter(matches);
 document.getElementById('lib-count').textContent=rows.length+' of '+RS.RESEARCH.length+' notes';
 let html='';
 for(const tier of ['foundations','adjacent','contemporary']){
  const t=rows.filter(n=>n.tier===tier); if(!t.length)continue;
  html+=`<div class="zone-title sect">${TITLES[tier]} <span class="dim">(${t.length})</span></div>`+
   t.map(n=>{
    const v=n.status==='verified'?' <span class="vflag" title="verified">⚑</span>':'';
    return `<div class="row click" onclick="toggle('${n.key}')"><span>${esc(n.authors[0]?n.authors[0].split(' ').pop():'')}: ${esc(n.title)}${v}</span><span class="ry">${esc(n.year||'n.d.')}</span></div>
     <div class="panel" id="p-${n.key}">${panel(n)}</div>`;
   }).join('')+'<br>';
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
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&openId){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open');openId=null}
 if(e.key==='/'&&document.activeElement.id!=='rs-filter'){e.preventDefault();document.getElementById('rs-filter').focus()}
});
fetch('/assets/data/research-v1.json').then(r=>r.json()).then(D=>{
 RS.RESEARCH=D.RESEARCH;
 document.getElementById('rs-filter').addEventListener('input',e=>{filterQ=e.target.value.toLowerCase().trim();render()});
 render();
 if(location.hash.length>1){const h=decodeURIComponent(location.hash.slice(1));toggle(h);setTimeout(()=>{const p=document.getElementById('p-'+h);if(p)p.scrollIntoView({block:'center'})},80)}
 fetch('/assets/data/books-v1.json').then(r=>r.json()).then(D=>{D.BOOKS.forEach(b=>{BIDX[bnorm(b.title)]=encodeURIComponent(b.key)});linkifyBib()}).catch(()=>{});
 }).catch(()=>{document.getElementById('library').innerHTML='<div class="l">&gt;&nbsp; research data unavailable</div>'});
