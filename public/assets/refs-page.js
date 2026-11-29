/* Digital Nouveau references library — vault knowledge/refs (Zotero-derived) */
const REFS={REFS:[]};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
const TYPES={book:'book',journalArticle:'journal',conferencePaper:'conf',bookSection:'chapter',document:'doc'};
let filterQ='',filterType='all',onlyVerified=false,openId=null;

function meta(r){
 const a=r.authors.length?r.authors.join('; '):'—';
 return `<div class="h">AUTHORS</div><div class="l">&gt;&nbsp; ${esc(a)}</div>`+
 (r.venue?`<div class="h">VENUE</div><div class="l">&gt;&nbsp; ${esc(r.venue)}</div>`:'')+
 `<div class="h">TYPE</div><div class="l">&gt;&nbsp; ${esc(TYPES[r.type]||r.type||'—')}${r.status?' · '+esc(r.status):''}</div>`+
 (r.verified?`<div class="h">VERIFIED</div><div class="l">&gt;&nbsp; ${esc(r.verified)}${r.verified_via?' <span class="dim">'+esc(r.verified_via)+'</span>':''}</div>`:'')+
 (r.tags.length?`<div class="h">TAGS</div><div class="l">&gt;&nbsp; ${r.tags.map(t=>`<span class="dim">${esc(t)}</span>`).join('  ')}</div>`:'')+
 (r.links.length?`<div class="h">LINKS</div><div class="l">&gt;&nbsp; ${r.links.map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//,'').slice(0,64))}</a>`).join('<br>&gt;&nbsp; ')}</div>`:'')+
 (r.note_html?`<div class="h">NOTES</div><div class="l phdoc">${r.note_html}</div>`:'')+
 (r.bib?`<div class="h">BIBLIOGRAPHY</div><div class="l">${r.bib}</div>`:'');
}
function matches(r){
 const hay=(r.title+' '+r.authors.join(' ')+' '+(r.venue||'')).toLowerCase();
 if(filterQ&&!hay.includes(filterQ))return false;
 if(filterType!=='all'&&r.type!==filterType)return false;
 if(onlyVerified&&!r.verified)return false;
 return true;
}
function render(){
 const rows=REFS.REFS.filter(matches);
 document.getElementById('lib-count').textContent=rows.length+' of '+REFS.REFS.length+' refs';
 document.getElementById('library').innerHTML=rows.map(r=>{
  const flag=r.verified?' <span class="vflag" title="verified '+esc(r.verified)+'">⚑</span>':'';
  const y=r.year?esc(r.year):'<span class="dim">n.d.</span>';
  return `<div class="row click" onclick="toggle('${r.key}')"><span>${esc(r.title)}${flag} <span class="dim">&nbsp;${esc(r.authors.join(', ').slice(0,60))}</span></span><span class="ry">${y} · ${esc(TYPES[r.type]||'?')}</span></div>
   <div class="panel" id="p-${r.key}">${meta(r)}</div>`;
 }).join('')||'<div class="l">&gt;&nbsp; <span class="dim">no matches</span></div>';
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
 if(e.key==='/'&&document.activeElement.id!=='ref-filter'){e.preventDefault();document.getElementById('ref-filter').focus()}
});
fetch('/assets/data/refs-v1.json').then(r=>r.json()).then(D=>{
 REFS.REFS=D.REFS;
 document.getElementById('types').innerHTML=['all',...new Set(REFS.REFS.map(r=>r.type).filter(Boolean))].map(t=>
  `<span class="tchip${t==='all'?' on':''}" data-t="${t}" onclick="setType('${t}')">${esc(TYPES[t]||t)}</span>`).join('');
 document.getElementById('ref-filter').addEventListener('input',e=>{filterQ=e.target.value.toLowerCase().trim();render()});
 render();
}).catch(()=>{document.getElementById('library').innerHTML='<div class="l">&gt;&nbsp; refs data unavailable</div>'});
function setType(t){filterType=t;document.querySelectorAll('.tchip').forEach(c=>c.classList.toggle('on',c.dataset.t===t));render()}

;(() => {const k=new URLSearchParams(location.search).get('open');if(k)setTimeout(()=>{try{toggle(k)}catch(e){}},400);})();
