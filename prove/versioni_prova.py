import sys; sys.path[:0]=[sys.argv[1],sys.argv[1]+'/android/app/src/main/python']
import versioni as v, cinema, json
def ok(n,x): print('OK ' if x else 'NO ',n)
B='https://github.com/Zande903/Cinedove/releases/download/'
R=lambda t,l=B+'x/Cinedove.apk':{'tag_name':t,'assets':[{'browser_download_url':l}]}
for t,a,x in [('v1.2','1.1',1),('1.10','1.9',1),('v2','1.1',1),('v1.1','1.1',0),('1.0','1.1',0),('1.1.0','1.1',0),('beta','1.1',0),('1.2','',0)]: ok(f'{t} su {a}',bool(v.scegli(R(t),a))==bool(x))
ok('la versione dev non arriva a chi ha la pubblica',v.scegli(R('9','https://github.com/Zande903/Cinema-Padova/releases/download/v9/x.apk'),'1.3') is None)
ok('link estraneo',v.scegli(R('9','https://github.com/altro/x/releases/download/a.apk'),'1.1') is None)
ok('senza apk',v.scegli({'tag_name':'9','assets':[]},'1.1') is None)
v.installata='1.1'; n=[0]
def giu(*a,**k): n[0]+=1; raise OSError('rete')
cinema._apri=giu; v.controlla(); v.controlla(); ok('senza rete riprova',n[0]==2 and v.nuova() is None)
def su(*a,**k): n[0]+=1; return json.dumps(R('v1.2'))
cinema._apri=su; v.controlla(); v.controlla(); ok('trovata, una sola richiesta',n[0]==3 and v.nuova()['versione']=='1.2')
