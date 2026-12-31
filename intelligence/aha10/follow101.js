let memory=null;
function remember(m){
  memory=m;
  el('#context').textContent=m?'Samtalen gjelder '+cap(m.person)+(m.kind?' · '+m.kind:''):'';
}
function resolveQuestion(q){
  const text=q.toLowerCase().replace(/\s+/g,' ').replace(/\s*\?$/,'');
  let name=text.split(' ').filter(w=>names.includes(w)).at(-1);
  let kind=/jobb|yrke|arbeider/.test(text)?'yrke':'bosted';
  if(text.startsWith("og ")){
    if(!memory)throw Error('Spør først om en person.');
    const arg=text.slice(3);
    if(names.includes(arg))kind=memory.kind;
    else if(['yrke','yrket','jobben','bosted','bostedet','byen'].includes(arg)){
      name=memory.person;
      kind=/yrke|jobb/.test(arg)?'yrke':'bosted';
    }else throw Error('Prøv «Og yrket?» eller «Og Mats?»');
    const base=(memory.kind==='yrke'?'Hva jobber ':'Hvor bor ')+memory.person+(memory.kind==='yrke'?' som?':'?');
    if(!memory.kind || !kind || (name===memory.person && kind===memory.kind)){
      q=!kind?'Fortell om '+name+'?':kind==='yrke'?'Hva jobber '+name+' som?':'Hvor bor '+name+'?';
    }else q=base+' og '+(name===memory.person?(kind==='yrke'?'yrket':'bosted'):name)+'?';
  }else{
    if(!name || !/^(fortell om |kan du si |hvor |hvilken by |hvilken jobb |hva |hvilket yrke |i hvilken by )/.test(text))
      throw Error('Bruk et navn fra menyen og spør om yrke eller bosted.');
    if(text.startsWith('fortell')) kind='';
  }
  return {q,person:name,kind};
}
form.onsubmit=event=>{
  event.preventDefault();
  let q=input.value.trim();if(!q)return;
  if(!q.endsWith('?'))q+='?';
  message(q,'you');input.value='';
  try{
    const turn=resolveQuestion(q);
    const words=decode(el('#source').textContent,turn.q);
    const answer=words.map(w=>names.includes(w)||cities.includes(w)?cap(w):w).join(' ').replace(/ \./g,'.');
    message(cap(answer),'bot');
    remember(turn);
  }catch(err){message(err.message,'notice')}
};
refresh();
