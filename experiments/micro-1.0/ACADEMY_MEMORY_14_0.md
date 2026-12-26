# Academy 14.0 – lokal sakshukommelse

Dette er en separat pilot for én lokal bruker på Linux. Nettchatten
lagrer fortsatt ingen saker på disk. Bruk en egen fil i en privat
mappe utenfor prosjektet. Filen inneholder ukryptert sakstekst.
Bruk syntetiske eksempler. Ingen samtaletokener eller modellvekter lagres.

Fra experiments/micro-1.0 kan du prøve en ny sak i en ny mappe.

    mappe=$(mktemp -d)
    fil="$mappe/saker.sqlite"
    printf '%s\n' 'Vurder tekst: Hvorfor stengte hallen? Liv tror at hallen stengte fordi strømmen gikk.' | python academy_memory_140.py "$fil" save new
    python academy_memory_140.py "$fil" show

Bruk samme filsti i neste samtale. Kopier den siste verdien i
revision til variabelen rev før hver endring.

    rev='sett inn siste revisjon'
    printf '%s\n' 'Ny opplysning: Rapporten oppgir at hallen stengte på grunn av strømbruddet.' | python academy_memory_140.py "$fil" save "$rev"

Prøv deretter «Ny opplysning: Stengingen av hallen skyldtes ikke strømbruddet.»
med oppdatert revisjon. Status skal gå fra hypotese til dokumenthenvisning
og så konflikt. Ingen påstander er verifisert. «Bytt sak: hallen» velger
en lagret sak. «Avslutt årsakssak» fjerner den aktive saken.

    python academy_memory_140.py "$fil" erase "$rev"

Dette fjerner alle sakene logisk. Eventuelle sikkerhetskopier består.
SQLite lagrer gjeldende saksgrunnlag, inkludert tidligere utsagn, og
vurderer det på nytt ved lesing. Ingen separat logg over lukkede saker.
Den dialektiske motorens syntetiske godkjenningsløp er ikke koblet til
denne lagringen. Ingen automatisk trening eller kanonisk skriving.

    python -B -m unittest test_academy_memory_140 test_academy_dialogue
