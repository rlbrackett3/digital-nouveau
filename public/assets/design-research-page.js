/* Digital Nouveau design-research library — refs corpus auto-filtered to design
   method/technique/research/pedagogy + all dra-lab design-methodology-kb pages.
   Filter rules live at the top of scripts/build-design-research-data.py. */
const DR={ENTRIES:[],STATS:{}};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
const TYPES={book:'book',journalArticle:'journal',conferencePaper:'conf',bookSection:'chapter',document:'doc',methodology:'method'};
let filterQ='',filterType='all',filterSrc='all';

function meta(e){
 const a=e.authors.length?e.authors.join('; '):'—';
 return `<div class="h">AUTHORS</div><div class="l">&gt;&nbsp; ${esc(a)}</div>`+
 (e.venue?`<div class="h">VENUE</div><div class="l">&gt;&nbsp; ${esc(e.venue)}</div>`:'')+
 `<div class="h">TYPE</div><div class="l">&gt;&nbsp; ${esc(TYPES[e.type]||e.type||'—')} · ${esc(e.source)}</div>`+
 (e.tags.length?`<div class="h">TAGS</div><div class="l">&gt;&nbsp; ${e.tags.map(t=>`<span class="dim">${esc(t)}</span>`).join('  ')}</div>`:'')+
 (e.links&&e.links.length?`<div class="h">LINKS</div><div class="l">&gt;&nbsp; ${e.links.map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//,'').slice(0,64))}</a>`).join('<br>&gt;&nbsp; ')}</div>`:'')+
 (e.body_html?`<div class="h">BODY</div><div class="l phdoc">${e.body_html}</div>`:'')+
 (e.note_html?`<div class="h">NOTES</div><div class="l phdoc">${e.note_html}</div>`:'')+
 (e.bib?`<div class="h">BIBLIOGRAPHY</div><div class="l">${e.bib}</div>`:'')+
 (e.match&&e.match.length?`<div class="h">FILTER MATCH</div><div class="l">&gt;&nbsp; <span class="dim">${e.match.map(esc).join(' · ')}</span></div>`:'');
}
function matches(e){
 const hay=(e.title+' '+(e.authors||[]).join(' ')+' '+(e.venue||'')).toLowerCase();
 if(filterQ&&!hay.includes(filterQ))return false;
 if(filterType!=='all'&&e.type!==filterType)return false;
 if(filterSrc!=='all'&&e.source!==filterSrc)return false;
 return true;
}
function render(){
 const rows=DR.ENTRIES.filter(matches);
 document.getElementById('lib-count').textContent=rows.length+' of '+DR.ENTRIES.length+' entries';
 document.getElementById('library').innerHTML=rows.map(e=>{
  const flag=e.borderline?' <span class="vflag" title="borderline filter call — see rules in build-design-research-data.py">⚠</span>':'';
  const y=e.year?esc(e.year):'<span class="dim">n.d.</span>';
  return `<div class="row click" onclick="toggle('${e.key}')"><span>${esc(e.title)}${flag} <span class="dim">&nbsp;${esc((e.authors||[]).join(', ').slice(0,60))}</span></span><span class="ry">${y} · ${esc(TYPES[e.type]||'?')}</span></div>
   <div class="panel" id="p-${e.key}">${meta(e)}</div>`;
 }).join('')||'<div class="l">&gt;&nbsp; <span class="dim">no matches</span></div>';
}
function toggle(id){
 const p=document.getElementById('p-'+id);if(!p)return;
 const open=document.querySelector('.panel.open');
 if(open&&open!==p)open.classList.remove('open');
 p.classList.toggle('open');
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){const o=document.querySelector('.panel.open');if(o)o.classList.remove('open')}
 if(e.key==='/'&&document.activeElement.id!=='dr-filter'){e.preventDefault();document.getElementById('dr-filter').focus()}
});
function chips(el,vals,label){
 document.getElementById(el).innerHTML=vals.map(([v,t])=>
  `<span class="tchip${v==='all'?' on':''}" data-t="${v}" onclick="setF('${el}','${v}')">${esc(t)}</span>`).join('');
}
function setF(el,v){
 if(el==='types')filterType=v;else filterSrc=v;
 document.querySelectorAll('#'+el+' .tchip').forEach(c=>c.classList.toggle('on',c.dataset.t===v));
 render();
}
fetch('/assets/data/design-research-v1.json').then(r=>r.json()).then(D=>{
 DR.ENTRIES=D.ENTRIES;DR.STATS=D.STATS||{};
 chips('srcs',[['all','all sources'],['refs','refs corpus'],['methodology-kb','methodology kb']]);
 chips('types',[['all',DR.STATS.refs_total?'all types':'all'],...new Set(DR.ENTRIES.map(e=>e.type).filter(Boolean))].map(([v,t])=>[v,TYPES[t]||t]));
 const s=DR.STATS;
 document.getElementById('dr-note').textContent=s.refs_total?`auto-filtered: ${s.refs_kept}/${s.refs_total} refs kept + ${s.methodology_kb_pages} methodology-kb pages · ⚠ = borderline call`:'';
 document.getElementById('dr-filter').addEventListener('input',ev=>{filterQ=ev.target.value.toLowerCase().trim();render()});
 render();
}).catch(()=>{document.getElementById('library').innerHTML='<div class="l">&gt;&nbsp; design-research data unavailable</div>'});

;(() => {const k=new URLSearchParams(location.search).get('open');if(k)setTimeout(()=>{try{toggle(k)}catch(e){}},400);})();
