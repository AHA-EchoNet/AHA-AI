# Skrivemotor – samordning 26. desember 2026

Status: utviklingsbeslutning, ikke produksjonsgodkjenning. Inventar på ecc2c9b86634819959a244a715e8245dc95fa612.

- Eksisterende 3.7 er likt tokenbudsjett, ikke større modell. Behold versjonsnavnet. Seks forsøksmodeller, tre frø, 0/48 ankre. Se ../experiments/micro-1.0/WRITING_LANGUAGE_WARMUP_3_7.md.
- Academy 16.0 er en separat tegnmodell (28 105 parametere), 4971 train / 261 val, 294 testdokumenter. 38,73 % neste tegn mot hybrid 14.8 53,58 %. Ikke en ferdig skrivemodell. Se ../experiments/insight-bridge/ACADEMY_LM_16_0.md. Tidligere rapport om 10 millioner parametere er ikke verifisert i denne gjennomgangen.
- Behold 88 syntetiske skriveøvelser (64 train, 24 tidligere undersøkte evalueringsoppgaver). Ingen av disse skal kalles blind holdout i nye forsøk.
- Følg INSIGHT_ENGINE_INTEGRATION_PLAN.md. AHA-AI eier modell og læring; EchoNet eier kilde-, innsikts- og brukerstruktur; Skrivekunstakademiet eier metoder; Skrivemotor anvender dem. Ikke bygg ny parallell import eller reviewer.
- Neste port: uavhengig redaksjonell prøve før nytt treningsvalg. Gjenbruk eksisterende korpus- og overlappsrevisjon i #5. Frys kildeidentitet, rettigheter, modellversjon og rubrikk. Vurder mening, kildetrohet, språkflyt, anker og usikkerhet; to uavhengige vurderere og tredje ved uenighet. Hold Tidevann skjermet som negativ kontroll. Ingen råtekster i Git.
- Større modellkapasitet kan undersøkes etter denne porten under nytt versjonsnavn. Ingen produksjonsaktivering, ingen merge av samlet PR #3, ingen endring av EchoNet PR #1676 i denne puljen.
- Dot-historikk er ikke fullstendig tilgjengelig; Git-inventaret er autoritativt for hva som er integrert på dette hodet. Samordne nye commits før neste endring.
