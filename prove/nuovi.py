import sys; sys.path.insert(0,sys.argv[1])
import cinema as c,prezzi,categorie
from datetime import datetime
def ok(n,x,*a): print('OK ' if x else 'NO ',n,*([] if x else a))
o=datetime(2026,12,22,12,tzinfo=c.ROMA); D=lambda t:[f'{d:%d/%m/%Y %H:%M}' for d in c.date_esperia(t,o)]
for t,a in [("VENERDì 18 dicembre, ore 21.00 - MARTEDì 22 dicembre, ore 21.00 - BIGLIETTO : intero 6 euro",['18/12/2026 21:00','22/12/2026 21:00']),
 ("Mercoledì 16 dicembre ore 21. Biglietto intero 6 euro",['16/12/2026 21:00']),("Dal 18 dicembre al 31 gennaio: Paghi tre e vedi quattro",[]),
 ("Venerdì 1 e sabato 2 gennaio ore 21.00",['01/01/2027 21:00','02/01/2027 21:00']),("Domenica 3 gennaio ore 16.00 e 18.30",['03/01/2027 16:00','03/01/2027 18:30'])]: ok('date '+t[:40],D(t)==a,D(t))
def s(n,g,ora='20:00',e=(),v=False): return dict(cinema=n,giorno=g,ora=ora,etichette=list(e),vos=v)
c.DETTAGLI.clear()
for a,b in [(s('portoastra','2027-01-11'),(9,5)),(s('portoastra','2027-01-12'),(6.5,5)),(s('portoastra','2027-01-15'),(9.5,5)),(s('portoastra','2027-01-16'),(9.5,None)),(s('portoastra','2027-01-17','21:15'),(6.5,None)),(s('portoastra','2026-12-24'),(9.5,None)),
 (s('portoastra','2027-01-15',e=['3D']),(10,None)),(s('portoastra','2027-01-14',e=['3D']),(10,8)),(s('multiastra','2027-01-12'),(4,None)),(s('multiastra','2027-01-15'),(7.5,None)),(s('multiastra','2027-01-14'),(7.5,4.5)),
 (s('rex','2027-01-11',v=True),(6.5,4.5)),(s('rex','2027-01-11'),(6.5,5.5)),(s('rex','2027-01-13',e=['Cineforum']),(7.5,None)),(s('lux','2027-01-13'),(7,6))]:
    ok(f"prezzo {a['cinema']} {a['giorno']}",prezzi.prezzo(a)==b,prezzi.prezzo(a))
A=datetime.now().year
_m=[9e12,{'the beekeeper 2':{'generi':['Azione','Thriller'],'distributori':['Amazon MGM Studios'],'paesi':['USA'],'anno':A},'rose':{'generi':['Drammatico'],'distributori':['Mubi'],'paesi':['Austria','Germania'],'anno':A},
 'ita':{'generi':['Commedia'],'distributori':['Medusa'],'paesi':['Italia','Francia'],'anno':A},'cop':{'generi':[],'distributori':['Walt Disney'],'paesi':['Regno Unito','USA'],'anno':A}}]
for _k,_v in _m[1].items(): c.DETTAGLI['wd3:'+_k]=[9e12,_v]
c.DETTAGLI['wd3:vecchio']=[9e12,{'paesi':["Stati Uniti d'America"],'anno':1968}]
c.DETTAGLI['wd3:recente']=[9e12,{'paesi':['Giappone'],'anno':A-14}]
for k,g,cin,t,a in [('the beekeeper 2',[],[],'',(['grande'],[],['azione','thriller'])),('rose',[],[],'Una vita in campagna.',(['indipendente','tranquillo'],['mondo'],[])),
 ('film mai visto',['Animazione'],['Walt Disney Pictures'],'',(['grande','tranquillo'],[],['animazione','famiglia'])),('x',['Horror','Animazione'],[],'',(['indipendente'],[],['animazione','horror'])),
 ('ita',['Romance'],[],'',(['grande','tranquillo'],['italiano'],['comico','sentimentale'])),('cop',[],[],'',(['grande'],[],[])),
 ('vecchio',['Western'],[],'',(['indipendente','classico'],[],['western'])),('recente',['Mistero','Crime','Storia'],[],'',(['indipendente'],['mondo'],['misterioso','poliziesco','storico'])),
 ('y',['Guerra','Fantascienza','Fantasy','Musical','Noir','Giallo','Documentario'],[],'Un viaggio psichedelico e grottesco di un supereroe',(['indipendente'],[],['documentario','fantascienza','fantasy','giallo','grottesco','guerra','musical','noir','psichedelico','supereroi']))]:
    r=categorie.classifica([k],g,{'trama':t,'case':cin}); ok('categoria '+k,(r['tipi'],r['provenienza'],r['generi'])==a,r)
tutte={*categorie.GENERI}; ok('generi dei ritocchi',all(v.lstrip('-') in tutte for x in categorie.RITOCCHI.values() for v in x.split()))
ok('generi mappati',{*categorie._NOMI_GENERI}<=tutte and {*categorie._PAROLE_GENERI}<=tutte)
ok('generi di Wikidata',categorie._generi_wikidata("film commedia d'azione")=={'commedia','azione'},categorie._generi_wikidata("film commedia d'azione"))
c.DETTAGLI['listino:multiastra']=[9e12,{'intero':7.5,'studenti':4.5}]; ok('promo sparita: martedi prezzo normale',prezzi.prezzo(s('multiastra','2027-01-12'))==(7.5,4.5))
c.DETTAGLI['listino:multiastra']=[9e12,{'intero':7.5,'studenti':4.5,'martedi':4}]; ok('promo presente',prezzi.prezzo(s('multiastra','2027-01-12'))==(4,None))

_v=lambda chi,v:{'mainsnak':{'datavalue':{'value':v}},'qualifiers':{'P447':[{'datavalue':{'value':{'id':chi}}}]}}
ok('voti della critica',categorie._voti({'claims':{'P444':[_v('Q105584','91%'),_v('Q105584','7.8/10'),_v('Q150248','78/100'),_v('Q1822317','2/5'),{'mainsnak':{}}]}})=={'Rotten Tomatoes':91,'Metacritic':78})
_f=lambda k,a=A,t=('indipendente',),g=():{'id':k,'chiavi':[k],'anno':a,'tipi':list(t),'generi':list(g)}
for k,v,p in [('g1',{'Metacritic':80},[]),('g2',{'Rotten Tomatoes':91,'Metacritic':78},["Palma d'oro"]),('g3',{'Metacritic':60},[]),('g4',{'Metacritic':99},[]),('g5',{},[])]: c.DETTAGLI['wd3:'+k]=[9e12,{'voti':v,'premi':p}]
_g=lambda *f:[x['film'] for x in categorie.gemme(f)]
ok('gemme in ordine',_g(_f('g1'),_f('g2'),_f('g3'),_f('g5'))==['g2','g1'])
ok('niente grandi, vecchi o famiglia',_g(_f('g4',t=['grande']),_f('g4',a=A-20),_f('g4',a=None),_f('g4',g=['famiglia']))==[])
categorie.GEMMA='g3'; ok('gemma scelta a mano',_g(_f('g2'),_f('g3'))==['g3','g2']); categorie.GEMMA=''
