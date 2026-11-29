/* Digital Nouveau architecture representation library — vault knowledge/dra-lab/arch-rep-kb */
const ARCHREP={ARCHREP:[]};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
const TYPES={'book':'book','journal-article':'journal','conference-paper':'conf','paper':'paper','thesis':'thesis','edited-volume':'edited','edited-book':'edited','bookSection':'chapter','book-chapter':'chapter','monograph':'mono','essay':'essay','preprint':'preprint','synthesis':'synth'};
let filterQ='',filterSection='all',openId=null;

function meta(r){
 const a=r.authors.length?r.authors.join('; '):'—';
 return `<div class="h">AUTHORS</div><div class="l">&gt;&nbsp; ${esc(a)}</div>`+
 `<div class="h">TYPE</div><div class="l">&gt;&nbsp; ${esc(TYPES[r.source_type]||r.source_type||'—')}</div>`+
 `<div class="h">SECTION</div><div class="l">&gt;&nbsp; ${esc(r.section)}</div>`+
 (r.body_html?`<div class="h">NOTES</div><div class="l phdoc">${r.body_html}</div>`:'');
}
function matches(r){
 const hay=(r.title+' '+r.authors.join(' ')).toLowerCase();
 if(filterQ&&!hay.includes(filterQ))return false;
 if(filterSection!=='all'&&r.section!==filterSection)return false;
 return true;
}
function render(){
 const rows=ARCHREP.ARCHREP.filter(matches);
 document.getElementById('lib-count').textContent=rows.length+' of '+ARCHREP.ARCHREP.length+' entries';
 document.getElementById('library').innerHTML=rows.map(r=>{
  const y=r.year?esc(r.year):'<span class="dim">n.d.</span>';
  return `<div class="row click" onclick="toggle('${r.key}')"><span>${esc(r.title)} <span class="dim">&nbsp;${esc(r.authors.join(', ').slice(0,60))}</span></span><span class="ry">${y} · ${esc(TYPES[r.source_type]||'?')}</span></div>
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
function setSection(s){filterSection=s;document.querySelectorAll('.tchip').forEach(c=>c.classList.toggle('on',c.dataset.t===s));render()}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&openId){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open');openId=null}
 if(e.key==='/'&&document.activeElement.id!=='ar-filter'){e.preventDefault();document.getElementById('ar-filter').focus()}
});
fetch('/assets/data/archrep-v1.json').then(r=>r.json()).then(D=>{
 ARCHREP.ARCHREP=D.ARCHREP;
 document.getElementById('sections').innerHTML=['all',...new Set(ARCHREP.ARCHREP.map(r=>r.section).filter(Boolean))].map(s=>
  `<span class="tchip${s==='all'?' on':''}" data-t="${esc(s)}" onclick="setSection('${esc(s)}')">${esc(s)}</span>`).join('');
 document.getElementById('ar-filter').addEventListener('input',e=>{filterQ=e.target.value.toLowerCase().trim();render()});
 render();
}).catch(()=>{document.getElementById('library').innerHTML='<div class="l">&gt;&nbsp; archrep data unavailable</div>'});

;(() => {const k=new URLSearchParams(location.search).get('open');if(k)setTimeout(()=>{try{toggle(k)}catch(e){}},400);})();
