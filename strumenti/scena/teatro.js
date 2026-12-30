/* Il teatro: un palco vero in 3D, illuminato con luce simulata e poi "dipinto" a campiture.
   teatro(tela, {w,h,sala,base,scala,colori}) disegna una volta sola: e' un'immagine ferma, non pesa mentre si usa l'app. */
const TEATRO = (() => {
const VS = `#version 300 es
in vec2 a;void main(){gl_Position=vec4(a,0.,1.);}`;
const COM = `#version 300 es
precision highp float;precision highp int;
uniform vec2 res;uniform float sd;
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p,float k){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)+k*.137);q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
vec2 r2(float k){return fract(h22(gl_FragCoord.xy,k)+sd*vec2(.7548777,.5698403));}
float no(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*no(p);p=p*2.03+7.1;a*=.5;}return s;}
`;
const SCENA = COM + `
layout(location=0) out vec4 oE;layout(location=1) out vec4 oA;layout(location=2) out vec4 oS;
uniform float Hu,base,sala,alta,env,terra; // altezza in unita', bordo basso, 0 casa 1 sala, altezza mantovana
uniform vec3 tenda,ca,cb,cm;            // velluto, colori del film
uniform vec4 quadro;                    // la scheda come schermo: centro y, mezza larghezza, mezza altezza, forza
uniform vec4 ins;uniform vec3 occhio;                    // dove sta Ciaki, per la mappa ambiente
const float D=6.,CH=2.3,ZF=2.3;
float orlo(float y){ // fin dove arriva la tenda, dal bordo dello schermo
  float t=1.42,su=y-t;
  float c=su>0.?mix(.20,.66,1.-exp(-su*su*.42-su*.10)):mix(.20,.34,1.-exp(-su*su*2.6));
  float s=su>0.?mix(.10,.235,1.-exp(-su*su*.5)):mix(.10,.165,1.-exp(-su*su*2.6));
  return mix(c,s,sala);}
float piega(float s,float y,float k){ // tubi di stoffa rotondi con gole strette
  float f=s*k+.34*sin(s*k*.83+1.3)+.10*sin(y*1.7+s*5.);
  float q=abs(fract(f)-.5)*2.;float tubo=sqrt(max(1.-q*q*.97,0.));
  float g=fract(f*2.+.23*sin(y*1.3));float fine=sqrt(max(1.-pow(abs(g-.5)*2.,2.),0.));
  return tubo*(.70+.16*sin(floor(f)*2.7))+fine*.18;}
const float ZT=0.;
vec2 tende(vec3 p){ // distanza, id: 1 velluto 2 oro
  float a=1.12-abs(p.x);float e=orlo(p.y)+.12;float s=a/e;          // s=0 fuori, 1 orlo
  float lat=sign(p.x);float t=1.42+.05*s;
  float nodo=exp(-pow((p.y-t)/.16,2.));
  float am=mix(.105,.05,nodo)*smoothstep(0.,.35,p.y+.35);
  float pan=.10*exp(-pow((p.y-t-.34)/.26,2.))*(1.-sala*.4)*smoothstep(1.05,.5,s);     // la stoffa che si gonfia sopra il cordone
  float z=ZT+.10-pan-am*piega(s,p.y+lat*.7,mix(6.5,4.6,sala))-.012*fb(p.xy*vec2(9.,2.)+lat*9.);
  float dz=z-p.z;float bordo=(a-e);
  float r=.045;vec2 w=vec2(bordo+r,max(dz,p.z-z-.05)+r);
  float d=min(max(w.x,w.y),0.)+length(max(w,0.))-r;
  d=max(d,-(p.y+.0));
  float id=1.;
  // cordone e nappa
  float yc=t-.075*s*(1.-s)*4.-.02;vec2 c=vec2(p.y-yc,p.z-(z-.012));
  float tw=.006*sin((p.x*lat*1.+p.y*.6)*190.);
  float co=max(length(c)-.026-tw,bordo-.012);if(co<d){d=co;id=2.;}
  vec3 n=vec3(abs(p.x)-(1.12-e*.80),p.y-(t-.09),p.z-(z*0.-.10));
  float tz=length(n*vec3(1.,.9,1.))-.042;float fr=length(n.xz)-(.040+.02*smoothstep(-.05,-.30,n.y))-.004*sin(atan(n.x,n.z)*16.);
  fr=max(fr,abs(n.y+.17)-.13);tz=min(tz,fr*.8);tz=min(tz,max(length(n.xz)-.010,abs(n.y-.05)-.06));
  if(tz<d){d=tz;id=2.;}
  return vec2(d,id);}
float festa(float x,out float u,out float k){ // tre festoni
  float c=x/.74+.5;k=floor(c);u=(c-k)*2.-1.;return k;}
vec2 mantovana(vec3 p){
  float top=Hu-base+.35;float u,k;festa(p.x,u,k);
  float sag=.30*alta+.05;float ym=Hu-base-alta; // punto piu' basso
  float giu=ym+sag*u*u*.92;
  float t=(top-p.y)/(top-giu);
  float w=1.-u*u;float gonf=sqrt(max(w,0.));
  // pieghe a catenaria che si raccolgono ai capi
  float f=pow(max(t,0.),1.15)*(7.4+.6*sin(k*2.))+.16*sin(u*2.4+k*2.1)+.35*t*sin(u*1.3+k*4.);
  float q=abs(fract(f)-.5)*2.;float tubo=sqrt(max(1.-q*q*.96,0.));
  float z=-.20-.13*gonf*smoothstep(-.1,.85,t)-(.050+.016*sin(floor(f)*2.3))*tubo*(.40+.60*gonf)-.008*fb(p.xy*vec2(3.,11.));
  float dz=max(z-p.z,p.z-z-.06),b=giu-p.y;
  vec2 v=vec2(b+.03,dz+.03);float d=min(max(v.x,v.y),0.)+length(max(v,0.))-.03;float id=1.;
  // frangia dorata
  float fz=z+.012;float fd=max(max(p.y-giu-.018,giu-.075-.006*sin(p.x*260.)-p.y),abs(p.z-fz)-.014-.005*sin(p.x*330.+2.*sin(p.y*40.)));
  if(fd<d){d=fd;id=2.;}
  float gc=max(length(vec2(p.y-giu-.012,p.z-z+.012))-.016-.004*sin(p.x*170.+p.y*90.),0.-1.);if(gc<d){d=gc;id=2.;}
  // code verticali fra un festone e l'altro
  float xc=(k+step(0.,u)-.5)*.74;float x=p.x-xc;float lu=ym-.10*alta+.02;float la=.085+.05*smoothstep(top,lu,p.y);
  float cz=-.34-.03*sqrt(max(1.-pow(abs(fract(x*17.+.5)-.5)*2.,2.),0.))-.03*sqrt(max(1.-x*x/la/la,0.));
  float ta=lu+.10*alta*abs(sin(x*26.));vec2 j=vec2(max(abs(x)-la,ta-p.y)+.015,max(cz-p.z,p.z-cz-.04)+.015);
  float jd=min(max(j.x,j.y),0.)+length(max(j,0.))-.015;if(jd<d){d=jd;id=1.;}
  float jf=max(max(abs(x)-la,abs(p.y-ta+.012)-.022),abs(p.z-cz)-.012);if(jf<d){d=jf;id=2.;}
  return vec2(d,id);}
float fondo(vec3 p){ // il telo in fondo al palco
  float f=p.x*2.1+.2*sin(p.x*3.1)+.05*sin(p.y);float q=abs(fract(f)-.5)*2.;return ZF-.17*sqrt(max(1.-q*q*.95,0.))-.03*sin(p.x*21.)-p.z;}
float quinte(vec3 p){ // quinte a meta' palco
  float a=abs(p.x)-(mix(.74,.86,sala)+.03*sin(p.y*1.3));float f=p.x*7.;float z=1.15-.06*abs(sin(f*1.6));
  return max(-a,abs(p.z-z)-.03);}
vec2 mondo(vec3 p){
  vec2 r=vec2(fondo(p)*.8,3.);
  float q=quinte(p);if(q<r.x)r=vec2(q,3.);
  float o=orlo(p.y);if(p.z<.7){vec2 t=tende(p);if(t.x<r.x)r=t;}else r.x=min(r.x,max(p.z-.6,.05));
  if(p.y>Hu-base-alta-.6){vec2 m=mantovana(p);if(m.x<r.x)r=m;}else r.x=min(r.x,max(Hu-base-alta-.2-p.y,.05));
  float g=p.y;if(p.z<terra)g=max(p.y,terra-p.z);if(g<r.x)r=vec2(g,4.);
  return r;}
float di(vec3 p){return mondo(p).x;}
vec3 nn(vec3 p,float s){vec2 e=vec2(s,-s);return normalize(e.xyy*di(p+e.xyy)+e.yyx*di(p+e.yyx)+e.yxy*di(p+e.yxy)+e.xxx*di(p+e.xxx));}
bool marcia(vec3 o,vec3 d,float mx,int n,out float t){t=.0;for(int i=0;i<n;i++){float h=di(o+d*t);if(h<.0012+.0002*t){return true;}t+=h*.5;if(t>mx)return false;}return t<mx;}
float omb(vec3 p,vec3 l,float m){float t=.02;for(int i=0;i<46;i++){float h=di(p+l*t);if(h<.0014)return 0.;t+=clamp(h*.62,.010,.22);if(t>m)break;}return 1.;}
vec3 emi(vec3 n,vec2 r){float a=6.2832*r.x,z=2.*r.y-1.,s=sqrt(max(1.-z*z,0.));return normalize(n+.998*vec3(s*cos(a),s*sin(a),z));}
vec3 colore(vec3 p,float id,out float ve){ve=0.;
  if(id<1.5){ve=1.;return tenda*(.86+.28*fb(p.xy*vec2(5.,1.4)));}
  if(id<2.5){ve=.0;return vec3(.78,.50,.17)*(.8+.35*no(vec2(p.x*210.,p.y*14.)));}
  if(id<3.5){ve=.6;return mix(mix(tenda,vec3(.12,.155,.25),.74),cm*.42+.012,sala*.8)*(.9+.2*fb(p.xy*2.));}
  if(p.z<terra+.004&&p.y<-.004)return vec3(.13,.06,.045);
  float w=.205;float i=floor(p.x/w);float zz=p.z+h1(vec2(i,3.))*2.;float j=floor(zz/1.7);float fx=fract(p.x/w),fz=fract(zz/1.7);
  float g=smoothstep(.0,.035,fx)*smoothstep(1.,.965,fx)*smoothstep(0.,.006,fz);
  vec3 c=mix(vec3(.235,.105,.055),vec3(.33,.155,.080),h1(vec2(i,j)));
  c*=.72+.5*fb(vec2(p.x*38.+i*7.,p.z*2.2+j));c=mix(c,vec3(.15,.065,.045),.4*smoothstep(.55,.75,fb(vec2(p.x*9.+i,p.z*1.1))));
  return c*(.22+.78*g);}
const vec3 CALDA=vec3(1.30,.93,.58),FREDDA=vec3(.34,.42,1.05);
vec3 faro(vec3 p,vec3 n,float lat){ // i due fari dagli angoli alti
  vec2 r=r2(5.+lat)-.5;vec3 S=vec3(lat*1.25+r.x*.10,Hu-base-.15,-1.55+r.y*.10);
  vec3 M=mix(vec3(0.,.25,-.42),vec3(0.,1.7,.5),sala);vec3 l=S-p;float e=length(l);l/=e;float nl=max(dot(n,l),0.);if(nl<.001)return vec3(0.);
  float co=dot(-l,normalize(M-S));float k=mix(smoothstep(.9835,.9925,co),smoothstep(.93,.985,co),sala);k+=.030*smoothstep(.80,.97,co);if(k<.002)return vec3(0.);
  return CALDA*mix(vec3(1.),ca*1.1+.25,sala*.6)*k*nl*mix(2.7,.32,sala)*omb(p+n*.012,l,e-.2);}
vec3 chiave(vec3 p,vec3 n){ // luce larga e calda dalla platea, radente: fa leggere le pieghe
  vec2 r=r2(9.)-.5;vec3 l=normalize(vec3(-.80+r.x*.10,.62+r.y*.10,-.62));float nl=max(dot(n,l),0.);if(nl<.001)return vec3(0.);
  float su=smoothstep(-.3,2.6,p.y);return vec3(1.20,.86,.62)*nl*mix(.22,.22,sala)*mix(.75,.62,su)*smoothstep(1.6,.0,p.z)*omb(p+n*.012,l,2.2);}
vec3 dietro(vec3 p,vec3 n){ // controluce freddo dal fondo palco
  vec2 r=r2(11.)-.5;vec3 S=vec3(.7+r.x*.3,3.9,1.75);vec3 l=S-p;float e=length(l);l/=e;float nl=max(dot(n,l),0.);if(nl<.001)return vec3(0.);
  return mix(FREDDA,cb*.9+.12,sala)*nl*mix(1.05,.5,sala)/(e*e+2.)*2.*omb(p+n*.012,l,e-.3);}
vec3 lampade(vec3 p,vec3 n){ // le luci di ribalta, dal basso
  if(p.y<.02&&p.z<terra+.03)return vec3(0.);vec3 E=vec3(0.);float k=r2(13.).x;vec3 S=vec3((floor(k*9.)-4.)*.25,.05,terra+.05);vec3 l=S-p;float e=dot(l,l);float ll=sqrt(e);l/=ll;
  float nl=max(dot(n,l)*.9+.1,0.);return vec3(1.35,.70,.28)*nl*.085/(e+.10);}
vec3 schermo(vec3 p,vec3 n){ // la scheda e' lo schermo: butta i colori del film su palco e tende
  if(quadro.w<.01)return vec3(0.);vec2 r=r2(15.)*2.-1.;vec3 S=vec3(r.x*quadro.y,quadro.x+r.y*quadro.z,.55);vec3 l=S-p;float e=dot(l,l);float ll=sqrt(e);l/=ll;
  float nl=max(dot(n,l),0.);if(nl<.001)return vec3(0.);vec3 c=mix(ca,mix(cb,ca,.4),smoothstep(-.4,.8,-r.y));
  return c*quadro.w*nl*(.35+.65*abs(l.z))*.64/(e+.35)*omb(p+n*.012,l,ll-.05);}
vec3 lampadine(vec3 p,vec3 n){ // l'insegna: la luce esce dalle lampadine, lungo la cornice
  if(ins.w<.01||p.y<ins.x-1.9)return vec3(0.);vec2 r=r2(17.);float a=ins.y/(ins.y+ins.z),s=r.y<.5?-1.:1.;vec2 q=r.x<a?vec2((r.x/a*2.-1.)*ins.y,s*ins.z):vec2(s*ins.y,((r.x-a)/(1.-a)*2.-1.)*ins.z);
  vec3 S=vec3(q.x*.9,CH+(q.y+ins.x-CH)*.9,-.62);vec3 l=S-p;float e=dot(l,l);float ll=sqrt(e);l/=ll;float nl=max(dot(n,l),0.);if(nl<.001)return vec3(0.);
  return vec3(1.40,.80,.34)*ins.w*nl/(e+.045)*omb(p+n*.012,l,ll-.05);}
vec3 cielo(vec3 g){ // quel che arriva dalla platea buia
  return mix(vec3(.030,.030,.085),vec3(.085,.055,.055),smoothstep(-.2,.9,g.y))*mix(1.,.9,sala)*(.5+.5*smoothstep(.3,-.6,g.z));}
vec3 luci(vec3 p,vec3 n){return faro(p,n,-1.)+faro(p,n,1.)+chiave(p,n)+dietro(p,n)+lampade(p,n)+schermo(p,n)+lampadine(p,n);}
vec3 vista(vec3 o,vec3 d,out float t){ // un rimbalzo gia' illuminato
  if(marcia(o,d,7.,60,t)){vec3 q=o+d*t;float id=mondo(q).y;vec3 m=nn(q,.004);float v;return colore(q,id,v)*(luci(q,m)+cielo(m)*.8);}return cielo(d);}
void main(){
  vec3 o,d;
  if(env>.5){vec2 u=gl_FragCoord.xy/res;float a=(u.x*2.-1.)*3.14159,b=(u.y-.5)*3.14159;d=vec3(sin(a)*cos(b),sin(b),-cos(a)*cos(b));o=occhio;float t;vec3 c=vista(o,d,t);
    vec3 S1=normalize(vec3(-1.25,Hu-base-.15,-1.55)-o),S2=S1*vec3(-1.,1.,1.);c+=CALDA*(1.-sala)*3.*(smoothstep(.93,.99,dot(d,S1))+smoothstep(.93,.99,dot(d,S2)));
    oE=vec4(c,1.);oA=vec4(0.);oS=vec4(0.);return;}
  vec2 uv=(gl_FragCoord.xy+r2(1.)-.5)/res;vec3 S=vec3(uv.x*2.-1.,uv.y*Hu-base,0.);o=vec3(0.,CH,-D);d=normalize(S-o);
  float t0=(-2.-o.z)/d.z,t;o+=d*t0;bool ok=marcia(o,d,9.,230,t);vec3 p=o+d*t;vec2 m=mondo(p);vec3 n=nn(p,.0016);float ve;vec3 al=colore(p,m.y,ve);
  float fr=pow(1.-max(dot(n,-d),0.),3.);
  vec3 E=luci(p,n);
  vec3 G=vec3(0.);for(int j=0;j<2;j++){vec3 g=emi(n,r2(21.+float(j)));float s;G+=vista(p+n*.012,g,s);}E+=G*.5;
  vec3 sp=vec3(0.);
  if(m.y>3.5&&p.y>-.01){vec3 rd=reflect(d,vec3(0.,1.,0.));vec2 r=r2(31.)-.5;rd=normalize(rd+vec3(r.x*.055,r.y*.10,0.));float s;vec3 R;
     vec3 q=p+vec3(0.,.004,0.);R=vista(q,rd,s);
     if(quadro.w>.01&&rd.z>0.){float k=(.55-q.z)/rd.z;vec3 h=q+rd*k;if(k>0.&&k<s&&abs(h.x)<quadro.y&&abs(h.y-quadro.x)<quadro.z)R=mix(cb,ca,smoothstep(-.6,.8,(h.y-quadro.x)/quadro.z))*1.5*quadro.w;}
     sp=R*(.10+.62*pow(1.-abs(d.y),4.));}
  if(m.y>1.5&&m.y<2.5){vec3 rd=reflect(d,n);float s;sp=vista(p+n*.012,rd,s)*vec3(1.,.72,.36)*.9;}
  if(ve>0.)sp+=fr*E*mix(tenda,vec3(1.,.62,.55),.35)*.42*ve;            // il pelo del velluto prende luce di taglio
  float fg=(m.y<2.5)?1.:0.;float prof=clamp((p.z+1.)/3.4,0.,1.);
  if(m.y>3.5&&p.z<terra+.01){E*=.55;}
  oE=vec4(E,fg);oA=vec4(al,prof);oS=vec4(sp,m.y/8.);}
`;
/* dalla luce vera alle campiture: il chiaroscuro si raccoglie in pochi toni col bordo mosso dal pennello */
const TINTE = COM + `
out vec4 O;uniform sampler2D tE,tA,tS;uniform float sala,Hu,base,cel;uniform vec3 cm,cb,ca;
void main(){ivec2 i=ivec2(gl_FragCoord.xy);vec4 E=texelFetch(tE,i,0),A=texelFetch(tA,i,0),S=texelFetch(tS,i,0);vec2 u=gl_FragCoord.xy/res;
  float L=dot(E.rgb,vec3(.3,.55,.15));vec3 k=E.rgb/max(L,1e-3);float x=L/(L+.20);
  vec2 q=vec2(u.x*2.,u.y*Hu);float id=S.a*8.;vec2 di=id>3.5?vec2(26.,7.):vec2(24.,5.);
  float br=(fb(q*di)-.47)*.13+(no(q*vec2(120.,26.))-.5)*.035;float y=x+br;
  float s=.028;float b=.055+.13*smoothstep(.10-s,.10+s,y)+.17*smoothstep(.25-s,.25+s,y)+.19*smoothstep(.42-s,.42+s,y)+.17*smoothstep(.58-s,.58+s,y)+.14*smoothstep(.73-s,.73+s,y);
  x=mix(x,b,cel);L=.20*x/max(1.-x,.08);
  vec3 ombra=mix(vec3(.64,.72,1.08),cb*.8+vec3(.25,.22,.42),sala*.6),luce=vec3(1.10,.99,.80);
  float w=smoothstep(.12,.55,x);vec3 t=mix(ombra,luce,w);k=mix(vec3(1.),k,mix(.55,.85,w));
  vec3 al=A.rgb;al=mix(al,al*al*1.6+al*.25,(1.-w)*.35);
  vec3 c=al*k*t*L*2.5+S.rgb*mix(.8,1.,w);
  c+=vec3(.007,.005,.018)*(1.-w)*(id<3.5?1.:.4);                                     // l'ombra non e' mai nera
  float fo=A.a*A.a;vec3 aria=mix(vec3(.028,.026,.085),cm*.10+cb*.03+.004,sala)*(.45+.75*smoothstep(0.,.7,u.y));
  c=mix(c,aria,fo*mix(.50,.42,sala)*(1.-E.a));                                        // la profondita' si apre nell'aria
  O=vec4(c,E.a);}`;
/* Kuwahara a otto spicchi: la pennellata */
const PENNELLO = COM + `
out vec4 O;uniform sampler2D im;uniform float raggio;
void main(){vec2 px=1./res,u=gl_FragCoord.xy*px;vec4 m[8];vec3 v[8];for(int i=0;i<8;i++){m[i]=vec4(0.);v[i]=vec3(0.);}float ma=0.,mw=0.;
  int R=int(raggio);for(int y=-R;y<=R;y++)for(int x=-R;x<=R;x++){vec2 p=vec2(x,y);float l=length(p)/raggio;if(l>1.)continue;vec4 q=texture(im,u+p*px);vec3 c=q.rgb/(q.rgb+1.);float g=exp(-l*l*2.2);
    float a=atan(p.y,p.x)/6.28318*8.+8.;int k=int(floor(a))%8;float f=fract(a);if(x==0&&y==0){for(int i=0;i<8;i++){m[i]+=vec4(c,1.)*g*.6;v[i]+=c*c*g*.6;}ma+=q.a*2.;mw+=2.;continue;}
    m[k]+=vec4(c,1.)*g;v[k]+=c*c*g;int k2=f>.5?(k+1)%8:(k+7)%8;float h=g*abs(f-.5);m[k2]+=vec4(c,1.)*h;v[k2]+=c*c*h;if(l<.36){ma+=q.a;mw+=1.;}}
  vec4 s=vec4(0.);for(int i=0;i<8;i++){vec3 a=m[i].rgb/m[i].w;vec3 b=abs(v[i]/m[i].w-a*a);float w=1./(1.+pow(6000.*dot(b,vec3(1.)),4.));s+=vec4(a,1.)*(w+1e-7);}
  vec3 c=s.rgb/s.w;O=vec4(c/(1.-min(c,.97)),ma/mw);}`;
/* luce nell'aria e colore finale */
const FINE = COM + `
out vec4 O;uniform sampler2D im;uniform float sala,Hu,base,solo;uniform vec3 ca,cm;uniform vec4 quadro;
float cono(vec2 p,vec2 a,vec2 b,float r0,float r1){vec2 d=b-a;float l=length(d);d/=l;float t=dot(p-a,d),h=dot(p-a,vec2(-d.y,d.x));float r=mix(r0,r1,t/l);float bo=.018+.05*t/l;
  return smoothstep(r+bo*2.,r-bo*3.,abs(h))*smoothstep(l*1.25,l*.75,t)*step(-.1,t)*(.35+.65*exp(-t*.42));}
vec3 aces(vec3 x){return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 u=gl_FragCoord.xy/res;vec4 q=texture(im,u);vec3 c=q.rgb;vec2 p=vec2(u.x*2.-1.,u.y*Hu-base);
  float al=(fb(p*vec2(3.,1.4)+3.)*.7+.65);float yT=Hu-base+.05;
  vec2 M=mix(vec2(0.,.10),vec2(0.,1.5),sala);float r1=mix(.52,.75,sala);
  float f=cono(p,vec2(-1.18,yT),M,.03,r1)+cono(p,vec2(1.18,yT),M,.03,r1);
  c+=mix(vec3(1.,.74,.47),ca*.7+.25,sala*.7)*f*al*mix(.050,.018,sala);
  if(quadro.w>.01){vec2 e=max(abs(p-vec2(0.,quadro.x))-quadro.yz,0.);c+=mix(ca,cm,.3)*quadro.w*.10*exp(-length(e)*4.2);}
  c*=1.-.30*dot((u-.5)*vec2(1.,1.15),(u-.5)*vec2(1.,1.15))*2.;
  c=aces(c*1.18);c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,.93);c=pow(max(c,0.),vec3(1./2.2));
  c*=.985+.03*no(gl_FragCoord.xy*vec2(.33,.12))+.02*(no(gl_FragCoord.xy*.9)-.5);                 // grana della tela
  c+=(h1(gl_FragCoord.xy)-.5)/255.;
  float a=solo>.5?smoothstep(.35,.65,q.a):1.;O=vec4(clamp(c,0.,1.)*a,a);}`;
/* l'insegna: cornice di metallo smaltato, lampadine, lettere in rilievo; ogni punto somma la luce di tutte le lampadine */
const INSEGNA = COM + `
out vec4 O;uniform sampler2D tx;uniform vec4 mis;uniform float orlo_; // mezza larghezza, mezza altezza, spessore cornice, raggio lampadina
float rr(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
vec2 lamp(int i){vec2 c=mis.xy-mis.z*.5;const int N=9;if(i<N)return vec2(mix(-c.x,c.x,float(i)/float(N-1)),c.y);if(i<2*N)return vec2(mix(-c.x,c.x,float(i-N)/float(N-1)),-c.y);return vec2(i==2*N?-c.x:c.x,0.);}
float let_(vec2 p){vec2 u=p/(mis.xy*2.)+.5;return texture(tx,u).r;}
float letS(vec2 p){float s=0.;for(int i=0;i<12;i++){float a=float(i)*2.4,r=sqrt(float(i)+.5)*.34;s+=let_(p+vec2(cos(a),sin(a))*r);}return s/12.;}
float alt(vec2 p){float o=-rr(p,mis.xy,4.),d=rr(p,mis.xy-mis.z,2.5);
  float h=3.2*smoothstep(0.,2.6,o)-1.0*smoothstep(1.2,2.2,o)*smoothstep(4.4,3.4,o)-3.8*smoothstep(1.,-1.6,d)+.8*smoothstep(3.0,2.,d)*smoothstep(.4,1.4,d);
  for(int i=0;i<20;i++){float r=length(p-lamp(i));h+=.9*smoothstep(mis.w+2.4,mis.w+1.6,r)-1.6*smoothstep(mis.w+1.0,mis.w+.2,r);}
  h+=1.5*letS(p)*step(d,0.);h+=(fb(p*.9)-.5)*.22*step(0.,d);return h;}
void main(){vec2 p=(gl_FragCoord.xy/res-.5)*2.*(mis.xy+orlo_);float o=rr(p,mis.xy,4.),px=2.*(mis.x+orlo_)/res.x;vec3 L=vec3(0.);
  float a=smoothstep(px*.7,-px*.7,o);vec3 c=vec3(0.);
  if(o<1.){vec2 e=vec2(.18,0.);float h=alt(p);vec3 n=normalize(vec3(alt(p-e.xy)-alt(p+e.xy),alt(p-e.yx)-alt(p+e.yx),.36));
    float d=rr(p,mis.xy-mis.z,2.5);float le=letS(p)*step(d,0.);
    vec3 al;float sp=.35,ru=26.;
    if(d>0.){al=pow(vec3(.70,.105,.085),vec3(2.2))*1.25;float us=fb(p*vec2(.32,.42)+3.)*.6+fb(p*1.7)*.4;float bo=smoothstep(3.6,.3,-o)+smoothstep(2.2,.2,d)*.8;
      al*=.70+.6*fb(p*.22+9.);float gr=smoothstep(.605,.64,us+bo*.10);al=mix(al,vec3(.26,.150,.075),gr*.85);gr=smoothstep(.665,.69,us+bo*.10);al=mix(al,vec3(.05,.030,.024),gr);
      float fi=smoothstep(.5,.2,abs(d-1.9))+smoothstep(.45,.2,abs(o+2.9));al=mix(al,vec3(.68,.43,.17),fi*.85);sp=.55;}
    else{al=vec3(.0085,.0050,.0056)*(.8+.5*fb(p*.35));sp=.32;ru=14.;}
    al=mix(al,vec3(.95,.80,.50),smoothstep(.35,.65,le));if(le>.5)ru=9.;
    float ao=1.;for(int k=1;k<4;k++){float s=0.;for(int j=0;j<8;j++){float w=float(j)*.785+float(k);s+=max(alt(p+vec2(cos(w),sin(w))*float(k)*1.3)-h,0.);}ao-=s*.034/float(k);}ao=clamp(ao,.12,1.);
    vec3 E=vec3(0.),S=vec3(0.);for(int i=0;i<20;i++){vec2 b=lamp(i);vec3 l=vec3(b-p,5.6-h*.55);float q=dot(l,l);l/=sqrt(q);float nl=max(dot(n,l),0.);
      float om=1.;if(d<0.){vec2 v=normalize(b-p);float x=0.;for(int k=1;k<7;k++){x=max(x,alt(p+v*float(k)*1.1)-h-l.z/max(length(l.xy),.01)*float(k)*1.1);}om=1.-.75*smoothstep(0.,1.2,x);}
      float f=(.93+.14*h1(vec2(float(i),4.)))/(q+26.);E+=nl*f*om;S+=pow(max(dot(n,normalize(l+vec3(0.,0.,1.))),0.),ru)*f*om;}
    vec3 W=vec3(1.55,.86,.36);c=al*W*E*74.*ao+W*S*sp*7.*ao+al*vec3(.10,.09,.16)*(.6+.8*max(n.y,0.));
    c+=smoothstep(.45,.8,le)*vec3(1.,.72,.34)*(.20+.62*pow(clamp(abs(p.y+2.)/14.,0.,1.),2.)+.10*fb(p*.5));}   // le lettere sono opaline, appena accese
  float al_=a;vec3 gl=vec3(0.);
  for(int i=0;i<20;i++){vec2 v=p-lamp(i);float r=length(v),f=.93+.14*h1(vec2(float(i),4.));
    float so=smoothstep(mis.w+1.2,mis.w+.4,r)*smoothstep(mis.w-.7,mis.w,r);c=mix(c,vec3(.10,.052,.022)*(1.+v.y*.14),so*.92);
    float z=sqrt(max(1.-r*r/(mis.w*mis.w),0.));float bu=smoothstep(mis.w+px*.6,mis.w-px*.6,r);
    vec3 ve=mix(vec3(.80,.24,.035),vec3(1.45,.80,.27),pow(z,1.1));ve+=vec3(5.,3.5,1.7)*exp(-dot(v*vec2(1.,.8),v*vec2(1.,.8))*.62);ve+=vec3(1.5)*smoothstep(.75,.3,length(v-vec2(-1.2,1.5)));
    c=mix(c,ve*f,bu);al_=max(al_,bu);
    gl+=vec3(1.2,.60,.20)*f*(.17*exp(-r*r*.012)+.050*exp(-r*.10));}
  c+=gl*.55*a;vec3 fu=gl*(1.-a)*smoothstep(orlo_,orlo_*.25,max(o,0.));
  vec3 x=c*1.05;x=clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);x=pow(x,vec3(1./2.2));fu=pow(max(fu*.55,0.),vec3(1./1.6))*.75;
  O=vec4(x*al_+fu*(1.-al_),al_);}`;
let cv, g, P = {};
function avvia() {
  cv = document.createElement("canvas"); g = cv.getContext("webgl2", { premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false });
  if (!g || !(g.getExtension("EXT_color_buffer_float") || g.getExtension("EXT_color_buffer_half_float"))) throw new Error("niente WebGL2");
  g.getExtension("OES_texture_float_linear");
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  for (const [n, s] of Object.entries({ SCENA, TINTE, PENNELLO, FINE, INSEGNA })) {
    const p = g.createProgram();
    for (const [t, x] of [[g.VERTEX_SHADER, VS], [g.FRAGMENT_SHADER, s]]) { const h = g.createShader(t); g.shaderSource(h, x); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS)) throw new Error(n + " " + g.getShaderInfoLog(h)); g.attachShader(p, h); }
    g.bindAttribLocation(p, 0, "a"); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(n + g.getProgramInfoLog(p)); P[n] = p;
  }
}
const tex = (w, h) => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA16F, w, h, 0, g.RGBA, g.HALF_FLOAT, null);
  for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); return t; };
