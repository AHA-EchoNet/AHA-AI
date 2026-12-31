const yearWeights = WEIGHTS103;
function yearScore(year){
  if(!Number.isInteger(year)||year<1800||year>2026)throw Error('Året er utenfor modellens område.');
  return [...String(year)].reduce((v,d,i)=>v+Number(d)*yearWeights[i],0);
}
function compareYears(a,b){
  const delta=yearScore(a)-yearScore(b);
  if(Math.sign(delta)!==Math.sign(a-b)||Math.abs(delta-(a-b))>1e-6)
    throw Error('Årsammenligningen stemte ikke med kilden.');
  return Math.sign(delta);
}
function timeButtons(){
  for(const q of ['Hva åpnet først?','Hva åpnet sist?','Hvor mange år skiller dem?']){
    const button=document.createElement('button');
    button.textContent=q;
    button.onclick=()=>{input.value=q;form.requestSubmit()};
    el('#chips').append(button);
  }
  message('Prøv «Hva åpnet først?» og deretter «Og byen?»','note');
  el('#context').textContent='En egen modell sammenligner årstallene. Årsforskjellen beregnes direkte.';
}
const ordinarySubmit=form.onsubmit;
form.onsubmit=event=>{
  const raw=input.value.trim(), q=raw.toLowerCase().replace(/\s+/g,' ').replace(/\s*[?.!]$/,'');
  const order=q.match(/^(?:(?:hva|hvilket (?:bygg|sted)|hvem) (?:åpnet|ble åpnet)|og) (først|sist)$/);
  const gap=/^(?:hvor mange år (?:skiller dem|er det mellom dem)|hva er (?:forskjellen|årsforskjellen)|og forskjellen)$/.test(q);
  if(!historyMode||(!order&&!gap))return ordinarySubmit(event);
  event.preventDefault();input.value='';message(raw,'you');
  const a=sites[first], b=sites[(first+1)%sites.length];
  try{
    const sign=compareYears(a[2],b[2]);
    remember(null);
    if(!sign)return message('Begge åpnet i '+a[2]+'.','bot');
    const [early,late]=sign<0?[a,b]:[b,a];
    if(gap)return message('Det er '+(late[2]-early[2])+' år mellom åpningsårene ('+late[2]+' − '+early[2]+').','bot');
    const pick=order[1]==='først'?early:late;
    remember({person:pick[0].toLowerCase(),kind:'år'});
    message(pick[0]+' åpnet '+order[1]+', i '+pick[2]+'.','bot');
  }catch(error){message(error.message,'notice')}
};
