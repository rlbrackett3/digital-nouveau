/* Digital Nouveau skyfi split — shared renderer. window.PAGE = 'skyfi' | 'library' */
const PAGEDATA={BOOKS:[],LEFT:[],FAVS:[],SPIN:[],RADARL:[],RADARR:[],RM:{},intro:""};
let MULTI={};
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')}
function L(s){return `<div class="l">&gt;&nbsp; ${s}</div>`}
function stars(r){const n=parseInt(r);if(!n)return 'unrated';return '★'.repeat(n)+'☆'.repeat(5-n)}
function cleanYear(y){const ys=[...new Set((y.match(/\d{4}/g)||[]))];let s=ys.join(' / ');if(/translation/i.test(y))s+=' · translation';return s||y}
function pub(t){return (t.tags||[]).filter(x=>!x.startsWith('domain/'))}
function slugof(s){return (s||'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'')}
function genlist(b){return (b.tags||[]).filter(x=>x.startsWith('domain/')).map(x=>x.slice(7))}
function chip(kind,x){const s=slugof(x);return `<span class="clk" onclick="event.stopPropagation();goIdx('${kind}','${s}')">${esc(x)}</span>`}
function detGenres(b){const g=genlist(b);return `<div class="h">GENRES</div>`+L(g.length?g.map(x=>chip('genre',x)).join('  '):esc(b.genre||'\u2014'))}
function bget(k){return PAGEDATA.BOOKS.find(x=>x.key==k)}
function stat(b){var raw=b.status||'read';return raw.split('#')[0].trim()}
function covers(b){const e=MULTI[b.key]||[];let c=e.map(f=>'/assets/covers-multi/'+b.key+'/'+f);if(!c.length&&b.cover)c=['/assets/covers-multi/'+b.cover];return c}
/* lightbox carousel */
let lbset=[],lbix=0;
function lbMeta(u){const f=u.split('/').pop();return /-o?-?\d{9}[\dX]/i.test(f)?'openlibrary':'archive'}
function lbrender(){
 const img=document.getElementById('lbimg');img.src=lbset[lbix];
 const st=document.getElementById('lstrip');
 if(lbset.length>1){st.style.display='flex';
  st.innerHTML=lbset.map((u,i)=>`<img src="${u}" loading="lazy" class="${i==lbix?'on':''}" onclick="lbjump(${i})" onerror="lbdrop(this)">`).join('');
  const th=st.children[lbix];if(th)th.scrollIntoView({inline:'center',block:'nearest',behavior:'smooth'});
 }else st.style.display='none';
 document.getElementById('lbcnt').textContent=(lbset.length>1?('edition '+(lbix+1)):'single edition')+' · '+lbMeta(lbset[lbix]);}
function lb(arr,i){if(!arr.length)return;lbset=arr;lbix=Math.min(i||0,arr.length-1);lbrender();document.getElementById('lightbox').style.display='flex'}
function lbstep(d){lbix=(lbix+d+lbset.length)%lbset.length;lbrender()}
function lbjump(i){lbix=i;lbrender()}
function lbdrop(el){const u=el.getAttribute('src');lbset=lbset.filter(x=>x!==u);if(!lbset.length)return lbclose();lbix=Math.min(lbix,lbset.length-1);lbrender()}
function lbclose(){document.getElementById('lightbox').style.display='none';document.getElementById('lstrip').innerHTML=''}
/* inline edition rotation: one shared 2s ticker, hover-pause via delegation, reduced-motion respected */
if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
 setInterval(()=>{document.querySelectorAll('img.rot').forEach(el=>{
  if(el.dataset.p)return;
  try{
   let u=JSON.parse(el.getAttribute('data-urls')||'[]');
   if(u.length>1){let i=+(el.dataset.i||0)+1;el.dataset.i=i%u.length;el.src=u[i%u.length];}
  }catch(e){}
 });},2000);
 const hov=e=>{const r=e.target.closest&&e.target.closest('img.rot');if(r)r.dataset.p=e.type==='mouseover'?'1':'0'};
 document.addEventListener('mouseover',hov);document.addEventListener('mouseout',hov);
}
/* accordion */
let openId=null;
function toggle(id){
 const p=document.getElementById('p-'+id);if(!p)return;
 if(openId){const o=document.getElementById('p-'+openId);if(o)o.classList.remove('open')}
 if(openId===id){openId=null;return}
 p.classList.add('open');openId=id}
/* detail blocks */
function detMeta(b){let m=[L(esc(b.author)+' · '+cleanYear(b.year)),L(esc(b.genre||'science fiction'))];
 if(b.series)m.push(L(esc(b.series)));
 m.push(L(stars(b.rating)+' <span class="dim">/ '+stat(b)+'</span>'));return m.join('')}
function detSee(b){return b.comp_list.length?`<div class="h">APPEARS IN</div>`+b.comp_list.map(c=>L(`<span class="dim">${esc(c.title.replace(/^Comparison:\s*/i,''))}</span>`)).join(' · '):''}
function detTags(b){const t=pub(b);return t.length?`<div class="h">TAGS</div>`+L(t.map(x=>chip('tag',x)).join('  ')):''}
function detAxes(b){return b.axes&&b.axes.length?`<div class="h">AXES</div>`+L(`<span class="dim">${b.axes.map(esc).join(' · ')}</span>`):''}
function covBlock(b){const c=covers(b);return c.length?`<div class="cov"><img ${c.length>1?`class="rot" data-urls='${JSON.stringify(c)}'`:''} src="${c[0]}" onclick="lb(covers(bget('${b.key}')),0)"><div class="cap">${c.length>1?c.length+' editions · rotating':'click to enlarge'}</div></div>`:''}
function panelCondensed(b){return covBlock(b)+`<div class="det">${detMeta(b)}${detTags(b)}<div class="more"><a href="/library/?book=${b.key}">want to know more? &rsaquo;</a></div></div>`}
function panelFull(b){return covBlock(b)+`<div class="det">${`<div class="h">PUBLISHED</div>`}${L(cleanYear(b.year))}${b.series?`<div class="h">SERIES</div>`+L(esc(b.series)):''}${detGenres(b)}${detAxes(b)}${`<div class="h">STATUS</div>`+L(stat(b)+' · '+stars(b.rating))}${detTags(b)}</div>`}
/* library (by author) */
function surname(a){return a.split(' ').slice(-1)[0].toUpperCase()}
function renderLibrary(q=''){q=q.toLowerCase();
 const groups={};
 PAGEDATA.BOOKS.filter(b=>(b.title+' '+b.author).toLowerCase().includes(q)).forEach(b=>{const k=surname(b.author);(groups[k]=groups[k]||[]).push(b)});
 document.getElementById('library').innerHTML=Object.keys(groups).sort().map(k=>{
  const givens=[...new Set(groups[k].map(b=>b.author.split(' ').slice(0,-1).join(' ')).filter(x=>x))];
  const head=givens.length?`${k}, ${givens.join(' / ')}`:k;
  return `<div class="author-head">${esc(head)}</div>`+groups[k].sort((a,b)=>a.title.localeCompare(b.title)).map(b=>
   `<div class="row click" onclick="toggle('lib-${b.key}')"><span>${esc(b.title)}</span><span class="ry">${cleanYear(b.year)}</span></div>
    <div class="panel" id="p-lib-${b.key}">${panelFull(b)}</div>`).join('')}).join('')}
/* club chronological */
function renderClub(){
 document.getElementById('club').innerHTML=PAGEDATA.LEFT.map(x=>{
  if(!x.vk)return `<div class="row dim"><span>${esc(x.t)}</span></div>`;
  const b=bget(x.vk);
  return `<div class="row click" onclick="toggle('club-${x.vk}')"><span>${esc(b.title)} <span class="dim">&nbsp;${esc(x.t.replace(/^.*~\s*/,''))}</span></span><span class="ry">${cleanYear(b.year)}</span></div>
   <div class="panel" id="p-club-${x.vk}">${panelCondensed(b)}</div>`}).join('')}
/* radar dead list */
function radarCol(arr){return arr.map(t=>{if(!t)return '<div class="gap"></div>';
 if(/^(CONTEMPORARY|CLASSICS|NON-FICTION)/.test(t))return `<div class="rlabel">${esc(t)}</div>`;
 return `<div class="row"><span>${esc(t)}</span></div>`}).join('')}
/* favorites + personal */
function renderRest(){
 document.getElementById('favs').innerHTML=PAGEDATA.FAVS.map((f,i)=>{
   const raw=f.t||f, t=(raw.split('~')[0]||'').replace(/\(.*?\)/g,'').trim().toLowerCase();
   const b=PAGEDATA.BOOKS.find(x=>x.title.toLowerCase()===t)||PAGEDATA.BOOKS.find(x=>x.title.toLowerCase().includes(t));
   if(!b)return `<div class="row dim"><span>${esc(raw)}</span></div>`;
   return `<div class="row click" onclick="toggle('fav-${i}')"><span>${esc(b.title)} <span class="dim">&nbsp;${esc(raw)}</span></span><span class="ry">${cleanYear(b.year)}</span></div>
    <div class="panel" id="p-fav-${i}">${panelCondensed(b)}</div>`}).join('');
 const scifi=PAGEDATA.SPIN.find(g=>/SCIFI/.test(g.h)),fiction=PAGEDATA.SPIN.find(g=>/FICTION ::/.test(g.h)),phil=PAGEDATA.SPIN.find(g=>/PHILOSOPHY/.test(g.h));
 const list=(g,el)=>{document.getElementById(el).innerHTML=(g?g.items:[]).map((x,idx)=>{
   if(!x.vk)return `<div class="row dim"><span>${esc(x.t)}</span></div>`;
   const b=bget(x.vk);
   return `<div class="row click" onclick="toggle('per-${el}-${idx}')"><span>${esc(b.title)} <span class="dim">&nbsp;${esc(x.t.replace(/^\*\s*/,''))}</span></span><span class="ry">${cleanYear(b.year)}</span></div>
    <div class="panel" id="p-per-${el}-${idx}">${panelCondensed(b)}</div>`}).join('')||L('<span class="dim">—</span>')};
 list(scifi,'personal');list(fiction,'fiction');list(phil,'philosophy')}
/* deep entry (library page) */
let curKey='',curC=[];
function show(k){const b=bget(k);if(!b)return;curKey=k;curC=covers(b);
 document.getElementById('man').innerHTML=(curC.length?`<div class="covwrap"><img src="${curC[0]}" onclick="lb(curC,0)"><div class="cappedit">${curC.length>1?curC.length+' published editions — click to loop':'click to enlarge'}</div></div>`:'')+
 `<div class="h">TITLE</div>`+L(`<b>${esc(b.title)}</b>`)+`<div class="h">AUTHOR</div>`+L(esc(b.author))+
 `<div class="h">PUBLISHED</div>`+L(cleanYear(b.year))+(b.series?`<div class="h">SERIES</div>`+L(esc(b.series)):'')+
 detGenres(b)+detAxes(b)+
 `<div class="h">STATUS</div>`+L(stat(b)+' · '+stars(b.rating))+
 detTags(b)+navhtml(k);
 document.getElementById('zones').style.display='none';
 document.getElementById('man-view').style.display='block';window.scrollTo(0,0)}
function navhtml(k){const i=PAGEDATA.BOOKS.findIndex(x=>x.key==k),n=PAGEDATA.BOOKS.length,p=PAGEDATA.BOOKS[(i-1+n)%n],x=PAGEDATA.BOOKS[(i+1)%n];
 return `<div class="entrynav"><a onclick="show('${p.key}')">&lsaquo; ${esc(p.title)}</a><a onclick="show('${x.key}')">${esc(x.title)} &rsaquo;</a></div>`}
function back(){document.getElementById('zones').style.display='block';document.getElementById('man-view').style.display='none';history.replaceState(null,'',location.pathname)}
/* pending-route toast */
document.addEventListener('click',e=>{const k=e.target.closest('.lk');if(k){const t=document.getElementById('toast');t.textContent='coming soon';t.style.opacity=1;clearTimeout(window._tt);window._tt=setTimeout(()=>t.style.opacity=0,2200)}});
/* keys */
document.addEventListener('keydown',e=>{const lbOn=document.getElementById('lightbox').style.display==='flex';
 if(lbOn){if(e.key==='Escape')lbclose();if(e.key==='ArrowRight')lbstep(1);if(e.key==='ArrowLeft')lbstep(-1);if(e.key==='Home')lbjump(0);if(e.key==='End')lbjump(lbset.length-1);return}
 if(PAGE=='library'&&document.getElementById('man-view').style.display==='block'){
  if(e.key==='q')back();
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){const i=PAGEDATA.BOOKS.findIndex(x=>x.key==curKey),d=e.key==='ArrowRight'?1:-1;show(PAGEDATA.BOOKS[(i+d+PAGEDATA.BOOKS.length)%PAGEDATA.BOOKS.length].key);window.scrollTo(0,0)}}});

