"use strict";
// Token intentionally kept in memory; never persist credentials in localStorage.
let token = null, actor = null, observations = [];
const $ = s => document.querySelector(s);
const message = str => { $('#message').textContent = str; };
const viewJson = (id, obj) => { $(id).textContent = JSON.stringify(obj, null, 2); };
const req = async (path, options = {}) => {
  const response = await fetch('/api/v1' + path, {
    ...options,
    headers: {'Content-Type':'application/json', ...(token ? {'Authorization':'Bearer '+token} : {}), ...(options.headers||{})},
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof payload.detail === 'string' ? payload.detail : JSON.stringify(payload.detail || payload));
  return payload;
};
const payload = data => ({method:'POST',body:JSON.stringify(data)});
function showDashboard() { $('#authScreen').hidden=true; $('#dashboard').hidden=false; $('#who').textContent=actor.full_name+' · '+actor.role; }
function signout() { token=null; actor=null; $('#authScreen').hidden=false; $('#dashboard').hidden=true; $('#who').textContent='Not signed in'; message('Signed out.'); }
const titleMap = {overview:['Research overview','An experimental window into physiological health data.'],measurements:['Measurements','Log and review physiological observations.'],twin:['Digital Twin','A personalized descriptive physiological baseline.'],doctor:['Doctor portal','Assigned-patient monitoring with access controls.'],research:['Research portal','Aggregated data and experimental protocols.'],enterprise:['Enterprise overview','Tenant-isolated organization analytics.']};
async function loadPage(page) {
  if (!token) return;
  document.querySelectorAll('.page').forEach(el => el.hidden=el.id!==page);
  document.querySelectorAll('.nav').forEach(el => el.classList.toggle('active', el.dataset.page===page));
  $('#currentSection').textContent=page.toUpperCase();
  $('#pageTitle').textContent=titleMap[page][0]; $('#pageSubtitle').textContent=titleMap[page][1];
  try {
    if (['overview','measurements'].includes(page)) await loadMeasurements();
    if (page==='overview') await loadModel();
    if (page==='twin') { viewJson('#twinData',await req('/me/digital-twin')); showList('#alerts',await req('/me/alerts')); }
    if (page==='doctor') showList('#doctorData',await req('/doctor/patients'));
    if (page==='research') { viewJson('#researchData',await req('/research/summary')); showList('#experiments',await req('/research/experiments')); }
    if (page==='enterprise') viewJson('#enterpriseData',await req('/enterprise/overview'));
    message('');
  } catch(e) { message('Access/info: '+e.message); }
}
function showList(selector, values) { $(selector).textContent=values.length ? JSON.stringify(values,null,2) : 'No records yet.'; }
async function loadMeasurements() {
  if (actor.role !== 'patient') { $('#count').textContent='—'; return; }
  observations=await req('/measurements?limit=200');
  $('#count').textContent=observations.length===200?'200+':String(observations.length);
  const latest=observations.find(o=>o.hr_bpm!==null);
  $('#latestHR').textContent=latest ? latest.hr_bpm.toFixed(0) : '—';
  $('#latestQuality').textContent=latest && latest.quality!==null ? Math.round(latest.quality*100)+'%' : '—';
  const tb=$('#rows'); tb.replaceChildren();
  observations.slice(0,50).forEach(o => {
    const tr=document.createElement('tr');
    [new Date(o.created_at).toLocaleString(),o.hr_bpm??'—',o.quality??'—',o.stress_label||o.prediction_status].forEach(v => {
      const td=document.createElement('td');td.textContent=String(v);tr.appendChild(td);
    });tb.appendChild(tr);
  });
  spark(observations.slice(0,35).reverse().filter(x=>x.hr_bpm!==null).map(x=>x.hr_bpm));
}
function spark(vals) {
 const svg=$('#spark');svg.replaceChildren();
 const NS='http://www.w3.org/2000/svg';
 const draw=(tag,attrs,text)=>{const n=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text)n.textContent=text;svg.appendChild(n);return n;};
 if (!vals.length){draw('text',{x:40,y:110,fill:'#92a2bb'},'No heart-rate data yet');return;}
 const min=Math.min(...vals)-5,max=Math.max(...vals)+5,span=Math.max(max-min,1);
 [0,1,2,3].forEach(i=>draw('line',{x1:35,x2:660,y1:30+i*48,y2:30+i*48,stroke:'#26374c','stroke-dasharray':'4 7'}));
 const coords=vals.map((v,i)=>[35+i*625/Math.max(vals.length-1,1),190-(v-min)/span*150]);
 draw('polyline',{points:coords.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#56dec5','stroke-width':3,'stroke-linejoin':'round'});
 coords.forEach(([x,y])=>draw('circle',{cx:x,cy:y,r:3,fill:'#56dec5'}));
 draw('text',{x:35,y:214,fill:'#92a2bb','font-size':12},`Observed range ${Math.min(...vals).toFixed(0)}–${Math.max(...vals).toFixed(0)} bpm`);
}
async function loadModel() {
 const data=await req('/ml/info');
 $('#modelState').textContent=data.available?'READY':'NOT TRAINED';
 viewJson('#modelInfo',{available:data.available,version:data.version,features:data.features,holdout_metrics:data.test_metrics,notice:'Research-only condition labels. No clinical stress diagnosis.'});
}
$('#loginForm').addEventListener('submit',async ev=>{
 ev.preventDefault();try {const res=await req('/auth/login',payload({email:$('#loginEmail').value,password:$('#loginPassword').value}));
 token=res.access_token;actor=await req('/auth/me');$('#loginPassword').value='';showDashboard();loadPage('overview');} catch(e){message(e.message);}
});
$('#registerForm').addEventListener('submit',async ev=>{ev.preventDefault();try {
 await req('/auth/register',payload({email:$('#regEmail').value,full_name:$('#regName').value,password:$('#regPassword').value,organization_slug:$('#regOrg').value}));
 $('#regPassword').value='';message('Patient account created. Sign in with your credentials.');}catch(e){message(e.message);}});
$('#measurementForm').addEventListener('submit',async ev=>{ev.preventDefault();try {
 const parse=id=>$(id).value.trim()===''?null:Number($(id).value);
 const p={source:'user_entered',hr_bpm:parse('#hr'),quality:parse('#quality'),mean_rr_ms:parse('#meanrr'),sdrr_ms:parse('#sdrr'),rmssd_ms:parse('#rmssd'),pnn50_pct:parse('#pnn50')};
 const r=await req('/measurements',payload(p));await loadPage('measurements');message('Saved. '+r.prediction_status+(r.stress_label?' ('+r.stress_label+')':''));
 }catch(e){message(e.message);}});
$('#experimentForm').addEventListener('submit',async ev=>{ev.preventDefault();try {await req('/research/experiments',payload({title:$('#experimentTitle').value,protocol:$('#experimentProtocol').value}));await loadPage('research');message('Protocol registered.');}catch(e){message(e.message);}});
$('#assignForm').addEventListener('submit',async ev=>{ev.preventDefault();try {const r=await req('/enterprise/assign-doctor',payload({doctor_id:Number($('#assignDoctor').value),patient_id:Number($('#assignPatient').value)}));message(r.status);}catch(e){message(e.message);}});
$('#doctorLoad').addEventListener('click',async()=>{try {viewJson('#doctorMeasurements',await req('/patients/'+Number($('#doctorPatientId').value)+'/measurements'));}catch(e){message(e.message);}});
document.querySelectorAll('.nav').forEach(n=>n.addEventListener('click',()=>loadPage(n.dataset.page)));
$('#signout').addEventListener('click',signout);$('#refresh').addEventListener('click',()=>{const p=document.querySelector('.page:not([hidden])');if(p)loadPage(p.id);});

$('#exportCsv').addEventListener('click',async()=>{
 try { const r=await fetch('/api/v1/me/export.csv',{headers:{Authorization:'Bearer '+token}});
 if(!r.ok) throw new Error('Export rejected');
 const blob=await r.blob(), url=URL.createObjectURL(blob), a=document.createElement('a');
 a.href=url;a.download='my_measurements.csv';a.click();URL.revokeObjectURL(url);
 } catch(e) { message(e.message); }
});
