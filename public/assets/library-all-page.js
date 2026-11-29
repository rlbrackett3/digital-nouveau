/* Digital Nouveau library-all — cross-KB union index, alphabetical by author.
   Data: /assets/data/library-all-v1.json (scripts/build-library-all-data.py)
   Styled with existing vocabulary: .row/.dim (page.css), .tchip (kb-lib.css). */
const SECLBL={scifi:'scifi',refs:'references',archrep:'arch rep'};
let ALL=[],sec='all',q='';

function sur(a){a=(a||'').trim();if(!a)return 'unattributed';
  const p=a.split(',');if(p.length>=2)return p[0].trim()+(p[1].trim()?'; '+p[1].trim():'');
  const w=a.split(' ');return w[w.length-1]+', '+w.slice(0,-1).join(' ');}

function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');}

function render(){
  const e=ALL.filter(x=>(sec==='all'||x.section===sec)&&
    (!q||(x.author+' '+x.title).toLowerCase().includes(q)));
  document.getElementById('lib-count').textContent=e.length+' entries · alphabetical by author';
  let html='',cur=null;
  e.forEach(x=>{
    const s=sur(x.author).split(/[,;]/)[0].toUpperCase();
    if(s!==cur){cur=s;html+='<div class="zone-title" style="margin-top:24px">'+esc(s)+'</div>';}
    html+='<div class="row"><span><a href="'+x.href+'">'+esc(sur(x.author))+'</a> — <b>'+esc(x.title)+'</b>'+
      (x.year?' <span class="dim">('+esc(x.year)+')</span>':'')+'</span>'+
      '<span class="ry dim"><a href="/'+({scifi:'scifi',refs:'refs',archrep:'architecture-representation'})[x.section]+'/">'+(SECLBL[x.section]||esc(x.section))+'</a></span></div>';
  });
  document.getElementById('lib-list').innerHTML=html||'<p>nothing matches</p>';
}

fetch('/assets/data/library-all-v1.json').then(r=>r.json()).then(d=>{
  ALL=d.entries||[];
  const secs=['all',...new Set(ALL.map(x=>x.section))];
  document.getElementById('lib-filter').innerHTML=secs.map(s=>
    '<span class="tchip'+(s===sec?' on':'')+'" data-t="'+s+'" onclick="fset(\''+s+'\')">'+
    (s==='all'?'all ('+ALL.length+')':(SECLBL[s]||s)+' ('+ALL.filter(x=>x.section===s).length+')')+'</span>').join('')+
    ' <input placeholder="filter…" oninput="qset(this.value)" style="margin-left:8px">';
  render();
});
function fset(s){sec=s;document.querySelectorAll('#lib-filter .tchip').forEach(c=>c.classList.toggle('on',c.dataset.t===s));render();}
function qset(v){q=v.toLowerCase();render();}
