# AHA AI — 5.0 lokal utviklingsalpha

AHA AI utvikler en selvstendig norsk språkmodell og en kunnskapsmotor som bevarer kildene bak svarene. Dette er en teknisk alfaversjon med syntetiske demonstrasjonsdata, ikke en produksjonsklar chatbot.

## Prøv prototypen

- [5.0 lokal oppstart](experiments/micro-1.0/ALPHA_5.md) — én kommando for syntetisk demo med kunnskapsmotor, hukommelse, Leselab og Innsiktsmotorens forhåndsvisning. Valgfri lokal Micro-trening.

- [Verifisert 2.9 modellpakke (ZIP)](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/48146043766/artifacts/16208682749) — pakk ut og start en lokal webserver.
- [Kvalitetsrapport for 2.9](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/48146043766/artifacts/16207609867).
- [Alpha-veiledning](experiments/micro-1.0/ALPHA.md) — bygg, lokal test, kjente begrensninger og iPad-sjekkliste.
- [Siste automatiske bygg](https://github.com/AHA-EchoNet/AHA-AI/actions/workflows/static-demo.yml) — se etter vellykket release-gate før bruk. CI-artefakter er tidsbegrenset.

- [Lokal integrert chat 4.0](experiments/micro-1.0/INTEGRATED_CHAT.md) — start og ende-til-ende-test av kunnskap, ruting, hukommelse og valgfri modelltekst.

## Systemet

| Komponent | Oppgave |
|---|---|
| [Knowledge Engine](knowledge/README.md) | Kildekontrollert import, frosne korpus og gruppedeling |
| [Kildeimport](knowledge/SOURCE_REVIEW.md) | Syv adaptertyper, eksplisitt rettighetskontroll |
| [Knowledge Graph](knowledge/KNOWLEDGE_GRAPH.md) | Dokumenterte metadataforbindelser |
| [Semantic Engine](knowledge/SEMANTIC_LINKS.md) | Faglige forbindelser med eksakt kildebelegg |
| [Reasoning Engine](knowledge/STUDY_REASONING.md) | Avgrensede, dokumenterte læringsstier |
| [AHA Micro](experiments/micro-1.0/BROWSER_MICRO.md) | Modell trent fra tilfeldige startvekter |
| [Innsiktsmotor V2](experiments/insight-bridge/README.md) | Eksisterende AHA-moduler, syntetisk skrivebeskyttet integrasjon |
| [Betinget resonnering](experiments/insight-bridge/CONDITIONAL_REASONING.md) | Eksplisitte premisser, separat strukturell kontroll |
| [Memory Engine](knowledge/CONVERSATION_MEMORY.md) | Bekreftet økthukommelse, korrigering og sletting |
| [Intent Engine](experiments/micro-1.0/INTENT_ROUTER.md) | Avgrenset spørsmålsruting, eksplisitt bekreftelse |
| [Privat treningspilot](experiments/micro-1.0/REVIEWED_PILOT.md) | Klargjøring av trening på godkjent bokmålskorpus |

## Kvalitet

[4.9 kvalitetsgjennomgang](knowledge/ALPHA_QUALITY_REVIEW.md): tekniske tester bestått, modellkvalitet utilstrekkelig for beta. Innsiktsmotoren V2 er gjenbrukt gjennom en separat [syntetisk testadapter](experiments/insight-bridge/README.md), med en ny [lokal syntetisk forhåndsvisning](experiments/micro-1.0/INSIGHT_CHAT_PREVIEW.md). Reell samtaleanalyse gjenstår.

Hold modellens egen kunnskap adskilt fra oppslag i kilder. Test på kunnskapsgrupper som ikke finnes i treningsdata eller oppslagsregister. Et kildeoppslag er ikke bevis for hva modellen har lært.

Produksjonskorpus, uavhengig slutteksamen, fysisk iPad-test og publiseringsgodkjenning gjenstår. Ingen modellvekter eller virkelig læreinnhold er sjekket inn. GitHub Pages er ikke aktivert.

Tidligere eksperimenter: [Micro 0.1](experiments/micro-0.1/README.md), [Micro 0.2](experiments/micro-0.2/README.md).

- [Leselab 4.9.9](experiments/micro-1.0/READING_LAB.md): lokal, avgrenset referanse- og handlingslesing med eksplisitt demo-aktivering.
