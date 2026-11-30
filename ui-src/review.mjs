import {review,packet,markdown} from './review-model.mjs';
import {toy} from './toy.mjs';
const $=id=>document.getElementById(id),sha=document.querySelector('meta[name="evidence-sha256"]').content;
const state={alpha:20,score:.55,kept:[0,1,3],verdict:null,notes:''};let data,events;
function apply(){state.kept=toy(state.alpha,state.score).rows.map((r,i)=>r.kept?i:null).filter(i=>i!==null);state.verdict=null;}
function render(){
  const value=review(state);$('alpha').value=String(state.alpha);$('notes').value=state.notes;
  document.querySelectorAll('[data-score]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.score)===state.score)));
  document.querySelectorAll('[data-verdict]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.verdict===state.verdict)));
  $('cutoff').textContent=`Authored 9-example calibration: strict score > ${value.strict_cutoff}. Nominal target ${state.alpha}%; these toy scores are not correctness probabilities.`;
  $('claims').replaceChildren();toy(state.alpha,state.score).rows.forEach((r,i)=>{const row=document.createElement('div');row.className='claim';const input=document.createElement('input');input.type='checkbox';input.id='claim-'+i;input.checked=state.kept.includes(i);input.dataset.claim=String(i);const label=document.createElement('label');label.htmlFor=input.id;label.textContent=r.text;const note=document.createElement('small');note.textContent=`Supplied authored support: ${r.supported?'supported':'unsupported'} · illustrative score ${r.score.toFixed(2)} · cutoff would ${r.kept?'keep':'remove'}`;label.append(note);row.append(input,label);$('claims').append(row);});
  $('draft').textContent=value.draft||'Empty briefing. Zero retained content is not useful perfect accuracy.';
  $('removed').textContent=value.removed.length?value.removed.map(r=>r.text).join(' '):'No claims removed.';
  $('risk').textContent=value.empty?'No content retained. No claim-level utility; selective factuality is undefined.':value.unresolved.length?`${value.unresolved.length} retained claim conflicts with the supplied authored support labels. Remove it or hold for evidence.`:`${value.retained.length}/5 claims retained; no conflict with the supplied authored support labels. This does not verify real-world factuality.`;
  $('status').textContent=state.verdict?`Disposition recorded: ${state.verdict}. Export separates retained claims, removals and unresolved support.`:'Record a disposition to export the editing sheet.';
  $('export-json').disabled=!state.verdict;$('export-md').disabled=!state.verdict;
}
function mount(){events?.abort();events=new AbortController();const opt={signal:events.signal};if(!data)return;document.querySelectorAll('#task input,#task select,#task textarea,#task button').forEach(e=>e.disabled=false);
  $('alpha').addEventListener('change',()=>{state.alpha=Number($('alpha').value);apply();render();},opt);
  document.querySelectorAll('[data-score]').forEach(b=>b.addEventListener('click',()=>{state.score=Number(b.dataset.score);apply();render();},opt));
  $('claims').addEventListener('change',e=>{if(e.target.dataset.claim!==undefined){const i=Number(e.target.dataset.claim);state.kept=e.target.checked?[...state.kept,i]:state.kept.filter(k=>k!==i);state.verdict=null;render();}},opt);
  $('apply').addEventListener('click',()=>{apply();render();},opt);
  $('reset').addEventListener('click',()=>{Object.assign(state,{alpha:20,score:.55,kept:[0,1,3],verdict:null,notes:''});render();},opt);
  document.querySelectorAll('[data-verdict]').forEach(b=>b.addEventListener('click',()=>{state.verdict=b.dataset.verdict;render();},opt));$('notes').addEventListener('input',()=>state.notes=$('notes').value,opt);
  for(const kind of ['json','md'])$('export-'+kind).addEventListener('click',()=>{try{const body=kind==='json'?JSON.stringify(packet(state,sha),null,2)+'\n':markdown(state,sha);const url=URL.createObjectURL(new Blob([body],{type:kind==='json'?'application/json':'text/markdown'}));const a=document.createElement('a');a.href=url;a.download='authored-brief-review.'+kind;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('status').textContent=`${kind.toUpperCase()} editing sheet downloaded.`;}catch(e){$('status').textContent=e.message;}},opt);
  render();
}
async function load(){events?.abort();data=null;$('error').hidden=true;$('status').textContent='Loading checksum-verified study context…';document.querySelectorAll('#task input,#task select,#task textarea,#task button').forEach(e=>e.disabled=true);$('retry').disabled=true;try{const r=await fetch('study-data.json',{signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error(`Saved study context returned HTTP ${r.status}.`);const bytes=await r.arrayBuffer();if(bytes.byteLength>2e6)throw Error('Unexpected evidence size.');const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');if(hash!==sha)throw Error('Evidence checksum mismatch.');data=JSON.parse(new TextDecoder().decode(bytes));if(data.summary.grid.length!==7||data.summary.primary.status!=='missed')throw Error('Incomplete study context.');mount();}catch(e){$('error').hidden=false;$('error').textContent=e.message;$('status').textContent='Study context unavailable. Reload to try again.';}finally{$('retry').disabled=false;}}
document.addEventListener('ui-content-restored',mount);document.addEventListener('click',e=>{if(e.target.closest('#open-task'))$('task').open=true;if(e.target.closest('#retry'))load();if(e.target.closest('#theme')){const dark=document.documentElement.dataset.theme!=='dark';document.documentElement.dataset.theme=dark?'dark':'light';$('theme').textContent=dark?'Light theme':'Dark theme';}});load();
