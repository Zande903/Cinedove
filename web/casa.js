/* Al posto dell'avviso di aggiornamento: la versione web è sempre l'ultima, ma su iPhone va messa nella schermata Home a mano */
{
  const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const installata = navigator.standalone === true || matchMedia("(display-mode: standalone)").matches;
  let no = installata || !iphone;
  try { no ||= localStorage.getItem("casa") === "no"; } catch {}
  window.invito = () => {
    const n = document.getElementById("novita");
    if (!no && !n.innerHTML) n.innerHTML = `<p><b>Tieni Ciaki a portata di zampa</b><br>In Safari apri il menu accanto all'indirizzo e tocca Condividi, poi Visualizza altro e «Aggiungi alla schermata Home».</p><div><button class="link" id="casa-no">Ho capito</button></div>`;
    n.hidden = no;
  };
  document.addEventListener("click", e => {
    if (e.target.id !== "casa-no") return;
    no = true; try { localStorage.setItem("casa", "no"); } catch {}
    window.invito();
  });
}
