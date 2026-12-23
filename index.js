const $=id=>document.getElementById(id), dlg=$('dlg'), view=$('view');
const tg=window.Telegram?.WebApp, inTg=!!tg&&tg.platform!=='unknown';
const API_URL = "https://telegram-bot-kbc3.onrender.com"; // Render'dagi bot manzili

async function sendResultToBot({ name, level, topic, score, total }) {
  if (!tg || !tg.initData) {
    console.warn("Telegram ichida ochilmagan, natija yuborilmadi");
    return false;
  }
  try {
    const res = await fetch(`${API_URL}/api/result`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ initData: tg.initData, name, level, topic, score, total }),
    });
    return res.ok;
  } catch (err) {
    console.error("Natija yuborishda xato:", err);
    return false;
  }
}
if(inTg){tg.ready();tg.expand();}

/* ===== Tillar: har matn [uz, ru, en] ===== */
let L=0;
const T=a=>a[L], w=s=>s.split(' ');
const UI={
 h:['Zehningizni qadam-baqadam charxlang','Развивайте ум шаг за шагом','Sharpen your mind step by step'],
 pick:['Yoshingizni va o‘yinni tanlang','Выберите возраст и игру','Choose your age and a game'],
 yrs:['yosh','лет','years'], q:['Savol','Вопрос','Question'],
 yes:['To‘g‘ri!','Верно!','Correct!'], no:['Bu safar emas.','Пока неверно.','Not this time.'],
 next:['Keyingi','Дальше','Next'], res:['Natija','Результат','Result'],
 ready:['Eslab qoldim','Я запомнил','I memorised it'], start:['Boshlash','Начать','Start'],
 how:['Qanday eslab qolinadi?','Как запомнить?','How to remember?'],
 same:['Bir xil!','Совпало!','Match!']
};

/* ===== Takrorlanadigan tasodif: til almashsa ham savol o‘zgarmaydi ===== */
let seed=1;
const rnd=n=>(seed=seed*48271%2147483647)%n;
const mix=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=rnd(i+1);[a[i],a[j]]=[a[j],a[i]];}return a;};
const pick=(a,n)=>mix(a).slice(0,n);
/* Variantli savol: to‘g‘ri javob + chalg‘ituvchilar */
const ch=(q,art,ans,wrong,why='',more={})=>{const o=mix([...new Set([ans,...wrong])].slice(0,4));return{q,art,o,a:o.indexOf(ans),why,...more};};
const num=(q,art,n,why,more)=>ch(q,art,n,mix([n+1,n-1,n+2,n+3,n-2].filter(v=>v>0)),why,more);
const big=s=>`<p class="big">${s}</p>`;
const grid=(cells,cols,cls='')=>`<div class="cells ${cls}" style="grid-template-columns:repeat(${cols},44px)">${cells}</div>`;
const Qn=['So‘roq belgisi o‘rnida nima?','Что вместо знака вопроса?','What replaces the question mark?'];

/* ===== Ma’lumotlar ===== */
const CATS=['🍎🍌🍇🍓🍉','🐶🐱🐘🦁🐰','🚗🚌🚲✈🚂','👕👖🧦🧢🧥','🥕🥒🍅🥔🧅','⚽🏀🎾🏐🏓'].map(s=>[...s]);
const ALL=CATS.flat();
const PAIRS=w('🧤,✋ 🧦,🦶 🔑,🔒 🐝,🍯 🐄,🥛 🐔,🥚 ✏,📓 🪥,🦷 🎣,🐟 🌧,☂').map(p=>p.split(','));
const CHAINS=['🌰🌱🌳🍎','🥚🐣🐥🐔','👶🧒🧑👴','🌾🌬🍞🥪','🌅🌞🌇🌙','☁🌧🌱🌷'].map(s=>[...s]);
const WORDS=[w('fil soyabon tarvuz soat kema olma kitob mushuk gilam qalam archa baliq tarvaqaylagan toshbaqa raketa qovun eshik kalit lola bulut'),
 w('слон зонт арбуз часы корабль яблоко книга кот ковёр ручка ёлка рыба лампа черепаха ракета дыня дверь ключ тюльпан облако'),
 w('elephant umbrella melon clock ship apple book cat carpet pencil tree fish lamp turtle rocket lemon door key tulip cloud')];
