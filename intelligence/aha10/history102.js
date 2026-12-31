const sites=[
 ['Operahuset','Oslo',2008,'https://www.operaen.no/om-oss/om-operahuset/'],
 ['Grieghallen','Bergen',1978,'https://www.grieghallen.no/om-oss/vart-dna/historien/'],
 ['Nationaltheatret','Oslo',1899,'https://www.nationaltheatret.no/globalassets/om-nationaltheatret/arsmelding/rsrapport_2013-25-juni.pdf']
];
const siteNames=sites.map(r=>r[0].toLowerCase());
let historyMode=false,first=0;
function showPlaces(){
  remember(null);chat.replaceChildren();el('#chips').replaceChildren();
  const records=[sites[first],sites[(first+1)%sites.length]];
  el('#source').textContent=records.map(([n,c,y])=>n+' ligger i '+c+' og åpnet i '+y+'.').join(' ');
  const links=el('#links');links.replaceChildren();
  for(const [n,c,y,url] of records){
    const a=document.createElement('a');a.href=url;a.textContent=n;a.target='_blank';a.rel='noopener noreferrer';links.append(a);
    for(const q of ['Når åpnet '+n+'?','Fortell om '+n+'?']){
      const b=document.createElement('button');b.textContent=q;
      b.onclick=()=>{input.value=q;form.requestSubmit()};el('#chips').append(b)
    }
  }
  const [early,late]=[...records].sort((a,b)=>a[2]-b[2]);
  const line=document.createElement('p');
  line.className='note';
  line.textContent='Beregnet fra årstallene · '+early[0]+' åpnet '+(late[2]-early[2])+' år før '+late[0]+'.';
  links.append(line);
  message('Prøv «Hvor ligger '+records[0][0]+'?» og deretter «Og '+records[1][0]+'?»','note');
}
function switchMode(on){
  historyMode=on; input.value='';
  el('#people').hidden=on;el('#links').hidden=!on;
  el('#places').setAttribute('aria-pressed',String(on));
  el('#persons').setAttribute('aria-pressed',String(!on));
  el('#shuffle').textContent=on?'↻  Bytt steder':'↻  Nye personer';
  el('#intro').textContent=on?'Spør om byen og åpningsåret. Sammenlign svaret med kildeteksten.':'Velg to fiktive personer og spør om bosted og yrke.';
  if(on)showPlaces();else refresh()
}
function siteQuestion(q){
  const t=q.toLowerCase().replace(/\s*\?$/,'').trim();
  let person=t.split(/\s+/).find(w=>siteNames.includes(w));
  let kind=/^fortell/.test(t)?'profil':/år|åpnet/.test(t)?'år':'by';
  if(t.startsWith('og ')&&memory){
    if(person)kind=memory.kind;
    else if(/^og (året|årstallet|byen|stedet)$/.test(t))person=memory.person;
    else throw Error('Prøv «Og året?»')
    q=(kind==='profil'?'Fortell om ':kind==='år'?'Når åpnet ':'Hvor ligger ')+person+'?';
  }else if(!/^(når åpnet |når ble |hvilket år åpnet |hvor ligger |hvilken by ligger |hvor er |fortell om )/.test(t)){
    throw Error('Spør om sted eller åpningsår.')
  }
  if(!person)throw Error('Bruk navnet på et av de tre kulturbyggene.');
  return {person,kind,q}
}
const randomPeople=el('#shuffle').onclick;
el('#shuffle').onclick=()=>{if(historyMode){first=(first+1)%3;showPlaces()}else randomPeople()};
el('#persons').onclick=()=>switchMode(false);
el('#places').onclick=()=>switchMode(true);
switchMode(true);
function supported(words,person){
  const record=[sites[first],sites[(first+1)%3]].find(r=>r[0].toLowerCase()===person);
  const answer=words.join(' ');
  if(!record)return answer==='det står ikke i teksten .';
  const city=record[1].toLowerCase(), year=record[2];
  return [person+' ligger i '+city+' .',person+' åpnet i '+year+' .',
    person+' ligger i '+city+' og åpnet i '+year+' .'].includes(answer)
}
