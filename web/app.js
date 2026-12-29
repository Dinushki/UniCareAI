'use strict';
const $=id=>document.getElementById(id);
const paths={
 plus:'M12 5v14M5 12h14',x:'M6 6l12 12M6 18L18 6',menu:'M3 6h18M3 12h18M3 18h18',
 book:'M12 6Q8 3 2 5v15q5-2 10 1 5-3 10-1V5q-6-2-10 1v15',
 bookmark:'M5 4q0-2 2-2h10q2 0 2 2v18l-7-5-7 5z',
 wind:'M2 8h9a3 3 0 1 0-3-3M3 12h16a3 3 0 1 0-3-3M4 16h10a3 3 0 1 1-3 3',
 info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v6M12 7v.4',
 heart:'M2 11C-1 5 6 0 12 6 18 0 25 5 22 11L12 21 5 14M2 12h6l2-4 3 8 2-4h5',
 up:'M12 20V4m-7 7 7-7 7 7',arrow:'M5 19 19 5M6 5h13v13',go:'M9 5l7 7-7 7',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3',
 user:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21c0-9 16-9 16 0',
 pause:'M9 6v12M15 6v12',play:'M7 4v16l12-8z',
 calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4M17 3v4M3 10h18M8 15l3 3 5-5',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2M12 21v2M1 12h2M21 12h2M4 4l2 2M18 18l2 2M4 20l2-2M18 6l2-2',
 group:'M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 21c0-9 14-9 14 0M16 4a4 4 0 0 1 0 8M18 15q4 1 4 6',
 chat:'M7 20l-5 2 2-5a10 10 0 1 1 3 3M8 10h8M8 14h5',
 leaf:'M3 21 15 9M6 18Q-1 3 21 3 22 23 6 18',
 lake:'M2 9l6-6 8 7 3-4 3 4M2 14q4-3 10 0t10 0M2 19q4-3 10 0t10 0'
};
function el(tag,cls='',txt=''){const n=document.createElement(tag);n.className=cls;n.textContent=txt;return n}
function icon(name){
 const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path');
 for(const [k,v] of Object.entries({viewBox:'0 0 24 24',stroke:'currentColor',fill:'none','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))s.setAttribute(k,v);
 p.setAttribute('d',paths[name]);s.append(p);return s
}
document.querySelectorAll('[data-i]').forEach(n=>n.prepend(icon(n.dataset.i)));
function btn(txt,fn,cls='',i){const b=el('button',cls,txt);b.type='button';b.onclick=fn;if(i)b.prepend(icon(i));return b}
function link(name,url){const a=el('a','',name+' ↗');a.target='_blank';a.rel='noopener noreferrer';if(url.startsWith('https://'))a.href=url;return a}
const modal=$('modal'),body=$('body'),thread=$('thread'),q=$('q');
let user=null,guest=[],guides=[],active=null,chats=[],serial=0,busy=false,quiet=false,timer=0;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function rail(show){$('rail').classList.toggle('open',show);$('shade').hidden=!show;if(show)$('closeRail').focus()}
$('menu').onclick=()=>rail(true);$('shade').onclick=$('closeRail').onclick=()=>rail(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape')rail(false)});
function popup(title){
 rail(false);clearInterval(timer);$('title').textContent=title;body.replaceChildren();$('error').textContent='';
 if(!modal.open)modal.showModal();modal.scrollTop=0;
}
modal.onclose=()=>clearInterval(timer);
$('close').onclick=()=>modal.close();
async function api(path,params){
 const res=await fetch('/'+path,params?{method:'POST',headers:{'Content-Type':'application/json','X-UniCare':document.querySelector('[name=token]').content},body:JSON.stringify(params)}:{});
 const data=await res.json();if(!res.ok)throw Error(data.error||'Refresh this page to reconnect.');return data
}
async function account(action,fields={}){
 const data=await api('account',{action,owner:user?.handle,...fields});
 user=data.user;profileButton();return user
}
function saved(){return user?user.saved:guest}
function profileButton(){
 const b=$('account'),ava=el('span','avatar '+(user?.avatar||'')),line=el('span'),end=el('span','end');
 ava.append(icon(({Fern:'leaf',Lake:'lake',Dawn:'sun',Lilac:'heart'})[user?.avatar]||'user'));
 line.append(el('b','',user?user.handle:'Guest'),el('small','',user?'View profile':'Sign in or register'));
 end.append(icon('go'));b.replaceChildren(ava,line,end);$('total').textContent=saved().length;
}
function field(form,label,type='text',name=''){
 const l=el('label','',label),input=el('input');input.type=type;input.required=true;input.autocomplete=name||'off';l.append(input);form.append(l);return input
}
function submit(form,title,fn){
 const b=el('button','solid',title);form.append(b);
 form.onsubmit=async e=>{e.preventDefault();b.disabled=true;$('error').textContent='';
 try{await fn()}catch(err){$('error').textContent=err.message}finally{b.disabled=false}}
}
function reset(){guest=[];chats=[];openChat(null);quiet=user?.quiet||false;motion();profileButton()}
function sign(create=false){
 popup(create?'Create a local profile':'Welcome back');
 body.append(el('p','','Use a fictional alias and a unique demo passphrase. Only saved guides and preferences stay on this computer. Chats clear when you sign in or leave.'));
 const f=el('form');body.append(f);
 const alias=field(f,'Alias','text','username');alias.placeholder='e.g. RiverFern';alias.maxLength=20;
 const pw=field(f,'Passphrase · 12–128 characters','password',create?'new-password':'current-password');pw.minLength=12;pw.maxLength=128;
 submit(f,create?'Create profile':'Sign in',async()=>{await account(create?'create':'login',{handle:alias.value.trim(),password:pw.value});reset();modal.close()});
 body.append(btn(create?'Already registered? Sign in':'Create a local profile',()=>sign(!create),'alt'),btn('Continue as guest',()=>modal.close(),'alt'));alias.focus()
}
function profile(){
 if(!user)return sign();
 popup('Your profile');body.append(el('p','','Signed in as '+user.handle+' · '+saved().length+' saved guides. Only this device has your profile.'));
 const f=el('form'),l=el('label','','Avatar'),s=el('select');
 for(const name of ['Fern','Dawn','Lake','Lilac'])s.append(new Option(name,name));
 s.value=user.avatar;l.append(s);const check=el('input');check.type='checkbox';check.checked=quiet;
 const m=el('label','',' Pause background motion');m.prepend(check);f.append(l,m);body.append(f);
 submit(f,'Save preferences',async()=>{await account('update',{avatar:s.value,quiet:check.checked});quiet=user.quiet;motion();modal.close()});
 body.append(btn('Sign out',async()=>{try{await account('logout');reset();modal.close()}catch(e){$('error').textContent=e.message}},'alt'),
 btn('Delete local profile',()=>{popup('Delete this profile?');body.append(el('p','','Your alias, passphrase record, saved guides and settings will be removed from this device. This cannot be undone.'));
 const form=el('form');body.append(form);const pw=field(form,'Confirm passphrase','password','current-password');
 submit(form,'Permanently delete',async()=>{await account('delete',{password:pw.value});reset();modal.close()});body.append(btn('Cancel',profile,'alt'))},'danger'))
}
$('account').onclick=profile;
function resources(only=false){
 popup(only?'Saved guides':'Student guides');
 body.append(el('p','',only?(user?'Stored in your local profile.':'Guest bookmarks last until you refresh or sign in.'):'Browse general guides adapted from OpenStax and separate KDU information. Source links open online.'));
 const search=el('input');search.placeholder='Search guides…';search.type='search';search.setAttribute('aria-label','Search guides');
 const list=el('div');body.append(search,list);
 function draw(){
 list.replaceChildren();
 for(const g of guides){
  if(only&&!saved().includes(g.id))continue;
  if(!(g.title+' '+g.text+' '+g.source).toLowerCase().includes(search.value.trim().toLowerCase()))continue;
  const d=el('details','guide'),setLabel=()=>{b.replaceChildren(icon('bookmark'),saved().includes(g.id)?'Remove bookmark':'Save guide')};
  const b=btn('',async()=>{b.disabled=true;
   try{if(user)await account('bookmark',{guide:g.id});
   else{guest=guest.includes(g.id)?guest.filter(x=>x!==g.id):guest.concat(g.id);profileButton()}
   if(only)draw();else setLabel()}catch(e){$('error').textContent=e.message}finally{b.disabled=false}});
  setLabel();d.append(el('summary','',g.title),el('small','',g.scope==='general_guidance'?'General guidance':'Institutional information'),el('p','',g.text),link(g.source,g.source_url));
  if(g.license)d.append(link(g.license,g.license_url));d.append(b);list.append(d);
 }
 if(!list.children.length)list.append(el('p','',only&&!saved().length?'Open a student guide and select “Save guide” to keep it here.':'No matching guides.'));
 }
 search.oninput=draw;draw();if(only)body.append(btn('Browse student guides',()=>resources(),'alt'))
}
$('library').onclick=()=>resources();$('saved').onclick=()=>resources(true);
$('about').onclick=$('status').onclick=()=>{
 popup('How UniCare works');
 for(const t of ['This English-language student prototype offers preliminary guidance. It cannot diagnose, provide therapy or contact emergency services.',
 'Safety rules run first. KDU information comes from separate public source cards. For general questions, an ontology links concerns to guides. Local MiniLM ranks passages, then Gemma 3 (1B) uses selected evidence via Ollama.',
 'Open the explanation below a reply to check the passages. If the models are unavailable, offline mode can show a matching guide. Rules and AI can make mistakes.',
 'Use fictional details only. Chats stay in this tab until refresh, account changes or clearing. Only the previous topic may be reused for short follow-ups. Profiles are optional. External links open online.'])body.append(el('p','',t));
 body.append(btn('Browse guides',()=>resources(),'alt'))
};
$('urgent').onclick=async()=>{
 popup('Urgent help');
 body.append(el('p','','If you are in immediate danger, contact local emergency services now. This app cannot call for you.'));
 try{const r=await api('urgent');if($('title').textContent!=='Urgent help')return;
 body.replaceChildren(el('p','',r.text),el('b','','This app cannot contact anyone for you.'));for(const l of r.links)body.append(link(l.name,l.url))}catch{}
};
$('rest').onclick=()=>{
 popup('A one-minute pause');
 body.append(el('p','','Follow the circle if it feels comfortable. Breathe naturally and stop whenever you like.'));
 const ball=el('div','orbit','Ready'),time=el('p','center','60 seconds left');let elapsed=0,started=0,playing=false;
 const toggle=btn('Start',()=>{if(playing){tick();playing=false;clearInterval(timer);toggle.textContent='Resume';return}
 if(elapsed>=60)elapsed=0;playing=true;started=performance.now()-elapsed*1000;toggle.textContent='Pause';timer=setInterval(tick,80);tick()},'solid');
 function tick(){
 elapsed=(performance.now()-started)/1000;const phase=elapsed%10;
 ball.textContent=phase<4?'Breathe in':'Breathe out';
 const amp=.5-.5*Math.cos(Math.PI*(phase<4?phase/4:(10-phase)/6));
 ball.style.transform='scale('+(quiet||reduced.matches?1:1+amp*.3)+')';
 time.textContent=Math.max(0,60-Math.floor(elapsed))+' seconds left';
 if(elapsed>=60){clearInterval(timer);playing=false;ball.textContent='All done';toggle.textContent='Start again'}
 }
 body.append(ball,time,toggle)
};
const topics=[
 ['Study planning','calendar','I have a report due and an exam in the same week. How can I plan my time?'],
 ['Exam stress','sun','I feel nervous before an exam. How can I prepare and stay calm on the day?'],
 ['Campus life','group','I am new to university. How can I make friends in my first semester?'],
 ['Find support','heart','I want to speak to a counsellor. How can I find counselling at university?']
];
topics.forEach(([title,i,text],idx)=>{
 const card=btn(title,()=>ask(text),'topic c'+idx),box=el('span','row'),badge=el('span','badge');
 badge.append(icon(i));box.append(badge,icon('arrow'));card.prepend(box);$('cards').append(card)
});
function recent(){
 const r=$('recents');r.replaceChildren();$('clear').hidden=!chats.length;
 if(!chats.length)r.append(el('p','','Your chats appear here until you refresh this tab.'));
 for(const c of chats)r.append(btn('Chat '+c.id,()=>openChat(c),active===c?'current':'','chat'))
}
function openChat(chat){
 rail(false);active=chat;thread.replaceChildren();
 $('view').classList.toggle('active',!!chat);
 thread.hidden=!chat;$('intro').hidden=$('cards').hidden=!!chat;
 q.value='';q.oninput();if(chat){thread.append(...chat.items);thread.scrollTop=thread.scrollHeight}
 recent()
}
$('new').onclick=()=>{openChat(null);q.focus()};
$('clear').onclick=()=>{chats=[];openChat(null)};
q.oninput=()=>{$('count').textContent=q.value.length+' / 600'};
q.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('composer').requestSubmit()}};
$('composer').onsubmit=e=>{e.preventDefault();if(q.value.trim())ask(q.value.trim())};
function reply(r){
 const a=el('article','response '+r.status),heading=el('div','row');
 heading.append(el('b','','UniCare AI'),el('span','tag',r.label));a.append(heading,el('p','answer',r.text));
 if(r.paths.length&&r.referrals.length)a.append(el('p','','Suggested support · '+r.referrals.join(', ')+' (general category)'));
 for(const l of r.links)a.append(link(l.name,l.url));
 if(r.status==='clarify')topics.forEach(([name,,text])=>a.append(btn(name,()=>ask(text),'alt')));
 const d=el('details'),info=el('div','details');d.append(el('summary','','How this answer was made'),info);
 let method=r.mode+' · '+(r.model?'Local Ollama / Gemma 3 (1B) called':'No generated answer');
 if(r.model||r.status==='guide')method+=' · Displayed: '+(r.status==='generated'||r.status==='guide'?r.presentation:'Fallback');
 info.append(el('p','',method));if(r.replacement_reason)info.append(el('p','','Display check: '+r.replacement_reason));if(r.used)info.append(el('p','','Previous topic: '+r.used));
 for(const path of r.paths)info.append(el('p','',path));
 for(const p of r.passages)info.append(el('strong','',p.id+(p.score==null?'':' · cosine similarity '+p.score.toFixed(4))),el('p','',p.text));
 a.append(d);return a
}
async function ask(question){
 if(busy){popup('One moment');body.append(el('p','','Please wait for the current local answer, then send your question again.'));return}
 if(!active){const c={id:++serial,items:[],topic:''};chats.unshift(c);chats=chats.slice(0,6);openChat(c)}
 const chat=active;busy=true;
 const send=$('composer').querySelector('button');send.disabled=true;q.value='';q.oninput();
 const message=el('p','user','Checking your question…'),pending=el('p','','Looking for guidance…');
 chat.items.push(message,pending);thread.append(message,pending);thread.scrollTop=thread.scrollHeight;
 try{
 const r=await api('ask',{question,topic:chat.topic});
 message.textContent=r.hide?'Personal details hidden':question;chat.topic=r.topic;
 const a=reply(r);pending.replaceWith(a);chat.items[chat.items.length-1]=a;
 if(chat===active)message.scrollIntoView({block:'start'});
 }catch(e){message.textContent='Message unavailable';pending.textContent='Could not reach the local app. Check the terminal and try again.'}
 finally{send.disabled=false;busy=false;check()}
}
async function check(){
 let state='Unavailable';try{state=(await api('health')).state}catch{}
 const ready=state==='Models available';$('state').textContent=ready?'Local AI ready':'Guide mode';$('status').title=state;
 $('status').classList.toggle('ready',ready)
}
// The painting stays still. Separate paths animate birds, glints and drifting light.
const canvas=$('land'),ctx=canvas.getContext('2d');
let frame=0,last=0,clock=0;
function animate(t){
 if(t-last>=40){
 clock+=Math.min(.08,(t-last)/1000);last=t;
 const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(1.5,devicePixelRatio);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
 const a=clock;
 for(let j=0;j<46;j++){
  const x=(.5+.48*Math.sin(731*j+.04*a))*w,y=h*(.39+.61*((j*.317-a*.016+10000)%1));
  ctx.beginPath();ctx.fillStyle='rgba(255,242,161,'+(.47+.37*Math.sin(j+a*1.7))+')';ctx.arc(x,y,1+j%3*.53,0,Math.PI*2);ctx.fill()
 }
 const scale=Math.max(w/1536,h/1024);
 for(let j=0;j<24;j++){
  const x=w*.5+scale*(375+Math.sin(j*98)*70+Math.sin(a*.54+j)*12),y=h*.5+scale*(154+j*8.1+Math.sin(j+a)*2);
  ctx.fillStyle='rgba(255,249,202,'+(.33+.29*Math.sin(j+a*1.4))+')';ctx.fillRect(x,y,scale*(15+12*Math.sin(a+j)),1.5)
 }
 for(let j=0;j<5;j++){
  const x=((a*.017+.76)%1)*1.35*w-.18*w-j*17,y=h*(w<590?.118:.175)+Math.sin(a*.41+j*.37)*10+(j%2?9:-8)+j*3;
  const s=(w<590?.56:1)*(1-j*.072),flap=(3+4*Math.sin(a*3.2+j))*s;
  ctx.beginPath();ctx.moveTo(x-s*8,y-flap);ctx.quadraticCurveTo(x-3*s,y-4*s,x,y);ctx.quadraticCurveTo(x+4*s,y-5*s,x+8*s,y-flap);
  ctx.strokeStyle='#3f534bd9';ctx.lineWidth=1.6*s;ctx.stroke()
 }
 }
 frame=requestAnimationFrame(animate)
}
function motion(){
 cancelAnimationFrame(frame);const off=quiet||reduced.matches;
 const b=$('motion');b.replaceChildren(icon(off?'play':'pause'));b.title=reduced.matches?'Motion reduced by device setting':off?'Play animation':'Pause animation';b.setAttribute('aria-label',b.title);
 if(off)ctx.clearRect(0,0,canvas.width,canvas.height);else frame=requestAnimationFrame(animate)
}
$('motion').onclick=async()=>{
 if(reduced.matches){popup('Reduced motion');body.append(el('p','','Motion is paused by your device accessibility settings.'));return}
 quiet=!quiet;motion();if(user)try{await account('update',{avatar:user.avatar,quiet})}catch(e){popup('Session expired');body.append(el('p','',e.message))}
};
reduced.onchange=motion;
async function start(){
 recent();profileButton();check();
 try{guides=await api('resources');await account('read');quiet=!!user?.quiet}catch(e){$('state').textContent='Check server'}
 motion()
}
start();
