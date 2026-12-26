# Academy 16.1 – tegnmodellens feilanalyse

Samordnet med knowledge/WRITING_COORDINATION_2026_12_26.md. Denne analysen gjelder tegnprediksjon, ikke redaksjonell evaluering 3.8 eller kapasitetsforsøket 3.10. Ingen nye vekter, ingen ny trening, ingen valg av checkpoint. Samme tidligere undersøkte 294 dokumenter og 71 166 tegn som 16.0; ikke en ny blind prøve.

| Faktisk måltegn | Antall | 14.8 hybrid | 14.8 nevral | 16.0 |
|---|---:|---:|---:|---:|
| Alle | 71166 | 53,58 % | 40,27 % | 38,73 % |
| Første bokstav | 9540 | 16,61 % | 10,41 % | 11,16 % |
| Inne i ord | 48492 | 58,01 % | 42,12 % | 38,83 % |
| Mellomrom | 9801 | 79,78 % | 68,64 % | 73,93 % |
| Tegnsetting | 1420 | 8,24 % | 5,49 % | 1,13 % |
| Tall | 1913 | 25,20 % | 22,90 % | 21,12 % |

Ordinne-tegn utgjør 68,1 % av prøven. 16.0 forbedrer mellomrom og ordstart mot 14.8s nevrale komponent, men mister 3,29 prosentpoeng inne i ord og 4,37 på tegnsetting. Hybrid 14.8 er best i alle fem kategorier. Forskjellige historiske treningskorpus gjør dette til diagnostikk, ikke en isolert arkitektursammenligning.

Topp tre inkluderer 73,01 % (hybrid), 63,49 % (14.8 nevral) og 62,20 % (16.0) av korrekte måltegn. Global ECE med ti like brede konfidensintervaller er henholdsvis 0,044819, 0,058206 og 0,027923. Lavere ECE betyr ikke bedre tekst. Det måles ikke ECE per faktisk måltegnkategori, fordi gruppene da er betinget av utfallet.

## Reproduksjon

Bruk eksisterende lokale kilder og låste modellfiler. Alternativt angi privat 15.9-korpusfil; testlisten valideres mot den publiserte digestsummen. Råtekster, individuelle prediksjoner og treningsfilen skal ikke publiseres.

    node academy-diagnostics-161.cjs /tmp/aha-private-159.json
    node --test academy-diagnostics-161.test.cjs academy-lm-160.test.cjs

9/9 lokale tester (7 nye og 2 eksisterende). De globale nøyaktighets- og tapsmålingene reproduserer 16.0-rapportene med seks desimaler. Nytt aggregat inneholder kun tellinger, målinger og hashes. Neste: bruk disse som utviklingsdiagnostikk og fortsett 3.10-forsøket uten parallell trening; uavhengig redaksjonell prøve gjenstår.
