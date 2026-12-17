/* Digital Nouveau books area — site-wide registry from vault bibliographies */
const BK={BOOKS:[],IDX:{}};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')
 .replace(/"/g,'&quot;')}
let bq='',mode='all',openKey=null;
const SECLBL={research:'research notes',philosophy:'philosophy',refs:'reference library'};

function bnorm(t){t=(t||'').replace(/\((1[5-9]\d{3}|20\d{2})\)/g,'');
 t=t.toLowerCase().replace(/[^\w\s]/g,' ');return t.replace(/\s+/g,' ').trim()}
function bfind(title){return BK.IDX[bnorm(title)]}

function matches(b){
 if(mode==='missing'&&b.with_cover)return false;
 if(mode==='present'&&!b.with_cover)return false;
 return !bq||((b.title+' '+(b.authors||'')+' '+b.year).toLowerCase().includes(bq));
}
function coverSrc(b){return b.covers.length?'/assets/covers-books/'+encodeURIComponent(b.covers[0].f):null}

function grid(){
 const rows=BK.BOOKS.filter(matches);
 document.getElementById('lib-count').textContent=
  rows.length+' of '+BK.BOOKS.length+' books · '+BK.BOOKS.filter(b=>b.with_cover).length+' with covers';
 document.getElementById('b-grid').innerHTML=rows.map(b=>{
  const src=coverSrc(b);
  const img=src?`<img src="${src}" alt="${esc(b.title)} cover" loading="lazy">`
   :`<div class="bmiss"><span>${esc((b.authors||'').split(/[;,\s]+/).filter(Boolean).slice(-1)[0]||'?')}</span><span>${esc(b.year||'n.d.')}</span></div>`;
  const flag=b.verified?'<span class="vflag" title="verified '+esc(b.verified)+'">⚑</span>':'';
  const cite=b.cited_by.length?'<span class="dim" title="'+b.cited_by.length+' citing entries"> ·'+b.cited_by.length+'</span>':'';
  const byline=(b.authors?esc(b.authors.slice(0,46))+' · ':'')+esc(b.year||'n.d.');
  return `<div class="bcard click" onclick="openBook('${esc(b.key)}')">${img}<div class="bt">${esc(b.title)}${flag}${cite}</div><div class="ba">${byline}</div></div>`;
 }).join('')||'<div class="l">&gt;&nbsp; <span class="dim">no matches</span></div>';
}
function linksOf(cite){
 const out=[];const re=/https?:\/\/[^\s"')\]]+/g;let m;
 while((m=re.exec(cite||''))){if(out.length<6)out.push(m[0])}
 return out;
}
function detail(b){
 const files=b.covers;
 const cover=files.length
  ? `<img loading="lazy" decoding="async" src="/assets/covers-books/${encodeURIComponent(files[0].f)}" alt="${esc(b.title)} cover">`
   +`<div class="dim" style="margin-top:6px">${files[0].prov==='vault'?'vault-verified scan':'catalog harvest'}${files.length>1?' · +'+(files.length-1)+' edition(s)':''}</div>`
  : '<div class="bmiss tall"><span>no cover<br>librarian queued</span></div>';
 const meta=(h,v)=>v?`<div class="h">${h}</div><div class="l">&gt;&nbsp; ${v}</div>`:'';
 const links=linksOf(b.cite);
 return `<div class="bentry"><div class="bcov">${cover}</div><div class="binfo">
  <div class="zone-title" style="font-size:1.3em">${esc(b.title)}</div>
  ${meta('AUTHORS',esc(b.authors)||'<span class="dim">to be filled by librarian</span>')}
  ${meta('YEAR',esc(b.year)||'<span class="dim">n.d.</span>')}
  ${meta('TYPE',b.type+(b.source==='zotero'?' <span class="dim">(zotero)</span>':''))}
  ${meta('VERIFIED',b.verified?'⚑ '+esc(b.verified):'<span class="dim">unverified</span>')}
  ${meta('CITATION',esc(b.cite))}
  ${links.length?meta('LINKS',links.map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//,'').slice(0,64))}</a>`).join('<br>')):''}
  ${b.cited_by.length?`<div class="h">CITED IN (${b.cited_by.length})</div>`+b.cited_by.map(c=>
    `<div class="l">&gt;&nbsp; <a href="/${c.sec}/#${esc(c.key)}">${esc(c.title)}</a> <span class="dim">— ${SECLBL[c.sec]||c.sec}</span></div>`).join(''):''}
 </div></div>`;
}
function openBook(key){
 const b=BK.BOOKS.find(x=>x.key===key);if(!b)return;
 openKey=key;
 document.getElementById('b-entry').innerHTML=detail(b);
 document.getElementById('grid-view').style.display='none';
 document.getElementById('entry-view').style.display='block';
 if(location.hash!=='#'+key)history.replaceState(null,'','#'+key);
 window.scrollTo(0,0);
}
function closeBook(){openKey=null;document.getElementById('entry-view').style.display='none';
 document.getElementById('grid-view').style.display='block';history.replaceState(null,'','/books/')}
function setMode(m){mode=m;
 ['all','present','missing'].forEach(x=>{const el=document.getElementById('m-'+x);if(el)el.className=x===m?'chip on':'chip'});
 grid();}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&openKey)closeBook();
 if(e.key==='/'&&document.activeElement.id!=='b-filter'){e.preventDefault();document.getElementById('b-filter').focus()}
});

fetch('/assets/data/books-v1.json').then(r=>r.json()).then(D=>{
 BK.BOOKS=D.BOOKS;BK.IDX={};BK.BOOKS.forEach(b=>{BK.IDX[bnorm(b.title)]=b.key});
 document.getElementById('b-filter').addEventListener('input',e=>{bq=e.target.value.toLowerCase().trim();grid()});
 grid();
 const h=decodeURIComponent(location.hash.slice(1));
 if(h&&BK.BOOKS.some(b=>b.key===h))openBook(h);
}).catch(()=>{document.getElementById('b-grid').innerHTML='<div class="l">&gt;&nbsp; book data unavailable</div>'});
