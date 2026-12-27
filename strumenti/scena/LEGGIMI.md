# Le immagini del teatro

L'app non calcola il sipario sul telefono: usa le immagini della cartella `scena`, disegnate qui una volta sola.

- `casa.jpg`: la prima pagina.
- `buia.jpg` e `chiara.jpg`: la sala con la luce della locandina spenta e piena. L'app le fonde in base al colore del film.
- `insegna.png`: l'insegna luminosa.
- `ritratti.png`: le miniature di Ciaki, una riga per stile e una colonna per pelo.

Per rifarle: `python3 -m http.server 8793` in questa cartella, poi nella console della pagina
`await cuoci("casa", 0, 24)`, `await cuoci("sala", 0, 24)`, `await cuoci("sala", 1, 24)` e `insegna()`.
Ogni risposta contiene l'immagine (`img`) e, per le scene, la luce che arriva a Ciaki (`sh`): va copiata in `LUCI` dentro `index.html`.
Serve un computer con WebGL 2; ogni scena richiede circa mezzo minuto.