const PLACES=[w('Eshik Stol Karavot Deraza Oshxona Javon Zina Bog‘'),w('Дверь Стол Кровать Окно Кухня Шкаф Лестница Сад'),w('Door Table Bed Window Kitchen Shelf Stairs Garden')];
const NAMES=[w('Aziz Bek Dilda Lola Sardor Nodira'),w('Азиз Бек Дильда Лола Сардор Нодира'),w('Aziz Bek Dilda Lola Sardor Nodira')];
const PETS=[w('mushuk it baliq'),w('кошка собака рыбка'),w('cat dog fish')];
const CODE=[w('BOLA NON GUL TOG KITOB DARS QALAM OLMA BALIQ DOST VATAN BILIM AQL MEHNAT KUN TUN OY YIL DARAXT BOG'),
 w('МИР ДОМ КОТ ЛЕС САД СОН НОС РОТ МАК ДУБ КИТ ЛУК СЫР МЯЧ ЛЕВ ВОЛК РЕКА ГОРА ЛУНА ЗИМА'),
 w('BOOK TREE STAR MOON FISH BIRD MILK SNOW RAIN WIND LAMP DOOR BLUE GOLD KING SHIP FARM ROAD LEAF CAKE')];
const ABC=['ABCDEFGHIJKLMNOPQRSTUVWXYZ','АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ','ABCDEFGHIJKLMNOPQRSTUVWXYZ'];

/* ===== Rasmlar: nechta rasm qo‘shsangiz, shu sonni yozing (har biri 10 tagacha) ===== */
const PHOTOS={m:10,f:10};
const ZOOM=2.6; /* yuzga yaqinlashtirish: 1 = rasm to‘liq */
const FNAMES={
 m:[w('Aziz Bek Sardor Jasur Timur Otabek Rustam Anvar Farrux Davron'),w('Азиз Бек Сардор Жасур Тимур Отабек Рустам Анвар Фаррух Даврон')],
 f:[w('Dilda Lola Nodira Malika Sevara Kamola Zarina Madina Nigora Shahlo'),w('Дильда Лола Нодира Малика Севара Камола Зарина Мадина Нигора Шахло')]
};

