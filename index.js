const $=id=>document.getElementById(id), dlg=$('dlg'), view=$('view');
const tg=window.Telegram?.WebApp, inTg=!!tg&&tg.platform!=='unknown';
if(inTg){tg.ready();tg.expand();}

/* SVG shakllar (tashqi rasm ishlatilmaydi) */
const svg=(body,label)=>`<svg width="48" height="48" viewBox="0 0 48 48" role="img" aria-label="${label}">${body}</svg>`;
const circle=svg('<circle cx="24" cy="24" r="19" fill="#ff6b81"/>','qizil doira');
const square=svg('<rect x="7" y="7" width="34" height="34" rx="4" fill="#5ab8ff"/>','ko‘k kvadrat');
const tri=svg('<path d="M24 6 44 42H4Z" fill="#ffc857"/>','sariq uchburchak');
const arrow=(deg,name)=>svg(`<path transform="rotate(${deg} 24 24)" d="M24 5 40 23H30v20H18V23H8Z" fill="#4ee0a6"/>`,name);
const box=t=>`<span class="glass">${t}</span>`;

/* Savollar osondan qiyinga. a = to‘g‘ri javob indeksi. Har yosh guruhi ketma-ket 3 tasini oladi. */
const Q=[
 {q:'Keyingi shakl qaysi?',art:circle+square+circle+square+box('?'),o:[square,circle,tri],a:1,why:'Shakllar navbatlashadi: doira, kvadrat. Kvadratdan keyin doira keladi.'},
 {q:'Keyingi strelka qayoqqa qaraydi?',art:arrow(0,'tepaga')+arrow(90,'o‘ngga')+arrow(180,'pastga')+box('?'),o:[arrow(90,'o‘ngga'),arrow(0,'tepaga'),arrow(270,'chapga'),arrow(180,'pastga')],a:2,why:'Strelka har safar soat mili bo‘ylab chorak aylanadi. Pastdan keyin chap.'},
 {q:'Savol belgisi o‘rniga qaysi son keladi?',art:[2,4,8,16,'?'].map(box).join(''),o:['18','24','32','20'],a:2,why:'Har bir son oldingisidan 2 baravar katta: 16 × 2 = 32.'},
 {q:'Ali Validan baland, Vali Sanjardan baland. Eng past bo‘yli kim?',art:'',o:['Ali','Vali','Sanjar','Aniqlab bo‘lmaydi'],a:2,why:'Ali > Vali > Sanjar. Demak, eng pasti Sanjar.'},
 {q:'Uchta qutidagi yorliqlarning HAMMASI noto‘g‘ri. Bitta meva olib, hammasini aniqlash uchun qaysi qutini ochasiz?',art:['Olma','Nok','Aralash'].map(box).join(''),o:['“Olma”','“Nok”','“Aralash”','Farqi yo‘q'],a:2,why:'“Aralash” yozilgan qutida faqat bitta tur meva bor. Uni bilsangiz, qolgan ikki yorliqni ham to‘g‘rilaysiz.'},
 {q:'Do‘kon narxni 20% oshirib, keyin 20% tushirdi. Yakuniy narx qanday?',art:box('+20%')+box('−20%'),o:['O‘zgarmadi','4% arzon','4% qimmat','20% arzon'],a:1,why:'100 → 120 → 96. Ikkinchi foiz kattaroq summadan olinadi.'}
];
const AGES=['5–7 yosh','8–11 yosh','12–16 yosh','17+'];
let age,list,i,score,t0,timer;
const secs=()=>Math.floor((Date.now()-t0)/1000);
const clock=s=>`${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;
const open=()=>{if(!dlg.open)dlg.showModal();};
dlg.addEventListener('close',()=>clearInterval(timer));

function start(){
  clearInterval(timer);open();
  view.innerHTML=`<h2>Yoshingizni tanlang</h2><div class="opts">${AGES.map((a,n)=>`<button onclick="play(${n})">${a}</button>`).join('')}</div>`;
}
function play(n){
  clearInterval(timer);open();
  age=n;list=Q.slice(n,n+3);i=score=0;t0=Date.now();
  timer=setInterval(()=>{const el=$('time');if(el)el.textContent=clock(secs());},500);
  show();
}
function show(){
  const c=list[i];
  view.innerHTML=`<div class="top"><span>Savol ${i+1}/${list.length}</span><b id="time">${clock(secs())}</b></div>
  <div class="bar"><i style="width:${i/list.length*100}%"></i></div>
  <h3>${c.q}</h3><div class="art">${c.art}</div>
  <div class="opts">${c.o.map((o,n)=>`<button onclick="answer(${n})">${o}</button>`).join('')}</div>
  <div id="fb" aria-live="polite"></div>`;
}
function answer(n){
  const c=list[i], b=view.querySelectorAll('.opts button');
  b.forEach(x=>x.disabled=true);
  b[c.a].classList.add('ok');
  if(n===c.a)score++;else b[n].classList.add('no');
  tg?.HapticFeedback?.notificationOccurred(n===c.a?'success':'error');
  const last=i===list.length-1;
  if(last)clearInterval(timer);
  $('fb').innerHTML=`<div class="why"><b>${n===c.a?'To‘g‘ri!':'Bu safar emas.'} Nega shunday?</b><p>${c.why}</p></div>
  <button class="main" onclick="${last?'finish()':'i++;show()'}">${last?'Natijani ko‘rish':'Keyingi savol'}</button>`;
}
let total;
function finish(){
  total=secs();
  view.innerHTML=`<h2>Natija: ${score}/${list.length}</h2>
  <p>Guruh: ${AGES[age]}. Vaqt: ${clock(total)}.</p>
  <p>${score===list.length?'Ajoyib! Barcha javoblar to‘g‘ri.':score>1?'Yaxshi natija. Yana bir mashq qiling.':'Izohlarni eslab, qayta urinib ko‘ring.'}</p>
  <div class="row"><button class="main" onclick="send()">Botga natija yuborish / Sertifikat olish</button><button onclick="start()">Qayta ishlash</button></div>
  <p id="msg" aria-live="polite"></p>`;
}
function send(){
  const data=JSON.stringify({age:AGES[age],score,total:list.length,seconds:total});
  const u=tg?.initDataUnsafe;
  /* sendData faqat bot klaviaturasi tugmasidan ochilganda ishlaydi va ilovani yopadi */
  if(inTg&&!u?.user&&!u?.query_id){try{tg.sendData(data);return;}catch(e){}}
  cert(u?.user?.first_name,`${score}/${list.length}`,'Demo rejim: natija botga yuborilmadi.');
}
function cert(name,result,note){
  view.innerHTML=`<div class="cert"><p>Mindset sertifikati</p><strong id="nm"></strong><p>${AGES[age]} mantiq testini yakunladi</p><h2>${result}</h2><p>${new Date().toLocaleDateString('ru-RU')}</p></div><p>${note}</p>`;
  $('nm').textContent=name||'Ishtirokchi';
}
function sample(){open();clearInterval(timer);age=1;cert('Aziza Karimova','3/3','Bu namuna. O‘z sertifikatingiz uchun testdan o‘ting.');}

/* Fon: tugunlar tarmog‘i va suzuvchi belgilar */
const cv=$('bg'),x=cv.getContext('2d'),still=matchMedia('(prefers-reduced-motion: reduce)').matches;
let W,H,P,mx=-999,my=-999;
function size(){
  const d=Math.min(devicePixelRatio||1,2);W=innerWidth;H=innerHeight;cv.width=W*d;cv.height=H*d;x.setTransform(d,0,0,d,0,0);
  P=Array.from({length:Math.min(70,W*H/16000|0)},(_,n)=>({x:Math.random()*W,y:Math.random()*H,u:(Math.random()-.5)*.3,v:(Math.random()-.5)*.3,g:n%6?'':'∑π√∞≠∧→?'[n/6%8|0]}));
  draw();
}
function draw(){
  x.clearRect(0,0,W,H);x.font='22px system-ui';
  P.forEach((p,n)=>{
    if(!still){
      p.x=(p.x+p.u+W)%W;p.y=(p.y+p.v+H)%H;
      const dx=p.x-mx,dy=p.y-my,r=Math.hypot(dx,dy);
      if(r<120&&r){p.x+=dx/r*.8;p.y+=dy/r*.8;}
    }
    x.fillStyle='rgba(170,180,255,.4)';
    if(p.g)x.fillText(p.g,p.x,p.y);else{x.beginPath();x.arc(p.x,p.y,2,0,7);x.fill();}
    for(const q of P.slice(n+1)){
      const r=Math.hypot(p.x-q.x,p.y-q.y);
      if(r<110){x.strokeStyle=`rgba(150,160,255,${(1-r/110)*.22})`;x.beginPath();x.moveTo(p.x,p.y);x.lineTo(q.x,q.y);x.stroke();}
    }
  });
}
addEventListener('pointermove',e=>{mx=e.clientX;my=e.clientY;});
addEventListener('resize',size);
size();
if(!still)(function loop(){draw();requestAnimationFrame(loop);})();