/* tag / genre index view */
function goIdx(kind,slug){location.href='/library/?idx='+kind+':'+encodeURIComponent(slug)}
function idxBooks(kind,slug){
 const m=b=>kind=='tag'?pub(b).some(x=>slugof(x)===slug):genlist(b).some(x=>slugof(x)===slug);
 return PAGEDATA.BOOKS.filter(m).sort((a,b)=>a.title.localeCompare(b.title));
}
function renderIdx(kind,slug){
 const bs=idxBooks(kind,slug);
 (()=>{const z=document.getElementById('zhead');if(z)z.style.display='none'})()
 document.getElementById('library').style.display='none';
 document.getElementById('idx-title').textContent=(kind=='tag'?'TAG :: ':'GENRE :: ')+slug;
 document.getElementById('idx-grid').innerHTML=bs.map(b=>{
  const c=covers(b);
  const img=c.length?`<img loading="lazy" ${c.length>1?`class="rot" data-urls='${JSON.stringify(c)}'`:''} src="${c[0]}">`:`<div class="noimg">${esc((b.title||'?').slice(0,2).toUpperCase())}</div>`;
  return `<div class="tile" onclick="show('${b.key}')">${img}<div class="tcap"><b>${esc(b.title)}</b><br>${esc(b.author)} · ${cleanYear(b.year)}</div></div>`;
 }).join('');
 document.getElementById('idx-view').style.display='block';
 (()=>{const c=document.getElementById('lib-count');if(c)c.textContent=bs.length+' books'})();
}
/* boot */
Promise.all([fetch('/assets/data/skyfi-v9.json').then(r=>r.json()).catch(()=>({})),
             fetch('/assets/covers-multi/manifest.json').then(r=>r.json()).catch(()=>({}))])