const fbo = ts => { const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); ts.forEach((t, i) => g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0 + i, g.TEXTURE_2D, t, 0)); g.drawBuffers(ts.map((_, i) => g.COLOR_ATTACHMENT0 + i)); return f; };
function passa(n, f, w, h, u, ts = {}) {
  g.useProgram(P[n]); g.bindFramebuffer(g.FRAMEBUFFER, f); g.viewport(0, 0, w, h);
  for (const [k, v] of Object.entries({ res: [w, h], ...u })) { const l = g.getUniformLocation(P[n], k); if (l) Array.isArray(v) ? g["uniform" + v.length + "f"](l, ...v) : g.uniform1f(l, v); }
  Object.entries(ts).forEach(([k, t], i) => { g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, t); g.uniform1i(g.getUniformLocation(P[n], k), i); });
  g.drawArrays(g.TRIANGLES, 0, 3);
}
const SH_K = d => [.282095, .488603 * d[1], .488603 * d[2], .488603 * d[0], 1.092548 * d[0] * d[1], 1.092548 * d[1] * d[2], .315392 * (3 * d[2] * d[2] - 1), 1.092548 * d[0] * d[2], .546274 * (d[0] * d[0] - d[1] * d[1])];
/* o: {w,h (punti schermo), scala, sala, base, alta, passate, tenda, ca, cb, cm, quadro, occhio, cel, raggio, terra} */
async function disegna(o, fuori, davanti) {
  if (!cv) avvia();
  const W = Math.round(o.w * o.scala), H = Math.round(o.h * o.scala); cv.width = W; cv.height = H;
  const u = { Hu: 2 * o.h / o.w, base: o.base, sala: o.sala, alta: o.alta, tenda: o.tenda, ca: o.ca, cb: o.cb, cm: o.cm, quadro: o.quadro, ins: o.ins || [0, 0, 0, 0], occhio: o.occhio, env: 0, cel: o.cel ?? .72, terra: o.terra ?? -1.1 };
  const t = [tex(W, H), tex(W, H), tex(W, H)], F = fbo(t), t1 = tex(W, H), f1 = fbo([t1]), t2 = tex(W, H), f2 = fbo([t2]);
  g.bindFramebuffer(g.FRAMEBUFFER, F); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT);
  g.enable(g.BLEND); g.enable(g.SCISSOR_TEST); g.blendColor(0, 0, 0, 1 / o.passate); g.blendFunc(g.CONSTANT_ALPHA, g.ONE);
  const B = Math.ceil(H / 4);
  for (let i = 0; i < o.passate; i++) { for (let b = 0; b < 4; b++) { g.scissor(0, b * B, W, B); passa("SCENA", F, W, H, { ...u, sd: i }); g.flush(); } g.finish(); await new Promise(r => setTimeout(r)); window.passo = [o.sala, i, g.getError(), Math.round(performance.now())]; }
  g.disable(g.BLEND); g.disable(g.SCISSOR_TEST);
  passa("TINTE", f1, W, H, u, { tE: t[0], tA: t[1], tS: t[2] });
  passa("PENNELLO", f2, W, H, { raggio: (o.raggio ?? 2) * o.scala }, { im: t1 });
  for (const [c, solo] of [[fuori, 0], [davanti, 1]]) if (c) { passa("FINE", null, W, H, { ...u, solo }, { im: t2 }); c.width = W; c.height = H; c.getContext("2d").drawImage(cv, 0, 0); }
  // la mappa ambiente vista da Ciaki, ridotta a nove numeri per colore
  const ew = 64, eh = 32, et = [tex(ew, eh), tex(ew, eh), tex(ew, eh)], ef = fbo(et); g.clear(g.COLOR_BUFFER_BIT); g.enable(g.BLEND); g.blendColor(0, 0, 0, 1 / 24);
  for (let i = 0; i < 24; i++) passa("SCENA", ef, ew, eh, { ...u, env: 1, sd: i });
  g.disable(g.BLEND); g.readBuffer(g.COLOR_ATTACHMENT0); const px = new Float32Array(ew * eh * 4); g.readPixels(0, 0, ew, eh, g.RGBA, g.FLOAT, px);
  const sh = Array.from({ length: 9 }, () => [0, 0, 0]);
  for (let y = 0; y < eh; y++) for (let x = 0; x < ew; x++) { const a = ((x + .5) / ew * 2 - 1) * Math.PI, b = ((y + .5) / eh - .5) * Math.PI, d = [Math.sin(a) * Math.cos(b), Math.sin(b), -Math.cos(a) * Math.cos(b)], k = SH_K(d), da = 2 * Math.PI / ew * Math.PI / eh * Math.cos(b), n = (y * ew + x) * 4;
    for (let i = 0; i < 9; i++) for (let c = 0; c < 3; c++) sh[i][c] += px[n + c] * k[i] * da; }
  for (const x of [...t, t1, t2, ...et]) g.deleteTexture(x); for (const x of [F, f1, f2, ef]) g.deleteFramebuffer(x);
  return sh;
}
/* l'insegna si disegna una volta: w,h in punti, orlo per l'alone */
function insegna(w, h, orlo, scala, tracciato) {
  if (!cv) avvia();
  const l = document.createElement("canvas"); l.width = w * 6; l.height = h * 6; const x = l.getContext("2d"); x.fillStyle = "#000"; x.fillRect(0, 0, l.width, l.height); x.fillStyle = "#fff";
  const k = Math.min(w * .70 / 746, h * .475 / 146) * 6; x.translate(l.width / 2 - 373 * k, l.height / 2 - 34 * k); x.scale(k, k); for (const d of tracciato) x.fill(new Path2D(d));
  const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, true); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, l); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, false);
  for (const [a, b] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, a, b);
  const W = Math.round((w + 2 * orlo) * scala), H = Math.round((h + 2 * orlo) * scala); cv.width = W; cv.height = H; g.disable(g.BLEND);
  passa("INSEGNA", null, W, H, { mis: [w / 2, h / 2, 13, 3.9], orlo_: orlo, sd: 0 }, { tx: t });
  const c = document.createElement("canvas"); c.width = W; c.height = H; c.getContext("2d").drawImage(cv, 0, 0); return c;
}
return { disegna, insegna };
})();