/* ===== O‘yinlar: [yosh, nom, yasovchi(k = 0..19), savollar soni, yo‘riqnoma] ===== */
const G=[
[0,['Naqsh','Узор','Pattern'],k=>{const s=pick(ALL,3),p=['ab','aab','abb','abc'][k%4],f=i=>s['abc'.indexOf(p[i%p.length])],n=5+k%3;
 return ch(T(Qn),big([...Array(n)].map((_,i)=>f(i)).join('')+'❓'),f(n),[...s,...pick(ALL,3)]);}],
[0,['Ortiqchasini top','Найди лишнее','Odd one out'],k=>{const c=k%6,other=CATS[(c+1+rnd(5))%6][rnd(5)];
 return ch(T(['Qaysi biri ortiqcha?','Что лишнее?','Which one does not belong?']),'',other,pick(CATS[c],3));}],
[0,['Nima yo‘qoldi? (Rasmlarni eslab qoling!!!)','Что пропало? (Запомните картинки!!!)','What is missing? (Remember the pictures!!!)'],k=>{const s=pick(ALL,4+(k/7|0)),gone=s[0];
 return ch(T(['Qaysi rasm yo‘qoldi?','Какая картинка пропала?','Which picture disappeared?']),big(mix(s.slice(1)).join(' ')),gone,pick(ALL.filter(e=>!s.includes(e)),3),'',{show:big(mix(s).join(' '))});}],
[0,['Son–harf kodi','Буквенный код чисел','Number–letter code'],k=>{const key=[...(L===1?'НТДМКРШСВЛ':'STNMRLJKVP')],s=String(100+rnd(900))+(k>9?rnd(10):'');
 return ch(T(['Bu harflar qaysi son?','Какое это число?','Which number do these letters stand for?']),`<p>${key.map((c,i)=>i+'='+c).join(' · ')}</p>`+big([...s].map(d=>key[d]).join(' ')),s,[[...s].reverse().join(''),String(+s+1),String(+s+10),String(+s-1)],s);},20,
 ['Har raqamga bitta harf biriktiring. Harflarga unli qo‘shib so‘z yasang, shunda sanani son o‘rniga so‘z sifatida eslaysiz.','Закрепите за каждой цифрой букву. Добавляя гласные, составляйте слова и запоминайте дату как слово.','Give each digit a letter. Add vowels to make words, so you remember a date as a word.']],
 [0,['Juftini top','Найди пару','Find the pair'],k=>{const p=PAIRS[k%10],d=k<10?0:1;
 return ch(T(['Jufti qaysi?','Найди пару','Which one goes with it?']),big(p[d]),p[1-d],pick(PAIRS.filter(x=>x!==p),3).map(x=>x[1-d]));}],
[0,['Tartib bilan joylashtir','Расставь по порядку','Put in order'],k=>{const s=k<6?CHAINS[k]:pick([1,2,3,4,5,6,7,8,9,10,11,12,13,14,15],3+(k>12)).sort((a,b)=>a-b);
 return{q:T(['Tartib bilan bosing (boshidan yoki kichigidan)','Нажимайте по порядку (с начала или с меньшего)','Tap in order (first or smallest first)']),art:'',seq:s,o:mix(s),why:s.join(' → ')};}],
[0,['Sehrli tarozi','Волшебные весы','Magic scales'],k=>{const[x,y,z]=['🍉🍐🍎','🍍🍌🍓','🍈🍊🍒','🥥🍋🍇'].map(f=>f.match(/./gu))[k%4],[a,b]=[[2,2],[2,3],[3,2],[2,4],[3,3]][k/4|0],n=a*b;
 return ch(`${x} = ?`,big(`${x} = ${y.repeat(a)}<br>${y} = ${z.repeat(b)}`),z.repeat(n),pick([n-2,n-1,n+1,n+2].filter(v=>v>0),3).map(v=>z.repeat(v)),Array(a).fill(z.repeat(b)).join(' + '));}],
[0,['Kichik sudoku','Мини-судоку','Mini sudoku'],k=>{const s=pick(['🔴','🟦','⭐','💚'],4),g=[0,1,2,3,2,3,0,1,1,0,3,2,3,2,1,0],t=rnd(16);
 const free=mix([...g.keys()].filter(i=>i%4!==t%4)).slice(0,2+k);
 return ch(T(['Har qator va ustunda shakllar takrorlanmaydi. ❓ o‘rnida nima?','В строках и столбцах фигуры не повторяются. Что вместо ❓?','No shape repeats in a row or column. What is ❓?']),grid(g.map((v,i)=>`<i>${i===t?'❓':free.includes(i)?'':s[v]}</i>`).join(''),4,'sq'),s[g[t]],s);},10],
[0,['Labirint','Лабиринт','Maze'],k=>{const n=4+(k/3|0),walls=[...Array(n*n)].map(()=>[1,1,1,1]),seen=new Set([0]),st=[0];
 while(st.length){const c=st.at(-1),x=c%n,y=c/n|0,nb=[[0,x,y-1],[1,x+1,y],[2,x,y+1],[3,x-1,y]].filter(([,a,b])=>a>=0&&b>=0&&a<n&&b<n&&!seen.has(b*n+a));
  if(!nb.length){st.pop();continue;}const[d,a,b]=nb[rnd(nb.length)],m=b*n+a;walls[c][d]=0;walls[m][(d+2)%4]=0;seen.add(m);st.push(m);}
 return{q:T(['Quyonni sabzigacha olib boring','Доведи зайца до морковки','Lead the rabbit to the carrot']),art:'',maze:{n,walls},why:''};},10],

[1,['Sonli naqsh','Числовой узор','Number pattern'],k=>{const s=1+k%5,d=2+(k/5|0),a=[s];for(let i=0;i<4;i++)a.push(a[i]+d+i*(1+k%2));
 return num(T(Qn),big(a.slice(0,4).join(', ')+', ❓'),a[4],`+${a.slice(1).map((v,i)=>v-a[i]).join(', +')}`);}],
[1,['Shakl tenglamasi','Уравнения с фигурами','Shape equations'],k=>{const x=3+k,y=1+rnd(9);
 return num('● = ?',big(`▲ + ▲ = ${2*x}<br>▲ + ● = ${x+y}`),y,`▲ = ${x}, ● = ${x+y} − ${x} = ${y}`);}],
[1,['Detektiv','Детектив','Detective'],k=>{const[a,b,c]=pick(NAMES[L],3),p=PETS[L],f=2,i=k%2,dog=1,cat=0;
 const q=[`${a}, ${b}, ${c}: ${p.join(', ')}. ${a}ning hayvoni suvda yashaydi. ${b}da it yo‘q. It kimda?`,`${a}, ${b}, ${c}: ${p.join(', ')}. Питомец (${a}) живёт в воде. У ${b} нет собаки. У кого собака?`,`${a}, ${b}, ${c} own a ${p.join(', a ')}. ${a}'s pet lives in water. ${b} has no dog. Who has the dog?`];
 const q2=[`${a}, ${b}, ${c}: ${p.join(', ')}. ${a}ning hayvoni miyovlaydi. ${b}ning hayvoni suvda yashamaydi. Baliq kimda?`,`${a}, ${b}, ${c}: ${p.join(', ')}. Питомец (${a}) мяукает. Питомец (${b}) не живёт в воде. У кого рыбка?`,`${a}, ${b}, ${c} own a ${p.join(', a ')}. ${a}'s pet meows. ${b}'s pet does not live in water. Who has the fish?`];
 return ch(T(i?q2:q),'',c,[a,b],i?`${a}: ${p[cat]}, ${b}: ${p[dog]}, ${c}: ${p[f]}`:`${a}: ${p[f]}, ${b}: ${p[cat]}, ${c}: ${p[dog]}`);}],
[1,['Hikoya zanjiri','Цепочка-история','Story chain'],k=>{const s=pick(WORDS[L],4+(k/7|0));
 return{q:T(['So‘zlarni tartib bilan tanlang','Выберите слова по порядку','Pick the words in order']),art:'',show:big(s.join(' · ')),seq:s,o:mix(s),why:s.join(' → ')};},20,
 ['So‘zlarni bitta kulgili hikoyaga bog‘lang. Har so‘z keyingisi bilan biror ish qilsin va buni ko‘z oldingizga keltiring: fil soyabon tutib tarvuz yeyapti. Sizga eslab qolish uchun 10 soniya beriladi.','Свяжите слова в смешную историю. Каждое слово что-то делает со следующим, представьте это: слон под зонтом ест арбуз. На запоминание вам даётся 10 секунд.','Link the words into a funny story. Each word does something to the next, and picture it: an elephant under an umbrella eats a melon. You get 10 seconds to memorise.']],
[1,['Guruhlab eslash','Запоминание группами','Chunking'],k=>{const g=[...Array(3+(k/10|0))].map(()=>10+rnd(90)),s=g.join('');
 const bad=[1,2,3].map(i=>{const c=[...s];const j=(i*2)%s.length;c[j]=(+c[j]+i)%10;return c.join('');});
 return ch(T(['Qaysi son ko‘rsatildi?','Какое число было показано?','Which number was shown?']),'',s,bad,g.join(' | '),{show:big(s)});},20,
 ['Uzun sonni 2 xonali bo‘laklarga ajrating va har bo‘lakni bitta son deb o‘qing: 49 16 25. Tanish qonuniyat izlang (yil, yosh, kvadratlar).','Разбейте длинное число на пары и читайте каждую как одно число: 49 16 25. Ищите знакомое: год, возраст, квадраты.','Split the long number into pairs and read each as one number: 49 16 25. Look for something familiar: a year, an age, squares.']],
[1,['Yuz va ism','Лицо и имя','Faces and names'],k=>{
 const t=k%2?'f':'m',size=i=>i<7?4:i<14?5:6;
 const keep=seed;seed=777;const queue=mix([...Array(PHOTOS[t]).keys()]);seed=keep;
 let from=0;for(let i=k%2;i<k;i+=2)from+=size(i);
 const n=size(k);
 const who=mix([...Array(n)].map((_,j)=>queue[(from+j)%queue.length])).map(j=>({name:FNAMES[t][L===1?1:0][j],
  img:`<span style="display:inline-block;width:140px;height:140px;overflow:hidden;border-radius:16px;vertical-align:middle"><img src="faces/${t}${j+1}.png" alt="" style="width:100%;height:100%;object-fit:cover;object-position:top;transform:scale(${ZOOM});transform-origin:50% 0"></span>`}));
 const rows=who.map(p=>`<span style="display:inline-block;margin:6px;font-size:1rem;letter-spacing:0">${p.img}<br>${p.name}</span>`).join('');
 return{q:T(['Har bir rasmga ismini tanlang','Подберите имя к каждому лицу','Choose a name for each face']),art:'',match:mix(who),names:mix(who.map(p=>p.name)),show:big(rows),why:rows};},20,
 ['Yuzdagi bitta belgini toping (soqol, soch, yosh). Ismni ovozsiz 2 marta takrorlang va shu belgiga kulgili rasm bilan bog‘lang.','Найдите примету (борода, волосы, возраст). Дважды повторите имя про себя и свяжите с приметой смешным образом.','Find one feature (beard, hair, age). Repeat the name silently twice and tie it to the feature with a funny picture.']],

[2,['Ketma-ketlik','Последовательность','Sequences'],k=>{const a=1+k%3,b=1+(k/3|0),f=n=>a*n*n+b*n;
 return num(T(Qn),big([1,2,3,4,5].map(f).join(', ')+', ❓'),f(6),`${a}n² + ${b}n, n = 6`);}],
[2,['Rostgo‘y va yolg‘onchi','Рыцари и лжецы','Knights and liars'],k=>{
 const S=[[(m,o)=>!m&&!o,['Ikkalamiz ham yolg‘onchimiz','Мы оба лжецы','We are both liars']],[(m,o)=>!m||!o,['Kamida bittamiz yolg‘onchi','Хотя бы один из нас лжец','At least one of us is a liar']],[(m,o)=>m===o,['Biz bir xilmiz','Мы одного типа','We are the same type']],[(m,o)=>m!==o,['Biz har xilmiz','Мы разных типов','We are different types']],[(m,o)=>!!o,['Sherigim rostgo‘y','Мой друг рыцарь','My partner is a knight']],[(m,o)=>!o,['Sherigim yolg‘onchi','Мой друг лжец','My partner is a liar']],[(m,o)=>m&&o,['Ikkalamiz ham rostgo‘ymiz','Мы оба рыцари','We are both knights']]];
 const W=[[1,1],[1,0],[0,1],[0,0]],list=[];
 S.forEach(s=>S.forEach(t=>{const ok=W.filter(([x,y])=>!!s[0](x,y)===!!x&&!!t[0](y,x)===!!y);if(ok.length===1)list.push([s,t,ok[0]]);}));
 const[s,t,r]=list[k%list.length],n=v=>T(v?['rostgo‘y','рыцарь','knight']:['yolg‘onchi','лжец','liar']),o=([x,y])=>`A: ${n(x)}, B: ${n(y)}`;
 return ch(T(['Rostgo‘y doim rost, yolg‘onchi doim yolg‘on aytadi. Kim kim?','Рыцарь всегда говорит правду, лжец всегда лжёт. Кто есть кто?','Knights always tell the truth, liars always lie. Who is who?']),`<p>A: “${T(s[1])}”<br>B: “${T(t[1])}”</p>`,o(r),W.map(o));}],
[2,['Tarozi','Взвешивания','Weighing'],k=>{const n=[3,4,5,6,8,9,10,12,15,18,24,27,30,40,60,81,90,100,200,243][k];let m=0,p=1;while(p<n){p*=3;m++;}
 return num(T([`${n} ta shardan bittasi og‘irroq. Pallali tarozida uni eng kamida nechta tortishda aniq topish mumkin?`,`Из ${n} шаров один тяжелее. Сколько взвешиваний на чашечных весах гарантированно хватит (минимум)?`,`One of ${n} balls is heavier. What is the fewest balance weighings that always finds it?`]),'',m,`3^${m} = ${p} ≥ ${n}`);}],
[2,['Shifrni och','Разгадай шифр','Crack the cipher'],k=>{const word=CODE[L][k],s=1+k%3,A=ABC[L],c=[...word].map(x=>A[(A.indexOf(x)+s)%A.length]).join('');
 return ch(T([`Har harf alifboda ${s} qadam oldinga surilgan. Asl so‘z?`,`Каждая буква сдвинута на ${s} вперёд. Какое слово?`,`Each letter is shifted ${s} forward. What is the word?`]),big(c),word,pick(CODE[L].filter(x=>x!==word),3),`−${s}`);}],
[2,['Ko‘prik jumbog‘i','Задача о мосте','Bridge puzzle'],k=>{const a=1+k%2,b=a+1+k%3,c=b+2+(k/4|0),d=c+3+k%5,x=a+3*b+d,y=2*a+b+c+d,r=Math.min(x,y);
 return num(T([`4 kishi ko‘prikdan ${a}, ${b}, ${c}, ${d} daqiqada o‘tadi. Chiroq bitta, bir vaqtda 2 kishi yuradi (sekinrog‘i tezligida). Eng kam vaqt?`,`4 человека переходят мост за ${a}, ${b}, ${c}, ${d} мин. Фонарь один, идти могут двое (со скоростью медленного). Минимальное время?`,`4 people cross in ${a}, ${b}, ${c}, ${d} minutes. One torch, two at a time (at the slower pace). Minimum time?`]),'',r,x<=y?`${b}+${a}+${d}+${b}+${b} = ${r}`:`${d}+${a}+${c}+${a}+${b} = ${r}`);}],
[2,['Xotira saroyi','Дворец памяти','Memory palace'],k=>{const n=4+(k/5|0),p=PLACES[L].slice(0,n),s=pick(WORDS[L],n),rows=p.map((x,j)=>`${x}: ${s[j]}`);
 return{q:T(['Har bir joyda nima borligini tanlang','Выберите, что было в каждом месте','Choose what was at each place']),art:'',match:p.map((x,j)=>({img:`${x}:`,name:s[j]})),names:mix(s),show:rows.map(big).join(''),why:rows.join('<br>')};},20,
 ['Uyingizdagi tanish yo‘lni tasavvur qiling va har joyga bitta narsani g‘alati holatda qo‘ying. Eslashda shu yo‘ldan yana yuring.','Представьте знакомый путь по дому и в каждом месте оставьте предмет в странном виде. Вспоминая, пройдите путь снова.','Imagine a familiar route at home and leave one item at each spot in a strange way. To recall, walk the route again.']],
[2,['N-back (2 qadam)','N-back (2 шага)','N-back (2 steps)'],k=>{const s=[];for(let i=0;i<7+(k/5|0);i++)s.push(i>1&&!rnd(3)?s[i-2]:rnd(9));
 return{q:T(['Yonayotgan katak 2 qadam oldingisi bilan bir xil bo‘lsa, tugmani bosing','Нажмите, если клетка совпала с той, что была 2 шага назад','Press if the cell matches the one 2 steps back']),art:'',nback:s,why:''};}]
];

