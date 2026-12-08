"use strict";
const {fixture,hash}=require("./cross-domain-fixture.cjs");
function hypothesisFixture(){
  const cross_domain=fixture();
  const [film,school]=cross_domain.fixture.sources;
  const limitFilm="Ingen måling viste om rapportene forbedret arbeidsflyten.";
  const limitSchool="Evalueringen målte ikke om fritekstfeltene endret kvaliteten på undervisningen.";
  for(const [source,limit] of [[film,limitFilm],[school,limitSchool]]){
    source.source_text+=" "+limit;
    source.source_sha256=hash(source.source_text);
  }
  const support={source_id:film.id,quote:film.candidates[0].evidence[0].quote,role:"supports"};
  const second={source_id:school.id,quote:school.candidates[0].evidence[1].quote,role:"supports"};
  return {cross_domain,pair:["demo-film:0","demo-school:0"],hypotheses:[
    {id:"h1",claim:"En felles rapportkjerne med lokale forklaringsfelt kan forbedre kvaliteten på beslutninger.",
      prediction:"Ved sammenligning med en fast mal vil flere relevante avvik bli oppdaget uten dårligere sammenlignbarhet.",
      falsifier:"En kontrollert sammenligning viser ingen forbedring i oppdagelse av avvik eller dårligere sammenlignbarhet.",
      limitations:"Eksemplene beskriver rapportstrukturen, ikke resultatene av beslutningene.",
      evidence:[support,second,{source_id:film.id,quote:limitFilm,role:"limits"}]},
    {id:"h2",claim:"Eventuell forbedring kan skyldes arbeidsrutiner eller opplæring, heller enn selve rapportmalen.",
      prediction:"Når opplæring og rutiner holdes like, forsvinner en eventuell forskjell mellom rapportmalene.",
      falsifier:"En kontrollert sammenligning med like rutiner viser fortsatt bedre oppdagelse av avvik.",
      limitations:"Kildene dokumenterer ikke variasjon i opplæring eller arbeidsrutiner.",
      evidence:[{source_id:school.id,quote:limitSchool,role:"supports"},
        {source_id:film.id,quote:limitFilm,role:"limits"}]}
  ]};
}
module.exports={hypothesisFixture};
if(require.main===module)console.log(JSON.stringify(hypothesisFixture(),null,2));
