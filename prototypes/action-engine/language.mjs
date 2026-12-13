// Deliberately conservative Norwegian command baseline; returns proposals, never writes state.
export function interpretNorwegian({world,text,snapshot}) {
  const result=(status,message)=>({status,message});
  if(!['film','fm'].includes(world))return result('unsupported','Denne verdenen har ikke språkstyring ennå.');
  if(typeof text!=='string'||text.length>500)return result('clarify','Beskriv én endring med en kort setning.');
  const s=text.normalize('NFC').toLocaleLowerCase('nb-NO').trim().replace(/\s+/gu,' ').replace(/[.!]$/u,'');
  if(!snapshot||!Number.isSafeInteger(snapshot.revision)||snapshot.revision<0||!snapshot.state)return result('clarify','Prosjekttilstanden må oppdateres først.');
  const n=v=>Number(v.replace(',','.'));
  let value, current, action, args, m, explanation, relative=false, qualitative=false;
  if(world==='film'){
    current=snapshot.state.musicDb; action='music';
    if(!Number.isFinite(current)||current< -60||current>0)return result('clarify','Musikkvolumet er ukjent.');
    if((m=s.match(/^sett (?:musikkvolumet|musikken) til (-?\d+(?:[,.]\d+)?) db$/u)))value=n(m[1]);
    else if((m=s.match(/^(?:demp|senk) musikken med (\d+(?:[,.]\d+)?) db$/u))){value=current-n(m[1]);relative=true;}
    else if((m=s.match(/^(?:hev|øk) (?:musikken|musikkvolumet) med (\d+(?:[,.]\d+)?) db$/u))){value=current+n(m[1]);relative=true;}
    else if(/^(?:demp musikken(?: litt)?|musikken (?:er for høy|overdøver dialogen))$/u.test(s)){value=current-3;relative=true;qualitative=true;}
    else return result('clarify','Jeg kan foreløpig justere musikkvolumet. Beskriv én slik endring.');
    if(qualitative)value=Math.max(-60,value);
    if(!Number.isFinite(value)||value< -60||value>0)return result('clarify','Forslaget ligger utenfor intervallet -60 til 0 dB.');
    value=Math.round(value*1000)/1000;
    args={db:value};explanation=`Musikkvolum: ${current} → ${value} dB.`;
  } else {
    current=snapshot.state.width;action='width';
    if(!Number.isInteger(current)||current<0||current>100)return result('clarify','Angrepsbredden er ukjent.');
    if((m=s.match(/^sett angrepsbredden til (\d+)(?:\s*%)?$/u)))value=n(m[1]);
    else if((m=s.match(/^(øk|reduser|senk) angrepsbredden med (\d+)(?: prosentpoeng)?$/u))){value=current+(m[1]==='øk'?1:-1)*n(m[2]);relative=true;}
    else if(/^(?:spill bredere|gjør angrepene bredere)$/u.test(s)){value=current+10;relative=true;qualitative=true;}
    else if(/^(?:spill smalere|gjør angrepene smalere)$/u.test(s)){value=current-10;relative=true;qualitative=true;}
    else return result('clarify','Jeg kan foreløpig justere angrepsbredden. Beskriv én slik endring.');
    if(qualitative)value=Math.max(0,Math.min(100,value));
    if(!Number.isInteger(value)||value<0||value>100)return result('clarify','Forslaget ligger utenfor intervallet 0 til 100.');
    args={width:value};explanation=`Angrepsbredde: ${current} → ${value} av 100.`;
  }
  if(value===current)return result('no-change','Innstillingen trenger ingen endring.');
  return {status:'proposal',action,args,expectedRevision:snapshot.revision,explanation,relative,qualitative};
}
