# Cinedove 1.6.5 released

Una pagina sola per sapere che film ci sono a Padova, dove, quando e con quanti posti.

Cerchi un film per nome, oppure dici quando sei libero e in quanti siete: l'app ti mostra gli spettacoli adatti al Porto Astra, MultiAstra, Lux, Rex ed Esperia, con prezzi, sconti studenti, trame e trailer.

Ti accoglie Ciaki, un corgi sul palco. Scorrendo si va in sala: lui si siede in poltrona e le locandine si sfogliano di lato, con i colori della sala che seguono il film. Toccando una scheda si vedono tutti gli orari, la trama e il trailer. Chi va di fretta trova la lista completa sotto **Elenco**.

Toccando il fumetto Ciaki cambia frase, tenendo premuto Ciaki si scelgono lo stile (Comic, Velluto, Cartapesta, Avventura) e il colore del pelo, e toccandolo in sala fa l'occhiolino o tira fuori i popcorn.

## Come si avvia (Mac)

1. In alto in questa pagina: **Code → Download ZIP**, poi apri lo ZIP.
2. Serve [Python](https://www.python.org/downloads/) 3.9 o più recente. Non c'è altro da installare.
3. Doppio clic su `Avvia Cinedove.command`: si apre http://localhost:8765 nel browser. La prima lettura dei cinema richiede un minuto o due.

Se macOS blocca il file perché scaricato da internet, apri il Terminale nella cartella del progetto e scrivi `python3 app.py --apri`.

**Trame e locandine** arrivano da TMDB e chiedono una chiave gratuita e personale: si richiede nelle [impostazioni di un account TMDB](https://www.themoviedb.org/settings/api) e si incolla in un file `chiave-tmdb.txt` accanto a `app.py`. Senza chiave l'app funziona lo stesso, con i soli titoli. Il file è escluso da git: non pubblicarlo.

L'app si aggiorna finché la finestra del Terminale resta aperta. Su Windows e Linux dovrebbe partire con lo stesso comando, ma non è stata provata; lì le locandine quasi uguali non vengono scartate.

## App Android

Funziona da sola, senza computer: legge i siti dei cinema direttamente dal telefono, e solo mentre è aperta sullo schermo. Serve Android 7 o più recente, a 64 bit.

**Installarla:** scarica `Cinedove.apk` sul telefono (dalle *Releases* di questa pagina, se pubblicato), aprilo e consenti l'installazione da questa origine.

**Compilarla:** metti `chiave-tmdb.txt` nella cartella principale se vuoi trame e locandine (la chiave finisce dentro l'app), poi apri la cartella `android` con [Android Studio](https://developer.android.com/studio); serve anche Python 3.14 sul computer. Il codice Python e la pagina sono gli stessi della versione per computer. L'APK è firmato con `android/firma.keystore`, che non è nel repository; senza quel file si usa la chiave di prova di Android Studio, e un'app firmata con una chiave diversa non può aggiornare quella già installata.

## App iPhone

Stesse funzioni della versione Android. Serve iOS 16 o più recente.

**Installarla:** Apple non permette di aprire un file e installarlo come su Android. Con `Cinedove.ipa` (dalle *Releases*, se pubblicato) serve un programma come [AltStore](https://altstore.io) o Sideloadly, che lo firma con il tuo Apple ID: con un account gratuito va rinnovato ogni 7 giorni.

**Compilarla:** serve un Mac con Xcode. Esegui `ios/prepara.sh` una volta (scarica Python per iOS, 37 MB), poi apri `ios/Cinedove.xcodeproj`, scegli il tuo Apple ID in *Signing & Capabilities* e premi Run con l'iPhone collegato. `ios/crea-ipa.sh` crea l'IPA non firmato.

## Versione web (iPhone senza App Store)

`web/crea.py` crea la cartella `sito`: la stessa pagina dell'app con gli orari già letti, senza server. Su iPhone si apre in Safari e si aggiunge alla schermata Home. Qui è GitHub a leggere i cinema, circa ogni ora: i posti sono quelli dell'ultima lettura e non si ricontrollano al momento. I cinema da mostrare sono nell'elenco `CINEMA_WEB`.

Il lavoro `.github/workflows/web.yml` la pubblica su GitHub Pages, ma resta spento finché non si fa tutto questo nelle *Settings* del repository:

1. *Pages* → *Source*: **GitHub Actions**;
2. *Secrets and variables* → *Actions* → *Secrets*: `TMDB_CHIAVE`, con la propria chiave;
3. nella stessa pagina, *Variables*: `WEB_ATTIVA` con valore `si`.

La pagina chiede ai motori di ricerca di non mostrarla (`noindex` in `web/crea.py`): la riga va tolta quando Cinedove sarà pubblico davvero.

GitHub ferma i lavori programmati dopo 60 giorni senza modifiche al repository: si riattivano dalla pagina *Actions*.

## Pubblicare una nuova versione

All'apertura le app Android e iPhone controllano l'ultima *Release* di questo repository, che deve essere pubblico. Se è più nuova di quella installata, invitano ad aggiornare. Quindi, ogni volta:

1. aumenta il numero di versione: `versionCode` e `versionName` in `android/app/build.gradle.kts`, `CURRENT_PROJECT_VERSION` e `MARKETING_VERSION` in Xcode;
2. compila l'APK con la stessa `firma.keystore` e l'IPA con `ios/crea-ipa.sh`;
3. crea una Release con un tag uguale alla versione (per esempio `v1.6.5`) e allega **entrambi** i file. Ogni app cerca il suo: senza APK non avvisa Android, senza IPA non avvisa iPhone. Le *pre-release* non contano.

## Come funziona

- Gli orari si rileggono ogni ora. Subito dopo si rileggono i posti delle prossime 48 ore, partendo dagli spettacoli più vicini: ci vogliono alcuni minuti, perché 18tickets ferma chi fa troppe richieste ravvicinate.
- Cercando più posti in un giorno lontano, l'app legge quelli che mancano: può volerci qualche minuto.
- Aprendo uno spettacolo i posti vengono ricontrollati sul momento.
- Se un sito non risponde restano gli ultimi orari letti, con un avviso in fondo alla pagina. Se gli orari di un cinema hanno più di un'ora e un quarto, lo dice anche la riga in alto.

| Cinema | Orari da | Posti da |
|---|---|---|
| Porto Astra | webtic.it | webtic.it |
| MultiAstra | 18tickets.it + multiastra.it | 18tickets.it |
| Lux | movieconnection.it | liveticket.it (vendita online) |
| Rex | cinemarex.it | nessuno: la biglietteria Cinebot vieta la lettura automatica |
| Esperia | esperiapadova.it | nessuno: 2tickets.it li mostra solo dopo accesso e controllo anti-bot |

**Prezzi** (`prezzi.py`): gli importi si rileggono ogni giorno dalle pagine dei cinema. I giorni in cui valgono sconti e promozioni sono scritti nel file: se un cinema li cambia, vanno corretti lì.

**Filtri** (`categorie.py`): grande produzione o indipendente è scelto a mano per i film già visti; per gli altri decide il distributore indicato da Wikidata o, se manca, le case di produzione su TMDB. Paese e anno vengono da Wikidata, solo se coincide il regista, altrimenti da TMDB.

- *Film italiani* e *Internazionali oltre Hollywood* guardano il primo paese di produzione. Un film girato con gli USA e distribuito da una grande casa conta come Hollywood.
- *Grandi classici che tornano*: film usciti da almeno 15 anni (`ANNI_CLASSICO`).
- I generi sono quelli dichiarati da cinema, Wikidata e TMDB, più alcuni riconosciuti dalla trama.

Per spostare un film di gruppo si modificano gli elenchi `MANUALI` (tipo e generi principali), `RITOCCHI` (altri generi) e `ORIGINI` (paese e anno).

**Gemma da scoprire** (`categorie.py`): accanto a Ciaki c'è il film indipendente degli ultimi due anni con la media più alta tra Rotten Tomatoes e Metacritic, come riportata da Wikidata; un premio importante vale 5 punti in più. Restano fuori i film per famiglie, i classici e quelli sotto 70. Per sceglierne uno a mano si scrive il titolo in `GEMMA`.

**Trame e locandine** (`tmdb.py`): il film si riconosce da titolo e regista. Se il regista non coincide non si mostra nulla, piuttosto che la locandina di un altro film.

**Scheda del film** (`immagini.py`): si apre toccando la scheda in sala, o il titolo nell'elenco. Le locandine quasi uguali si mostrano una volta sola. Il trailer è quello indicato dai cinema, solo se il titolo del video corrisponde al film; altrimenti il pulsante apre la ricerca su YouTube.

`cinema.py` legge i siti, `app.py` è il server, `motore.py` lo avvia sui telefoni, `versioni.py` cerca gli aggiornamenti, `index.html` è la pagina, `dati/` contiene l'ultima lettura.

**Ciaki e la sala** (`index.html`): il corgi è un modello 3D originale, descritto da formule nello script `ciaki` e disegnato dalla scheda grafica (WebGL); l'app misura quanto costa disegnarlo su quel dispositivo e sceglie una nitidezza che poi resta fissa; se il dispositivo fatica, Ciaki si ridisegna meno spesso. I colori della sala si ricavano dalla locandina, che passa da `/api/locandina` che accetta solo immagini di TMDB: il browser non lascia leggere i colori delle immagini di altri siti. Con *Riduci movimento* attivo le animazioni si fermano.

**Il teatro** (`scena/`): sipario, palco e insegna sono immagini pronte, disegnate con `strumenti/scena`. La sala prende il colore del film fondendo due immagini sulla scheda grafica.

Le prove automatiche stanno in `prove/`: ogni file si lancia con `python3 prove/nome.py .` e scrive una riga `OK` o `NO` per ogni caso.

## Grazie a TMDB

<a href="https://www.themoviedb.org"><img src="tmdb.svg" alt="TMDB" width="140"></a>

Trame e locandine arrivano da [The Movie Database (TMDB)](https://www.themoviedb.org), che ringraziamo insieme a chi lo costruisce ogni giorno.

> This product uses the TMDB API but is not endorsed or certified by TMDB.

**Le locandine e le altre immagini non sono mie.** I diritti appartengono a chi ha prodotto o distribuisce i film. Non sono incluse in questo repository: l'app le mostra dagli indirizzi di TMDB. L'uso gratuito di TMDB vale solo per progetti non commerciali, e Cinedove lo è: niente pubblicità, niente vendite.

## Note

Progetto personale, non collegato ai cinema citati. Orari, posti e prezzi vengono dai loro siti e possono contenere errori: prima di uscire controlla sulla pagina del cinema.

**Gestisci uno dei cinema, o hai i diritti su un'immagine?** Apri una segnalazione nella scheda *Issues*: tolgo quello che chiedi.

Le richieste ai siti sono distanziate apposta. Se modifichi il codice, non togliere le pause.

I dati personali: [PRIVACY.md](PRIVACY.md).

Progetto diretto da @teozande.