/* ===== Interfeys ===== */
const AGE_LABELS=['5-7','8-11','12+'];
let g,ageGroup,k,score,cur,timers=[],answered;
const stop=()=>{timers.forEach(clearTimeout);timers=[];};
const later=(f,ms)=>timers.push(setTimeout(f,ms));
const total=()=>g[3]||20;
function home(){
 document.documentElement.lang=['uz','ru','en'][L];
 $('lang').innerHTML=['UZ','RU','EN'].map((n,i)=>`<button class="${i===L?'on':''}" onclick="L=${i};home()">${n}</button>`).join('');
 $('app').innerHTML=`<header><span class="badge">Mindset</span><h1>${T(UI.h)}</h1><p>${T(UI.pick)}</p></header>`+
 ['5–7','8–11','12+'].map((age,a)=>`<h2>${age} ${T(UI.yrs)}</h2><div class="grid">${G.map((x,i)=>x[0]===a?`<button class="glass" onclick="open_(${i})">${T(x[1])}<br><span>${x[3]||20} × ${T(UI.q)}</span></button>`:'').join('')}</div>`).join('');
}
function open_(i){
 stop();g=G[i];ageGroup=AGE_LABELS[g[0]]||'-';k=score=0;dlg.showModal();
 if(g[4]){view.innerHTML=`<h2>${T(g[1])}</h2><h3>${T(UI.how)}</h3><div class="why">${T(g[4])}</div><button class="main" onclick="show()">${T(UI.start)}</button>`;}
 else show();
}
function show(){
 stop();answered=false;
 seed=(G.indexOf(g)+1)*7919+k*104729;for(let i=0;i<5;i++)rnd(2);
 cur=g[2](k);cur.done=0;
 const head=`<div class="top"><span>${T(g[1])}</span><b>${k+1}/${total()}</b></div><div class="bar"><i style="width:${k/total()*100}%"></i></div>`;
 if(cur.show){view.innerHTML=head+cur.show+`<button class="main" onclick="${g[4]?'wait()':'ask()'}">${T(UI.ready)}</button>`;return;}
 view.innerHTML=head+'<div id="body"></div>';ask();
}
function wait(){
 view.querySelectorAll('#view>.big,#view>.main').forEach(e=>e.remove());
 view.insertAdjacentHTML('beforeend','<p class="big" id="sec"></p>');count(10);
}
function count(s){
 if(!s)return ask();
 $('sec').textContent='⏳ '+s;later(()=>count(s-1),1000);
}
function ask(){
 if(!$('body')){view.querySelectorAll('#view>.big,#view>.main').forEach(e=>e.remove());view.insertAdjacentHTML('beforeend','<div id="body"></div>');}
 let h=`<h3>${cur.q}</h3>${cur.art}`;
 if(cur.maze){cur.pos=0;h+='<div id="mz"></div><div class="row">'+['⬆','➡','⬇','⬅'].map((c,d)=>`<button onclick="move(${d})">${c}</button>`).join('')+'</div>';}
 else if(cur.nback)h+=grid('<i></i>'.repeat(9),3,'sq')+`<div class="row"><button id="go" onclick="run()">${T(UI.start)}</button><button onclick="hit()">${T(UI.same)}</button></div>`;
 else if(cur.match)h+=cur.match.map(p=>`<p class="big">${p.img} <select style="font:inherit;font-size:1.1rem;padding:8px;border-radius:10px"><option value="">?</option>${cur.names.map(x=>`<option>${x}</option>`).join('')}</select></p>`).join('')+`<button class="main" onclick="check()">${T(['Tekshirish','Проверить','Check'])}</button>`;
 else h+=`<div class="opts">${cur.o.map((o,n)=>`<button onclick="${cur.seq?'order':'choose'}(${n},this)">${o}</button>`).join('')}</div>`;
 $('body').innerHTML=h+'<div id="fb" aria-live="polite"></div>';
 if(cur.maze)drawMaze();
}
function done(ok){
 if(answered)return;answered=true;stop();if(ok)score++;
 tg?.HapticFeedback?.notificationOccurred(ok?'success':'error');
 view.querySelectorAll('#body button').forEach(b=>b.disabled=true);
 $('fb').innerHTML=`<div class="why"><b>${T(ok?UI.yes:UI.no)}</b><p>${cur.why}</p></div><button class="main" onclick="next()">${T(UI.next)}</button>`;
}
function check(){
 const sel=[...view.querySelectorAll('#body select')];
 if(sel.some(x=>!x.value))return;
 sel.forEach((x,i)=>{x.disabled=true;x.style.outline='3px solid var('+(x.value===cur.match[i].name?'--ok':'--no')+')';});
 done(sel.every((x,i)=>x.value===cur.match[i].name));
}
function choose(n,b){
 const all=view.querySelectorAll('.opts button');all[cur.a].classList.add('ok');
 if(n!==cur.a)b.classList.add('no');done(n===cur.a);
}
function order(n,b){
 const right=cur.o[n]===cur.seq[cur.done];b.classList.add(right?'ok':'no');b.disabled=true;
 if(!right)done(false);else if(++cur.done===cur.seq.length)done(true);
}
function drawMaze(){
 const{n,walls}=cur.maze;
 $('mz').innerHTML=grid(walls.map((s,i)=>`<i style="width:${Math.min(44,280/n)}px;height:${Math.min(44,280/n)}px;border-color:${s.map(v=>v?'var(--a)':'transparent').join(' ')}">${i===cur.pos?'🐰':i===n*n-1?'🥕':''}</i>`).join(''),n);
 $('mz').firstChild.style.gridTemplateColumns=`repeat(${n},${Math.min(44,280/n)}px)`;
}
function move(d){
 const{n,walls}=cur.maze;if(answered||walls[cur.pos][d])return;
 cur.pos+=[-n,1,n,-1][d];drawMaze();if(cur.pos===n*n-1)done(true);
}
function run(){
 $('go').disabled=true;const s=cur.nback,c=view.querySelectorAll('.cells i');
 cur.hits=new Set();cur.now=-1;
 s.forEach((v,i)=>{later(()=>{cur.now=i;c[v].classList.add('lit');},i*1600);later(()=>c[v].classList.remove('lit'),i*1600+1000);});
 later(()=>done(s.every((v,i)=>(i>1&&v===s[i-2])===cur.hits.has(i))),s.length*1600);
}
function hit(){if(cur.hits&&!answered)cur.hits.add(cur.now);}
function next(){
 if(++k<total())return show();
 const totalQ=total();
 view.innerHTML=`<h2>${T(UI.res)}: ${score}/${totalQ}</h2>`;
 sendResultToBot({
   name: tg?.initDataUnsafe?.user?.first_name || '',
   level: ageGroup,        // "5-7", "8-11" yoki "12+"
   topic: g[1][0],         // "Naqsh", "Ortiqchasini top" va hokazo
   score: score,
   total: totalQ
 });
}
$('x').onclick=()=>dlg.close();
dlg.addEventListener('close',stop);
home();

/* ===== Fon animatsiyasi ===== */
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