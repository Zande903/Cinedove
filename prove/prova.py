import sys,time,tempfile,os
sys.path.insert(0,sys.argv[1]); import app,cinema as c
from datetime import timedelta
d=tempfile.mkdtemp(); app.DATI=d; app.ARCHIVIO=d+'/p.json'; app._salva_vera=app._salva
chiamate=[]
app.GRUPPI_POSTI=[((n,),0) for n in ('portoastra','lux','multiastra')]; app.POSTI_FRESCHI=-1
def finto(n,ok=True):
    def f(*a):
        chiamate.append(n)
        if not ok: raise OSError('rete assente')
        t=c._adesso()+timedelta(hours=2)
        return [c.spettacolo(n,'1','PROVA - V.O.' if n=='lux' else "Prova",t,durata=100+len(n),acquisto='online')]
    return f
veri=dict(c.LETTORI); posti={'n':5}
for n in veri: c.LETTORI[n]=finto(n)
for n in list(c.POSTI): c.POSTI[n]=lambda s: {'posti':posti['n'],'stato':'libero' if posti['n'] else 'esaurito'}
_passo=app.passo
def passo():
    _passo(); time.sleep(.3)
app.passo=passo; app._leggi_contorno=app._leggi_tmdb=lambda:None
def passa(sec):
    for x in app.stato['cinema'].values(): x['letto']-=sec
    for n in app.provato: app.provato[n]-=sec
def ok(nome,x): print('OK ' if x else 'NO ',nome); return x
app.passo(); ok('primo avvio legge tutti',sorted(chiamate)==sorted(veri)); chiamate.clear()
app.passo(); ok('niente riletture prima di un ora',chiamate==[])
passa(3601); c.LETTORI['rex']=finto('rex',False); posti['n']=0
app.passo(); ok('dopo un ora rilegge tutti',len(chiamate)==5)
p=app.programma(); ok('sito giu: tiene i dati vecchi e lo segnala',p['cinema']['rex']['errore'] and any(s['cinema']=='rex' for s in p['spettacoli']))
ok('esaurito arriva',next(s for s in p['spettacoli'] if s['cinema']=='portoastra')['stato']=='esaurito')
ok('stesso film unito, anche VO',len(p['film'])==1)
chiamate.clear(); app.passo(); ok('non insiste subito',chiamate==[])
passa(301); c.LETTORI['rex']=finto('rex'); app.passo(); ok('dopo 5 minuti riprova solo il guasto',chiamate==['rex'] and not app.programma()['cinema']['rex']['errore'])
c.POSTI['lux']=lambda s:(_ for _ in ()).throw(OSError('x')); s=next(x for x in app.stato['cinema']['lux']['spettacoli']); pass
ok('ricontrollo fallito dichiarato',app.controlla_posti('lux:1')['verificato'] is False)
ok('id inesistente',app.controlla_posti('lux:zzz') is None)
app.stato['cinema']={}; app._carica(); ok('archivio riletto',len(app.stato['cinema'])==5)
for t,a in {'SCROOGE E GLI SPIRITI DEL NATALE (EBENEZER) - V. O.':'SCROOGE E GLI SPIRITI DEL NATALE','Vos Dune - Part Three':'Dune - Part Three','Volver':'Volver','Il vo':'Il vo','BTS LIVE - Lingua originale':'BTS LIVE'}.items(): ok('titolo '+t,c.titolo_pulito(t)==a or print('   ->',c.titolo_pulito(t)))
ok('locandina: solo film in programma',app.locandina('https://image.tmdb.org/t/p/w500/x.jpg') is None and app.locandina('') is None)
_p=app.programma; _o=app.immagini.originale; visti=[]
app.immagini.originale=lambda u:(visti.append(u),(b'x','image/png'))[1]
app.programma=lambda:{'film':[{'id':'a','locandina':'https://image.tmdb.org/t/p/w500/a.jpg'},{'id':'b','locandina':'http://127.0.0.1/segreto'},{'id':'c','locandina':'https://altro.it/a.jpg'}]}
ok('locandina: passa quella di TMDB',app.locandina('a')==(b'x','image/png') and visti==['https://image.tmdb.org/t/p/w500/a.jpg'])
ok('locandina: niente indirizzi interni o altri siti',app.locandina('b') is None and app.locandina('c') is None)
app.programma=_p; app.immagini.originale=_o
