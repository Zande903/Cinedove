import sys,tempfile,urllib.request,json,time
sys.path.insert(0,sys.argv[1]); import cinema,app,versioni
def ok(n,x): print('OK ' if x else 'NO ',n,flush=True)
for n in cinema.LETTORI: cinema.LETTORI[n]=lambda *a:[]
app._leggi_contorno=app._leggi_tmdb=lambda:None
B='https://github.com/Zande903/Cinedove/releases/download/v1.3/Cinedove'
def risposta(*file): return json.dumps({'tag_name':'v1.3','assets':[{'browser_download_url':B+f} for f in file]})
cinema._apri=lambda *a,**k:risposta('.apk','.ipa')
import motore
g=lambda:json.load(urllib.request.urlopen(f'http://127.0.0.1:{motore.porta()}/api/programma',timeout=5))
p=motore.avvia(tempfile.mkdtemp(),'1.2','.ipa'); time.sleep(.5); motore.primo_piano(True)
n=g()['app_nuova']; ok('iPhone: avviso con IPA',n['link'].endswith('.ipa') and n['iphone'] and n['versione']=='1.3')
motore.primo_piano(False); motore.chiudi()
try: g(); ok('chiuso',False)
except OSError: ok('chiuso',True)
motore.riapri(); motore.primo_piano(True); ok('riaperto sulla stessa porta',motore.porta()==p and 'film' in g()); motore.riapri(); ok('riapri due volte',motore.porta()==p)
versioni._ultimo=0; versioni._nuova=None; cinema._apri=lambda *a,**k:risposta('.apk'); versioni.controlla(); ok('iPhone: solo APK, nessun avviso',versioni.nuova() is None)
versioni.FILE='.apk'; versioni._ultimo=0; versioni.controlla(); ok('Android: avviso con APK',versioni.nuova()['link'].endswith('.apk') and not versioni.nuova()['iphone'])
import os; os._exit(0)
