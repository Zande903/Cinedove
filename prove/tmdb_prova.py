"""TMDB finto: si sceglie il film giusto, o nessuno."""
import json,os,sys,tempfile,time,urllib.parse as u
sys.path.insert(0,sys.argv[1]); os.environ['CINEMA_DATI']=tempfile.mkdtemp(); os.environ['TMDB_CHIAVE']='k'*32
import cinema as c,tmdb,app,categorie
def ok(n,x,*a): print('OK ' if x else 'NO ',n,*([] if x else a))
A=time.localtime().tm_year
F={1:('Oceania','Moana',2016,'Ron Clements'),2:('Oceania','Moana',A,'Thomas Kail'),3:('Hexe - Il regno delle streghe','Hexed',A,'Jason Hand'),4:('Look Back','Look Back',A,'Hirokazu Kore-eda'),
   5:('Gemelli','Twins',A,'Uno Rossi'),6:('Gemelli','Zwillinge',A,'Due Bianchi'),7:('Exit 8','8番出口',A,'Genki Kawamura'),8:('Il re dei re - La più grande storia mai raccontata','x',A,'장성호'),9:('Les Braves','Les Braves',A,'Lukas Dhont')}
chieste=[]
def finto(url,**k):
    chieste.append((url,k)); p=u.urlparse(url); q=u.parse_qs(p.query)
    if p.path.endswith('/search/movie'):
        t=q['query'][0].lower(); return json.dumps({'results':[{'id':i,'title':f[0],'original_title':f[1],'release_date':f'{f[2]}-05-01'} for i,f in F.items() if t in f[0].lower() or f[0].lower() in t or 'year' in q and t=='coward' and i==9]})
    i=int(p.path.split('/')[-1]); f=F[i]
    return json.dumps({'id':i,'title':f[0],'overview':'Una trama.','poster_path':f'/p{i}.jpg','release_date':f'{f[2]}-05-01','runtime':100,'genres':[{'name':'Animazione'}],'production_countries':[{'iso_3166_1':'US','name':'x'}],
      'production_companies':[{'name':'Walt Disney Pictures'}],'credits':{'crew':[{'job':'Producer','name':'Mario Hand'},{'job':'Director','name':f[3]}]},'images':{'posters':[{'file_path':f'/p{i}.jpg','iso_639_1':'it'},{'file_path':'/en.jpg','iso_639_1':'en'},{'file_path':'/it.jpg','iso_639_1':'it'}]}})
vero=c._apri; c._apri=finto
T=lambda t,r='':tmdb._cerca(t if isinstance(t,list) else [t],[r]).get('id')
ok('remake: decide il regista',T('OCEANIA','Thomas Kail')==2 and T('Oceania','R. Clements')==1)
ok('regista che non torna: niente',T('Oceania','Mario Rossi') is None)
ok('titolo scritto diverso',T('HEXE. IL REGNO DELLE STREGHE','Jason Hand, Fawn Veerasun')==3)
ok('un produttore non è il regista',T('Hexe','Mario Verdi') is None)
ok('accenti e ordine del nome',T('Look back','Kore′eda Hirokazu')==4)
ok('senza regista: solo se identico e unico',T('Exit 8')==7 and T('Gemelli') is None and T('Exit') is None)
ok('titolo lungo identico, regista in coreano',T('Il re dei re - la piú grande storia mai raccontata','Seongho Jang')==8)
ok('titolo comune: cerca tra i film dell\'anno',T('Coward','Lukas Dhont')==9 and T('Coward','Altro Nome') is None)
s=tmdb._cerca(['Oceania'],['Kail']); ok('locandine: prima quella scelta, poi le italiane',s['immagini']==[tmdb.FOTO+x for x in ('/p2.jpg','/it.jpg','/en.jpg')],s)
film=[(['oceania'],['OCEANIA'],['Thomas Kail']),(['ignoto'],['Ignoto'],['X Y'])]; c.DETTAGLI.clear()
ok('prima lettura',tmdb.leggi(film)==2 and tmdb.scheda(['altro','oceania'])['id']==2 and tmdb.scheda(['ignoto'])=={}); n=len(chieste)
ok('poi non si ripete',tmdb.leggi(film)==0 and len(chieste)==n)
c.DETTAGLI['tmdb1:ignoto'][0]-=2*86400; ok('il film non trovato si ricerca il giorno dopo',tmdb.leggi(film)==1)
c.DETTAGLI['tmdb1:vecchio']=[time.time()-61*86400,{'id':9}]; tmdb.leggi(film); ok('le schede vecchie si cancellano','tmdb1:vecchio' not in c.DETTAGLI)
chieste.clear(); T('Exit 8'); ok('chiave corta nell\'indirizzo','api_key=' in chieste[0][0] and not chieste[0][1]['intestazioni'])
os.environ['TMDB_CHIAVE']='x'*200; chieste.clear(); T('Exit 8'); ok('chiave lunga solo nell\'intestazione','api_key' not in chieste[0][0] and chieste[0][1]['intestazioni']['Authorization'].endswith('xxx'))
sp=c.spettacolo('lux','1','OCEANIA',c._adesso(),regia='Thomas Kail'); app.stato['cinema']={'lux':{'letto':int(time.time()),'errore':False,'spettacoli':[sp]}}
f=app.programma()['film'][0]; ok('nel programma',f['trama']=='Una trama.' and f['locandina'].endswith('/p2.jpg') and f['tmdb'].endswith('/movie/2') and f['durata']==100 and f['tipi']==['grande'] and f['paesi']==['USA'],f)
app.programma.__globals__['categorie'].MANUALI['oceania']=('evento',''); ok('evento: niente prezzo di listino',app.programma()['spettacoli'][0]['prezzo'] is None)
c.DETTAGLI.clear(); f=app.programma()['film'][0]; ok('senza scheda funziona lo stesso',f['trama']=='' and f['locandina']=='' and f['immagini']==[])
def rotta(*a,**k): e=OSError(); e.code=401; raise e
c._apri=rotta; ok('chiave sbagliata: niente schede vuote salvate',tmdb.leggi(film)==0 and not c.DETTAGLI)
os.environ['TMDB_CHIAVE']=''; tmdb._QUI='/nessuna'; chieste.clear(); c._apri=finto; ok('senza chiave: nessuna richiesta',tmdb.leggi(film)==0 and not chieste)
ok('solo i cinque cinema',list(c.CINEMA)==list(c.LETTORI)==['portoastra','multiastra','lux','rex','esperia'])