.then(([D,M])=>{Object.assign(PAGEDATA,D);MULTI=M;boot()});
function boot(){
 const P=new URLSearchParams(location.search);
 if(PAGE=='library'&&P.get('idx')){const [k,s]=P.get('idx').split(':');renderIdx(k,decodeURIComponent(s));return;}
 if(PAGE=='skyfi'){
  document.getElementById('intro').innerHTML=L(esc(PAGEDATA.intro));
  document.getElementById('cur-read').innerHTML=`<div class="l">&gt;&nbsp; Currently Reading :: October 2020</div><div class="l">&gt;&nbsp; Psuedo Fiction :: <a href="https://www.goodreads.com/book/show/2767052-staying-with-the-trouble" target="_blank" rel="noopener">Staying with the Trouble: Making Kin in the Chthulucene</a> by Donna Haraway</div><div class="l">&gt;&nbsp; Watching :: <a href="https://www.imdb.com/title/tt0118639/" target="_blank" rel="noopener">Alien 3</a></div>`;
  renderClub();renderRest();
  document.getElementById('radar-l').innerHTML=radarCol(PAGEDATA.RADARL);
  document.getElementById('radar-r').innerHTML=radarCol(PAGEDATA.RADARR);
  document.getElementById('club-count').textContent=PAGEDATA.LEFT.length+' books read with the club';
 }else{
  renderLibrary();
  (()=>{const c=document.getElementById('lib-count');if(c)c.textContent=PAGEDATA.BOOKS.length+' books'})();
  (()=>{const lf=document.getElementById('lib-filter');if(lf)lf.addEventListener('input',e=>renderLibrary(e.target.value))})();
  const want=new URLSearchParams(location.search).get('book');
  if(want)setTimeout(()=>show(want),50);
 }}
