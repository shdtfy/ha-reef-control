// Reef Control · manual water measurements
(() => {
const tag = 'reef-measurements-card';
if (customElements.get(tag)) return;
const esc = s => String(s ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt = n => Number(n).toLocaleString('de-DE',{maximumFractionDigits:4});
const date = t => new Date(t).toLocaleString('de-DE',{dateStyle:'short',timeStyle:'short'});
const delta = n => (n>0?'+':'')+fmt(n);
const colors = ['#68daca','#a9b5ff','#e1acfb','#75c8ff','#ffc07e'];
const tone = (n,l) => !l?'':n<l[0]||n>l[3]?'red':n<l[1]||n>l[2]?'amber':'green';
const localTime = d => new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);
const css = `
:host{display:block;color:#f6f7ff;--a:#68daca}
*{box-sizing:border-box}ha-card{display:block;color:inherit;padding:18px;border:1px solid #ffffff18;border-radius:24px;background:radial-gradient(ellipse at 0 0,#14657555,transparent 58%),linear-gradient(145deg,#101c31ef,#241831eb);font:14px/1.45 var(--primary-font-family,sans-serif);overflow:hidden}
header,.row,.between,nav,.stats,.grid{display:flex;align-items:center;gap:8px}.between,header{justify-content:space-between}
h2,h3,p{margin:0}h2{font-size:23px;letter-spacing:-.6px}h3{font-size:16px;margin:17px 0 8px}small,.muted,label{color:#c1c9da;font-size:12px}
.kicker{text-transform:uppercase;letter-spacing:2px;font-size:10px;font-weight:800;color:var(--a);margin-bottom:4px}
button,input,textarea,select{font:inherit;color:inherit;background:#ffffff0b;border:1px solid #ffffff20;border-radius:13px;padding:10px;min-height:42px;max-width:100%;min-width:0}
button{cursor:pointer;touch-action:manipulation;font-weight:600}button:hover{background:#ffffff18}button:disabled{opacity:.55}button:focus-visible,input:focus-visible{outline:2px solid var(--a)}
.primary,.active{background:var(--a);color:#112332;border-color:transparent}.primary:hover,.active:hover{background:#a2efe4}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:16px}
.tile{padding:13px;text-align:left;border-radius:18px;min-height:115px}.tile:last-child:nth-child(odd){grid-column:span 2}
.tile small{display:block;font-weight:400}.value{font-size:26px;letter-spacing:-.6px;color:var(--a);font-weight:750;margin:5px 0;overflow-wrap:anywhere}
.value small{display:inline;font-size:12px;letter-spacing:0}.green{color:#80e5ad}.amber{color:#ffca76}.red,.error{color:#ff929d}
nav{margin:16px 0 10px;gap:4px}nav button{flex:1;padding:7px 2px;font-size:12px}
.plot{background:#060e214d;border-radius:16px;padding:8px;margin:8px 0}svg{width:100%;display:block;touch-action:pan-y}.stats{justify-content:space-around;text-align:center}.stats b{display:block;font-size:16px}
.row{flex-wrap:wrap}.entry{border-top:1px solid #ffffff17;padding:12px 0;overflow-wrap:anywhere}.entry button{padding:7px;font-size:12px}label{display:block;margin-top:12px}
input,textarea,select{display:block;width:100%;font-size:16px;color:white;margin-top:4px;background:#111b30;color-scheme:dark}
form .row,.actions{margin-top:16px}.actions{display:flex;gap:8px;flex-wrap:wrap}.actions button,form button{flex:1}
.error{margin-top:8px;overflow-wrap:anywhere}.hint{padding:14px 0;color:#c1c9da}.foot{width:100%;margin-top:10px;font-size:12px}
.product{background:#ffffff08;border:1px solid #ffffff19;border-left:3px solid var(--a);border-radius:16px;margin:10px 0;padding:10px 12px 0;overflow-wrap:anywhere}
.product header b{font-size:16px;color:var(--a)}.product header button{flex-shrink:0;background:transparent;border:0;color:#ced7e5}
.product button,td button{font-size:12px;padding:6px;min-height:40px}
.product strong,.product>small{display:block}.product .row{margin:10px 0}.product .row button:first-child{flex:1}
.fold{border-top:1px solid #ffffff20;padding:3px 0}.fold summary{font-size:15px}.fold .between{margin:8px 0}
.plot .barSwitch{display:flex;align-items:center;gap:6px;color:#87d6ff;font-size:13px;cursor:pointer}
.plot input[type=checkbox]{appearance:none;width:38px;min-height:22px;height:22px;border-radius:20px;padding:3px;margin:0;background:#485469;border:none;cursor:pointer}
.plot input:checked{background:#157db5}.plot input:before{content:"";display:block;width:16px;height:16px;background:white;border-radius:50%}.plot input:checked:before{transform:translateX(16px)}
.plot .readout{font-size:13px;margin:6px 0;overflow-wrap:anywhere;white-space:pre-line}.plot button{font-size:12px;padding:6px 10px}
dialog{background:#101b30;color:white;padding:12px;border:0;width:100vw;height:100dvh;max-width:100vw;max-height:100dvh;box-sizing:border-box}dialog svg{height:65dvh}dialog .plot{margin:auto}
summary{cursor:pointer;padding:12px 0;font-weight:600;font-size:13px;overflow-wrap:anywhere}
.product summary{color:var(--a);border-top:1px solid #ffffff17}.product nav{margin:0 0 12px}
.product nav button{padding:3px 0}.product details[open]{padding-bottom:10px}
.stats{gap:4px;overflow-wrap:anywhere}.stats>*{min-width:0}.product .stats b{font-size:14px}
table{color:#f3f6ff;width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;margin-top:8px}
th,td{text-align:left;padding:2px 0}th{font-size:11px;color:#b9c9de;font-weight:500;padding:7px 0}
th:nth-child(3),td:nth-child(3){text-align:right;overflow-wrap:anywhere}td:last-child:not([colspan]){width:38px;text-align:right}
tr:not(.tools):has(.dots){border-top:1px solid #ffffff17}
td.note{font-size:11px;color:#c1c9da;padding:0 0 8px;overflow-wrap:anywhere}
.tools td{text-align:right;padding-bottom:8px}.dots{font-size:21px;border:0;background:none;width:36px;color:#ced7e5}
.dots[aria-expanded=true]{background:#ffffff18;color:var(--a)}
@container(max-width:290px){table{font-size:12px}.product{padding:8px 7px 0}.product .stats b{font-size:12px}}
@container (max-width:315px){.grid{grid-template-columns:1fr}}
`;
class Measurements extends HTMLElement {
 constructor(){
  super();this.attachShadow({mode:'open'});this.expanded=new Set();this.ranges=new Map();this.limitsById=new Map();this.days=30;this.seq=0;
  this.shadowRoot.addEventListener('click',e=>{
   const b=e.target.closest('button[data-act]');
   if(b?.dataset.act==='menu'){
    const open=b.getAttribute('aria-expanded')==='false';
    const row=b.closest('tr').nextElementSibling;
    const tools=row.classList.contains('tools')?row:row.nextElementSibling;
    this.shadowRoot.querySelectorAll('.tools').forEach(t=>t.hidden=true);
    this.shadowRoot.querySelectorAll('.dots').forEach(t=>t.setAttribute('aria-expanded','false'));
    tools.hidden=!open;b.setAttribute('aria-expanded',String(open));return
   }
   if(b&&!this.busy)this.action(b.dataset.act,b.dataset.arg);
  });
  this.shadowRoot.addEventListener('submit',e=>{e.preventDefault();if(!this.busy)this.submit(e.target)});
 }
 static getStubConfig(){return {}}
 getCardSize(){return 6}
 setConfig(config){this.dosing=false;this.form=null;this.config=config;this.selected=null;this.sig=null;this.seq++;this.update()}
 set hass(h){this.h=h;this.update()}
 update(){
  if(!this.h||!this.config)return;
  const all=Object.values(this.h.states).filter(s=>s.entity_id.startsWith('number.')&&s.attributes.journal_key);
  const ids=[...new Set(all.map(s=>s.attributes.journal_aquarium))];
  const anchor=this.config.entity;
  const id=anchor?this.h.states[anchor]?.attributes.journal_aquarium:ids.length===1?ids[0]:this.tank;
  const items=all.filter(s=>id&&s.attributes.journal_aquarium===id);
  if(this.form||this.busy)return;
  this.items=items;
  const order=['kh','calcium','magnesium','nitrate','phosphate'];
  this.items.sort((a,b)=>order.indexOf(a.attributes.journal_key)-order.indexOf(b.attributes.journal_key));
  const sig=JSON.stringify(all.map(s=>[s.entity_id,s.state,s.attributes.journal_revision,s.attributes.dose_revision,s.attributes.dose_day,s.attributes.journal_name]));
  if(sig===this.sig)return;
  this.sig=sig;
  if(!this.items.length){
   this.page('<h2>Meine Messungen</h2>'+(!anchor&&ids.length>1?ids.map(t=>this.btn(all.find(s=>s.attributes.journal_aquarium===t).attributes.journal_name,'tank',t,'foot')).join(''):'<p class="hint">Keine manuellen Messwerte gefunden. Bitte Reef Control und die ausgewählte Entität prüfen.</p>'));return;
  }
  if(this.dosing)return this.openDoses();
  if(this.selected&&this.item)this.load();else this.home()
 }
 get item(){return this.items.find(s=>s.entity_id===this.selected)}
 btn(label,act,arg='',cl=''){return `<button type="button" class="${cl}" data-act="${act}" data-arg="${esc(arg)}">${esc(label)}</button>`}
 page(html){this.shadowRoot.innerHTML='<style>'+css+'</style><ha-card style="container-type:inline-size">'+html+'<div role="alert" class="error"></div></ha-card>'}
 tabs(){
  return '<nav>'+this.btn('Messwerte','home','',this.dosing?'':'active')+this.btn('Dosierungen','doses','',this.dosing?'active':'')+'</nav>'
 }
 doseApi(data){
  return this.h.callApi('POST','reef_control/measurements/'+this.items[0].entity_id,{...data,scope:'doses'})
 }
 async openDoses(){
  this.form=null;this.dosing=true;this.selected=null;
  const seq=++this.seq;
  this.page(this.tabs()+'<small>Protokoll wird geladen …</small>');
  try{
   const log=await this.doseApi({op:'read'});
   if(seq!==this.seq)return;
   this.log=log;this.showDoses()
  }catch(e){if(seq===this.seq)this.error(e)}
 }
 color(key,id=''){
  const i=['kh','calcium','magnesium','nitrate','phosphate'].indexOf(key);
  return i>=0?colors[i]:'hsl('+([...id].reduce((n,c)=>(n*31+c.charCodeAt(0))%360,0))+' 72% 77%)'
 }
 sum(rows){return rows.reduce((n,r)=>n+Math.round(r.amount*10000),0)/10000}
 table(rows,dose,unit='',limits=null){
  if(!rows.length)return '<p class="hint">Keine Einträge im Zeitraum</p>';
  const tz=dose?this.h.config?.time_zone:undefined;
  const day=new Intl.DateTimeFormat('de-DE',{dateStyle:'short',timeZone:tz});
  const time=new Intl.DateTimeFormat('de-DE',{timeStyle:'short',timeZone:tz});
  return '<table><thead><tr><th>Datum</th><th>Zeit</th><th>'+(dose?'Menge':'Wert')+'</th><th aria-label="Aktionen"></th></tr></thead><tbody>'+
   rows.map(r=>{
    const d=new Date(r.at),note=[r.method,r.note].filter(Boolean).map(esc).join(' · ');
    return `<tr><td>${day.format(d)}</td><td>${time.format(d)}</td><td class="${dose?'':tone(r.value,limits)}"><b>${fmt(dose?r.amount:r.value)}</b> <small>${dose?'ml':unit}</small></td>
     <td><button type="button" class="dots" aria-expanded="false" aria-label="Aktionen für ${date(r.at)}" data-act="menu">⋮</button></td></tr>
     ${note?'<tr><td colspan="4" class="note">'+note+'</td></tr>':''}
     <tr hidden class="tools"><td colspan="4">${this.btn('Bearbeiten',dose?'de':'edit',r.id)} ${this.btn('Löschen',dose?'dd':'delete',r.id,'red')}</td></tr>`
   }).join('')+'</tbody></table>'
 }
 showDoses(msg=''){
  const {products,rows}=this.log, a=this.items[0].attributes;
  const today=a.dose_day, now=Date.now(), tz=this.h.config?.time_zone;
  const groups=new Map(products.map(p=>[p.id,{...p,rows:[]}]));
  for(const r of rows){
   if(!groups.has(r.product))groups.set(r.product,{id:r.product,name:r.name,key:r.key,archived:true,rows:[]});
   groups.get(r.product).rows.push(r)
  }
  const clock=t=>new Date(t).toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit',timeZone:tz});
  const card=p=>{
   const list=p.rows.filter(r=>r.day===today),last=p.rows.at(-1),id=p.id;
   const days=this.ranges.get(id)||30,limit=this.limitsById.get(id)||12;
   const history=p.rows.filter(r=>Date.parse(r.at)>=now-days*86400000).reverse(),total=this.sum(history);
   const accent=this.color(p.key,id);
   const status=list.length?'<strong class="green">✓ '+fmt(this.sum(list))+' ml erfasst</strong><small>'+list.map(r=>clock(r.at)+' · '+fmt(r.amount)+' ml').join(' / ')+'</small>':
    '<strong class="'+(p.daily?'amber':'muted')+'">Heute kein Eintrag</strong><small>'+(last?'Zuletzt '+new Date(last.at).toLocaleString('de-DE',{dateStyle:'short',timeStyle:'short',timeZone:tz})+' · '+fmt(last.amount)+' ml':p.daily?'Täglich':'Bei Bedarf')+'</small>';
   return `<section class="product" style="--a:${accent}">
    <header><b>${esc(p.name)}</b>${p.archived?'<small>Archiv</small>':this.btn('Anpassen','dp',id)}</header>
    ${p.archived?'':status+'<div class="row">'+this.btn((list.length?'Weitere ':'')+fmt(p.amount)+' ml erfassen','quick',id,list.length?'':'primary')+this.btn('Nachtragen','da',id)+'</div>'}
    <details data-product="${esc(id)}" ${this.expanded.has(id)?'open':''}>
    <summary>Verlauf · ${days} Tage · ${fmt(total)} ml</summary>
    <nav>${[7,30,90,365].map(d=>this.btn(d===365?'1 Jahr':d+' Tage','dr',id+':'+d,d===days?'active':'')).join('')}</nav>
    <div class="stats"><div><small>Gesamt</small><b>${fmt(total)} ml</b></div><div><small>Ø pro Tag</small><b>${fmt(Number((total/days).toPrecision(3)))} ml</b></div><div><small>Einträge</small><b>${history.length}</b></div></div>
    ${this.table(history.slice(0,limit),true)}
    ${history.length>limit?this.btn('Weitere anzeigen','dm',id,'foot'):''}</details></section>`
  };
  const all=[...groups.values()],archive=all.filter(p=>p.archived);
  this.page(`<div class="kicker">Reef Control · Messbuch</div><h2>Dosierungen</h2><small>${esc(a.journal_name)} · ${esc(today?.split('-').reverse().join('.'))} · HA-Zeit</small>
   ${this.tabs()}<div class="green" role="status">${esc(msg)}</div><h3>Heute</h3>
   ${products.length?all.filter(p=>!p.archived).map(card).join(''):'<p class="hint">Lege dein erstes Präparat mit der üblichen Menge in ml an.</p>'}
   ${this.btn('＋ Präparat','dp','','foot')}
   ${archive.length?'<h3>Entfernte Präparate</h3>'+archive.map(card).join(''):''}
   <p class="hint">Nur bereits erfolgte Dosierungen eintragen. Das Messbuch steuert keine Pumpe.</p>`);
  this.shadowRoot.querySelectorAll('details[data-product]').forEach(el=>{
   el.ontoggle=()=>{if(el.isConnected)this.expanded[el.open?'add':'delete'](el.dataset.product)}
  })
 }
 doseEditor(act,id){
  const product=act==='dp',edit=act==='de';
  const r=(edit?this.log.rows:this.log.products).find(p=>p.id===id);
  this.form={dose:true,op:product?'product':edit?'edit':'add',id,r};
  this.page('<div class="kicker">Dosierungen</div><h2>'+(product?'Präparat':esc(r.name))+'</h2><form>'+
   (product?'<label>Name<input name="name" required maxlength="60" placeholder="z. B. Elementals P" value="'+esc(r?.name)+'"></label>':'')+
   '<label>'+(product?'Standardmenge':'Dosierte Menge')+' in ml<input name="amount" required inputmode="decimal" value="'+esc(r?.amount)+'"></label>'+
   (product?'<label>Im Messverlauf anzeigen<select name="key"><option value="">Keine Zuordnung</option>'+this.items.map(({attributes:a})=>'<option value="'+esc(a.journal_key)+'" '+(r?.key===a.journal_key?'selected':'')+'>'+esc(a.journal_label)+'</option>').join('')+'</select></label>'+
    '<label><input style="display:inline;width:auto;min-height:0" type="checkbox" name="daily" '+(r?.daily?'checked':'')+'> Täglich · für Erinnerung vormerken</label><small>Push erfordert eine separate Automation. Änderungen gelten für neue Einträge.</small>':
    '<label>Datum und Uhrzeit (Gerätezeit)<input required type="datetime-local" name="at" max="'+localTime(new Date())+'" value="'+localTime(edit?new Date(r.at):new Date())+'"></label>')+
   '<div class="row">'+this.btn('Abbrechen','doses')+'<button class="primary" type="submit">Speichern</button></div></form>'+
   (product&&id?this.btn('Präparat entfernen','remove',id,'foot red'):''))
 }
 async doseSave(data){
  this.busy=true;
  const seq=++this.seq,revision=this.log.revision;
  const buttons=this.shadowRoot.querySelectorAll('button');
  buttons.forEach(b=>b.disabled=true);
  try{
   let log=await this.doseApi({...data,revision});
   if(seq!==this.seq)return;
   if(log.duplicate){
    const details=log.duplicate.map(r=>date(r.at)+' · '+fmt(r.amount)+' ml').join('\n');
    if(!confirm('Achtung, für diesen Tag bereits erfasst (Gerätezeit)\n'+details+'\nTrotzdem '+data.amount+' ml speichern?'))return;
    log=await this.doseApi({...data,revision,confirm_day:log.day});
   }
   if(seq!==this.seq)return;
   this.log=log;this.form=null;this.showDoses('Gespeichert')
  }catch(e){this.error(e)}
  finally{buttons.forEach(b=>b.disabled=false);this.busy=false;this.update()}
 }
 home(){
  this.dosing=false;
  this.selected=null;this.form=null;this.seq++;
  this.page(`<div class="kicker">Reef Control · Messbuch</div><header><h2>${esc(this.config.title||'Meine Wasserwerte')}</h2></header><small>${esc(this.items[0]?.attributes.journal_name)} · Manuelle Messungen</small>
  ${this.tabs()}${this.items[0]?.attributes.dose_missing?.length?'<div class="amber" style="overflow-wrap:anywhere">Heute ohne Eintrag · '+this.items[0].attributes.dose_missing.map(esc).join(', ')+'</div>':''}<div class="grid">${this.items.map((s,i)=>{
   const a=s.attributes,v=Number(s.state),ok=Number.isFinite(v)&&a.journal_count>0;
   const d=ok&&a.journal_previous!=null?v-a.journal_previous:null;
   return `<button class="tile" data-act="open" data-arg="${esc(s.entity_id)}" style="--a:${this.color(a.journal_key)}"><div class="between">${esc(a.journal_label)} <span style="color:var(--a)">${d==null?'＋':d>0?'↗':d<0?'↘':'→'}</span></div>
   <div class="value ${ok?tone(v,a.journal_limits):''}">${ok?fmt(v):'–'} <small>${esc(a.unit_of_measurement)}</small></div>
   <small>${ok?date(a.last_measurement):'Messung eintragen'}</small></button>`
  }).join('')}</div>`+(this.tank?this.btn('Aquarium wechseln','tank','','foot'):''))
 }
 async api(body){return this.h.callApi('POST','reef_control/measurements/'+this.selected,body)}
 error(e){this.shadowRoot.querySelector('.error').textContent=e?.body?.message||e?.message||'Aktion fehlgeschlagen. Verbindung und Berechtigungen prüfen.'}
 async load(){
  const seq=++this.seq;this.page(this.btn('‹ Übersicht','home')+'<p class="hint">Messungen werden geladen …</p>');
  try{const [b,log]=await Promise.all([this.api({op:'read'}),this.doseApi({op:'read'})]);if(seq!==this.seq)return;this.book=b;this.log=log;this.detail()}
  catch(e){if(seq===this.seq)this.error(e)}
 }
 async save(data){
  this.busy=true;const seq=++this.seq;
  const buttons=this.shadowRoot.querySelectorAll('button');buttons.forEach(b=>b.disabled=true);
  try{
   const count=this.book.rows.length;
   const b=await this.api({...data,revision:this.book.revision});
   if(seq!==this.seq)return;
   this.book=b;this.form=null;this.detail(data.op==='import'?(b.rows.length-count)+' Messungen übernommen':'Gespeichert');
  }catch(e){if(seq===this.seq)this.error(e)}
  finally{this.busy=false;buttons.forEach(b=>b.disabled=false)}
 }
 action(act,arg){
  if(act==='doses')return this.openDoses();
  if(['dp','da','de'].includes(act))return this.doseEditor(act,arg);
  if(act==='dr'||act==='dm'){
   const [id,d]=arg.split(':');
   this.expanded.add(id);
   if(d){this.ranges.set(id,Number(d));this.limitsById.set(id,12)}
   else this.limitsById.set(id,(this.limitsById.get(id)||12)+20);
   return this.showDoses()
  }
  if(act==='quick')return this.doseSave({op:'add',product:arg,at:new Date().toISOString(),amount:this.log.products.find(p=>p.id===arg).amount});
  if(act==='dd'&&confirm('Dosierung aus dem Protokoll löschen?'))return this.doseSave({op:'delete',id:arg});
  if(act==='remove'&&confirm('Präparat entfernen? Bisherige Einträge bleiben erhalten.'))return this.doseSave({op:'remove',id:arg});
  if(act==='csv'){
   const a=this.item.attributes;
   const cell=v=>'"'+String(v??'').replace(/^(?=\s*[=+@-])/,"'").replaceAll('"','""')+'"';
   const lines=[['Zeit (UTC)','Wert','Einheit','Messgerät','Notiz'],...this.book.rows.map(r=>
    [r.at,String(r.value).replace('.',','),a.unit_of_measurement,r.method,r.note])];
   const file=new Blob(['\uFEFF'+lines.map(row=>row.map(cell).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'});
   const link=document.createElement('a');link.href=URL.createObjectURL(file);
   link.download='reef-'+a.journal_key+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  }
  if(act==='tank'){this.tank=arg;this.sig=null;this.update()}
  if(act==='home'){this.form=null;this.home()}
  if(act==='open'){this.selected=arg;this.limit=12;this.load()}
  if(act==='period'){this.days=Number(arg);this.detail()}
  if(act==='cancel'){this.form=null;this.load()}
  if(act==='more'){this.limit+=20;this.detail();this.shadowRoot.querySelector('.all').open=true}
  if(['add','edit','limits'].includes(act))this.editor(act,arg);
  if(act==='delete'&&confirm('Diese Messung endgültig löschen?'))this.save({op:act,id:arg});
  if(act==='import'&&confirm('Noch vorhandene frühere manuelle Messungen für diesen Wert aus dem HA-Verlauf übernehmen?'))this.save({op:act});
 }
 editor(op,id){
  const a=this.item.attributes,r=this.book.rows.find(x=>x.id===id);
  this.form={op,id,r};
  const field=(label,key,value)=>`<label>${label}<input required inputmode="decimal" name="${key}" value="${esc(value)}"></label>`;
  this.page(`<div class="kicker">${esc(a.journal_label)} · ${esc(a.unit_of_measurement)}</div><h2>${op==='limits'?'Zielbereich':r?'Messung bearbeiten':'Neue Messung'}</h2><form>`+
   (op==='limits'?'<p class="hint">Grün im Zielbereich, gelb bis zu den äußeren Grenzen, darüber und darunter rot.</p>'+['Rot unter','Ziel von','Ziel bis','Rot über'].map((l,i)=>field(l,'l'+i,this.book.limits?.[i])).join('')+this.btn('Farbgrenzen entfernen','clear','','foot'):
   field('Messwert','value',r?.value)+`<label>Datum und Uhrzeit (Gerätezeit)<input type="datetime-local" required name="at" value="${localTime(r?new Date(r.at):new Date())}" max="${localTime(new Date())}"></label>
   <label>Messgerät oder Methode<input name="method" maxlength="80" placeholder="z. B. Hanna Checker" value="${esc(r?.method)}"></label>
   <label>Notiz<textarea name="note" maxlength="500" rows="3">${esc(r?.note)}</textarea></label>`)+
   '<div class="row">'+this.btn('Abbrechen','cancel')+'<button type="submit" class="primary">Speichern</button></div></form>');
  const clear=this.shadowRoot.querySelector('[data-act=clear]');
  if(clear)clear.onclick=()=>{if(!this.busy&&confirm('Farbgrenzen entfernen?'))this.save({op:'limits',limits:null})};
 }
 submit(form){
  const data=Object.fromEntries(new FormData(form)),{op,id,r}=this.form;
  if(this.form.dose){
   if(op==='product')return this.doseSave({...data,id,op,daily:data.daily==='on'});
   const t=new Date(data.at);
   if(!Number.isFinite(+t)||localTime(t)!==data.at||t>new Date())return this.error(new Error('Datum und Uhrzeit prüfen.'));
   return this.doseSave({...data,op,id,product:id,at:op==='edit'&&localTime(new Date(r.at))===data.at?r.at:t.toISOString()})
  }
  if(op==='limits')return this.save({op,limits:[data.l0,data.l1,data.l2,data.l3]});
  const time=new Date(data.at);
  if(!Number.isFinite(+time)||localTime(time)!==data.at||time>new Date())return this.error(new Error('Datum und Uhrzeit prüfen.'));
  data.at=r&&localTime(new Date(r.at))===data.at?r.at:time.toISOString();
  this.save({...data,op,id})
 }
 detail(msg=''){
  const a=this.item.attributes,unit=esc(a.unit_of_measurement),{rows,limits}=this.book;
  const last=rows.at(-1),prev=rows.at(-2),now=Date.now(),start=now-this.days*86400000;
  this.markers=this.log.rows.filter(r=>r.key===a.journal_key&&Date.parse(r.at)>=start&&Date.parse(r.at)<=now);
  const series=rows.filter(r=>Date.parse(r.at)>=start&&Date.parse(r.at)<=now),vs=series.map(r=>r.value);
  const total=this.sum(this.markers),change=vs.at(-1)-vs[0],v=vs.at(-1);
  const ago=r=>{
   if(!r)return '–';
   const m=Math.floor((now-Date.parse(r.at))/60000);
   return m<0?date(r.at):m<1?'gerade eben':m<60?'vor '+m+' Min.':m<1440?'vor '+Math.floor(m/60)+' Std.':m<2880?'gestern':'vor '+Math.floor(m/1440)+' Tagen'
  };
  const dose=this.log.rows.filter(r=>r.key===a.journal_key&&Date.parse(r.at)<=now).at(-1);
  const stats=[
   ['Entwicklung',vs.length<2?'Zu wenige Messungen':(change>0?'Steigend':change<0?'Fallend':'Stabil')+' · '+delta(change)+' '+unit],
   ['Dosiert',fmt(total)+' ml'],['Ø Dosierung',fmt(Number((total/this.days).toFixed(2)))+' ml/Tag'],
   ['Messungen',vs.length],['Dosierungen',this.markers.length],
   ['Zielbereich',!limits?'Nicht festgelegt':!vs.length?'Keine Messung':v<limits[1]?'Unterschritten':v>limits[2]?'Überschritten':'Im Zielbereich']
  ];
  this.page(`<header>${this.btn('‹ Übersicht','home')}${this.btn('Zielbereich','limits')}</header>
   <div style="--a:${this.color(a.journal_key)}"><h3>${esc(a.journal_label)}</h3><div class="between"><div class="value ${last?tone(last.value,limits):''}">${last?fmt(last.value):'–'} <small>${unit}</small></div>${this.btn('＋ Messung','add','','primary')}</div>
   <small>${last?date(last.at):'Noch keine Messung'}${prev?' · Δ '+delta(last.value-prev.value):''}</small>
   <div role="status" class="green">${esc(msg)}</div>
   <nav>${[7,30,90,365].map(d=>this.btn(d===365?'1 Jahr':d+' Tage','period',d,d===this.days?'active':'')).join('')}</nav>
   <div class="chartHost"><section class="plot">
   <div class="between">${this.markers.length?'<label class="barSwitch"><input type="checkbox" role="switch" '+(this.hideBars?'':'checked')+'>Dosierungen (ml)</label>':'<small>Messverlauf</small>'}<button class="zoom">Vollbild</button></div>
   <div class="drawing"></div>
   ${limits?'<small class="green">Ziel '+fmt(limits[1])+' – '+fmt(limits[2])+' '+unit+'</small>':''}</section></div>
   <dialog aria-label="Messverlauf"><b>${esc(a.journal_label)} · ${this.days} Tage</b></dialog>
   <details class="fold"><summary>Auswertung · ${this.days} Tage</summary>
   ${stats.map(([label,value])=>`<div class="between"><small>${label}</small><b>${value}</b></div>`).join('')}
   <p class="muted">Letzte Messung · ${ago(last)}<br>Letzte Dosierung · ${dose?ago(dose)+' · '+fmt(dose.amount)+' ml':'–'}</p>
   ${vs.length?'<div class="stats">'+[['Minimum',Math.min(...vs)],['Mittelwert',vs.reduce((a,b)=>a+b,0)/vs.length],['Maximum',Math.max(...vs)]].map(([l,v])=>'<div><small>'+l+'</small><b>'+fmt(v)+'</b></div>').join('')+'</div>':''}
   </details>
   <details class="fold"><summary style="color:#87d6ff">Dosierungen · ${this.markers.length} · ${fmt(total)} ml</summary>
   ${this.markers.slice().reverse().map(r=>'<p class="muted">'+date(r.at)+' · '+esc(r.name)+' · '+fmt(r.amount)+' ml</p>').join('')||'<small>Keine Dosierungen im Zeitraum</small>'}</details>
   <details class="fold all"><summary>Alle Messungen · ${rows.length}</summary>
   ${this.table(rows.slice(-this.limit).reverse(),false,unit,limits)}
   ${rows.length>this.limit?this.btn('Weitere anzeigen','more','','foot'):''}
   ${rows.length?this.btn('Alle Messungen als CSV','csv','','foot'):''}
   ${this.book.imported?'':this.btn('Frühere HA-Messungen übernehmen','import','','foot')}</details></div>`);
  const q=x=>this.shadowRoot.querySelector(x),dialog=q('dialog'),zoom=q('.zoom');
  zoom.onclick=()=>{
   if(dialog.open)return dialog.close();
   dialog.append(q('.plot'));zoom.textContent='Schließen';dialog.showModal()
  };
  dialog.onclose=()=>{q('.chartHost').append(q('.plot'));zoom.textContent='Vollbild';zoom.focus({preventScroll:true})};
  const draw=()=>{
   q('.drawing').innerHTML=this.plot(series,start,now,limits);
   const svg=q('svg');
   if(!svg)return;
   svg.onclick=e=>{
    const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    const nearest=list=>list.reduce((best,p)=>!best||Math.abs(p.x-pt.x)<Math.abs(best.x-pt.x)?p:best,null);
    const dot=nearest(this.points),bar=nearest(this.bars);
    const hit=bar&&Math.abs(bar.x-pt.x)<10&&pt.y>=bar.y-6&&pt.y<=163&&(!dot||Math.hypot(dot.x-pt.x,dot.y-pt.y)>6);
    const pick=hit?bar:dot;
    if(!pick)return;
    q('.guide').setAttribute('d','M'+pick.x+' 20V156');
    q('.readout').textContent=hit?bar.rows.map(m=>date(m.at)+' · '+m.name+' · '+fmt(m.amount)+' ml').join('\n'):date(dot.r.at)+' · '+fmt(dot.r.value)+' '+a.unit_of_measurement;
    q('.readout').style.color=hit?'#87d6ff':'var(--a)'
   }
  };
  if(q('.barSwitch input'))q('.barSwitch input').onchange=e=>{this.hideBars=!e.target.checked;draw()};
  draw()
 }
 plot(rows,start,now,l){
  const vals=rows.map(r=>r.value);if(l)vals.push(l[1],l[2]);
  const show=!this.hideBars&&this.markers.length;
  if(!rows.length&&!show)return '<p class="muted">Keine Messung in diesem Zeitraum</p>';
  const lo=vals.length?Math.min(...vals):0,hi=vals.length?Math.max(...vals):1;
  const nice=n=>{const base=10**Math.floor(Math.log10(n));return base*([1,2,2.5,5,10].find(k=>k*base>=n)||10)};
  const step=nice((hi-lo)/3||Number(this.item.attributes.step)||.1);
  const bottom=Math.max(0,Math.floor(lo/step+1e-8)*step-(hi===lo?step:0)),top=Math.max(bottom+2*step,Math.ceil(hi/step-1e-8)*step);
  const w=show?224:255,x=r=>52+w*(Date.parse(r.at)-start)/(now-start),y=v=>156-132*(v-bottom)/(top-bottom);
  const points=this.points=rows.map(r=>({x:x(r),y:y(r.value),r}));
  const bars=this.bars=[];
  for(const r of show?this.markers:[]){
   const prev=bars.at(-1);
   if(prev&&x(r)-prev.x<5)prev.rows.push(r);
   else bars.push({x:x(r),rows:[r]})
  }
  for(const b of bars)b.amount=this.sum(b.rows);
  const scale=bars.length?nice(Math.max(...bars.map(b=>b.amount))):1;
  const day=t=>new Date(t).toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit'});
  return `<svg viewBox="0 0 320 184" role="img" aria-label="Messverlauf mit ${rows.length} Messungen" fill="#bccadb" font-size="11">
   <defs><linearGradient id="water" x2="0" y2="1"><stop stop-color="#7ad9ff" stop-opacity=".68"/><stop offset="1" stop-color="#389ae8" stop-opacity=".25"/></linearGradient></defs>
   <text x="52" y="13">${esc(this.item.attributes.unit_of_measurement)}</text>
   ${l?`<rect x="52" y="${y(l[2])}" width="${w}" height="${y(l[1])-y(l[2])}" fill="#64ec92" opacity=".17"/>`:''}
   ${Array.from({length:Math.round((top-bottom)/step)+1},(_,i)=>{const v=bottom+i*step;return `<path d="M52 ${y(v)}h${w}" stroke="#ffffff26" stroke-dasharray="3 4"/><text x="44" y="${y(v)+4}" text-anchor="end">${vals.length?fmt(v):''}</text>`}).join('')}
   ${[0,.5,1].map(f=>`<text x="${52+w*f}" y="177" text-anchor="${f===0?'start':f===1?'end':'middle'}">${day(start+(now-start)*f)}</text>`).join('')}
   ${show?`<g fill="#87d6ff"><text x="286" y="13">ml</text><text x="286" y="28">${fmt(scale*2)}</text><text x="286" y="94">${fmt(scale)}</text><text x="286" y="160">0</text></g>`:''}
   ${bars.map((b,i)=>{
    const width=Math.min(13,b.x-(bars[i-1]?.x??-20)-1,(bars[i+1]?.x??350)-b.x-1);
    const h=66*b.amount/scale;b.y=156-h;
    return `<rect class="doseBar" x="${b.x-width/2}" y="${b.y}" width="${width}" height="${h}" rx="2" fill="url(#water)"><title>${fmt(b.amount)} ml</title></rect>`
   }).join('')}
   <path class="guide" stroke="#fff9" stroke-dasharray="3 3"/>
   <polyline pointer-events="none" points="${points.map(p=>p.x+','+p.y).join(' ')}" fill="none" stroke="var(--a)" stroke-width="2.6" stroke-linejoin="round"/>
   ${points.map(p=>`<circle cx="${p.x}" cy="${p.y}" r="3.7" fill="var(--a)" stroke="#17263b"/>`).join('')}</svg>
   <div class="readout muted" aria-live="polite">${!rows.length?'Keine Messung im Zeitraum · ':''}${show?'Balken oder Messpunkt':'Messpunkt'} antippen für Details</div>`
 }
}
customElements.define(tag,Measurements);
(window.customCards ||= []).push({type:tag,name:'Reef Control · Messbuch',description:'Manuelle Wasserwerte, Messverlauf und Dosierungen'});
})();

