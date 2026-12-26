"""L'app viene chiusa mentre un cinema lento sta ancora leggendo, poi riaperta: quel cinema va riletto."""
import os,sys,tempfile,time,threading,json
sys.path.insert(0,sys.argv[1]); d=tempfile.mkdtemp(); os.environ['CINEMA_DATI']=d
import app,cinema
app._leggi_contorno=app._leggi_tmdb=lambda:None
vecchia=time.time()-2*86400
app.stato['cinema']={n:{'letto':int(vecchia),'errore':False,'spettacoli':[]} for n in cinema.LETTORI}
app.stato['tentativo']=vecchia
letti=[]; blocca=threading.Event()
s=cinema.spettacolo('rex','1','X',cinema._adesso())
def veloce(n): return lambda *a:(letti.append(n),[dict(s,cinema=n,id=n+':1',acquisto='cassa')])[1]
def lento(*a): letti.append('inizio-multiastra'); blocca.wait(20); raise RuntimeError('app chiusa')
veri=dict(cinema.LETTORI)
for n in veri: cinema.LETTORI[n]=veloce(n)
cinema.LETTORI['multiastra']=lento
threading.Thread(target=app.passo,daemon=True).start(); time.sleep(1.5)
app.in_pausa.set(); app._salva()                 # il telefono chiude l'app
salvato=json.load(open(app.ARCHIVIO))
print('salvato multiastra vecchio di ore:',round((time.time()-salvato['cinema']['multiastra']['letto'])/3600))
# riapertura: processo nuovo simulato
import importlib; app2=importlib.reload(app); app2._leggi_contorno=app2._leggi_tmdb=lambda:None
for n in veri: cinema.LETTORI[n]=veloce(n)
letti.clear(); app2._carica(); app2.passo(); time.sleep(.5)
print('riletti alla riapertura:',letti)
print('OK' if letti==['multiastra'] else 'NO','- MultiAstra riletto subito, e solo lui'); os._exit(0)
