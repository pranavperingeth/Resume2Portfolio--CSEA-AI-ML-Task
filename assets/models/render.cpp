// Signed distance models for the portfolio illustrations.
// Compile with c++ -std=c++17 -O3 render.cpp -o /tmp/render
// Run from this directory with /tmp/render | python3 bake.py
// The output stream contains square RGBA frames in bake.py order.
#include <cmath>
#include <cstdlib>
#include <algorithm>
#include <cstdio>
using namespace std;
struct V{double x,y,z;
V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
V operator*(double a)const{return{x*a,y*a,z*a};}
double dot(V b){return x*b.x+y*b.y+z*b.z;}
double len(){return sqrt(dot(*this));}
V unit(){return *this*(1/len());}
};
double turn=0;
int k,m; // template index and material selected by the last distance query
void rot(double&x,double&y,double a){double t=x*cos(a)-y*sin(a);y=x*sin(a)+y*cos(a);x=t;}
double box(double x,double y,double z,double a,double b,double c,double r){
x=abs(x)-a+r;y=abs(y)-b+r;z=abs(z)-c+r;
return min(0.,max({x,y,z}))+V{max(x,0.),max(y,0.),max(z,0.)}.len()-r;}
double rep(double x,double s,int n){return x-s*clamp(round(x/s),-double(n),double(n));}
double d(V p){
double x=p.x,y=p.y,z=p.z;m=0;
// Rotate the geometry before tracing each view. Axial parts rotate
// about their hub. The other sculptures turn about the vertical axis.
rot(x,z,turn*.46);
if(k==4) p={x,y,z};
rot(x,y,-.14);rot(y,z,k==2?.55:-.51);rot(x,z,.68);
if(k==2 || k==10 || k==11) rot(x,y,turn*.7);
// CSE — beveled voxel array
if(!k){
double i=round(x/.82),j=round(y/.82),l=round(z/.82);
m=(abs(i+j+l)==1)?1:0;
return box(rep(x,.82,1),rep(y,.82,1),rep(z,.82,1),.376,.376,.376,.062);}
// EEE — toroidal core and winding
if(k==1){
rot(x,y,.5);
double a=atan2(y,x),u=hypot(x,y)-1.08;
double b=hypot(hypot(u,z)-.43,0.)-.045;
double t=atan2(z,u)-a*36;
double wire=hypot(hypot(u,z)-.56,sin(t*.5)*.34)-.079;
m=b<wire;return min(b,wire);}
// Mechanical — perforated gear and hub
if(k==2){
double r=hypot(x,y),a=atan2(y,x);
double b=max(max(r-1.29,.65-r),abs(z)-.28);
rot(x,y,-round(a*2.228169)*.448799);
double h=min(b,box(x-1.36,y,z,.22,.145,.28,.03));
h=max(h,.132-hypot(x-.975,y));
return min(h,max(max(r-.76,.55-r),abs(z)-.39))-.035;}
// Ball and stick study, with material contrast between the bonds and atoms.
if(k==4){
    double atoms=p.len()-.57, bonds=3;
    for(V axis : {V{1,1,1}, V{-1,-1,1}, V{1,-1,-1}, V{-1,1,-1}}){
        V dir=axis.unit();
        atoms=min(atoms,(p+dir*(-1.36)).len()-.38);
        bonds=min(bonds,(p+dir*(-clamp(p.dot(dir),0.,1.36))).len()-.105);
    }
    m=bonds<atoms;
    return min(atoms,bonds);
}
// Conical reaction vessel with an open neck, lip and liquid meniscus.
if(k==5){
    rot(y,z,.32);
    double r=hypot(x,z);
    double wall=max(abs(max(r-.42,(r+.58*y-.66)*.865))-.048,abs(y)-1.35);
    double rim=hypot(r-.45,y-1.35)-.09;
    double fill=max((r+.58*y-.66)*.865,abs(y+.78)-.57);
    m=fill<min(wall,rim);
    return min({wall,rim,fill});
}
// Double helix and base pairs
if(k==6){
    rot(x,y,.41);
    rot(x,z,y*2.7);
    double rail=hypot(abs(x)-.7,z)-.125;
    double rung=hypot(rep(y,.265,5),z)-.065;
    m=rung<rail;
    return max(abs(y)-1.54,min(rail,max(abs(x)-.7,rung)))*.36;
}
// Crystal unit cells
if(k==7){
    double a=rep(x,.94,1),b=rep(y,.94,1),c=rep(z,.94,1);
    double atoms=V{a,b,c}.len()-.225;
    double rods=max(min({hypot(a,b),hypot(b,c),hypot(a,c)})-.052,max({abs(x),abs(y),abs(z)})-.94);
    m=rods<atoms;
    return min(atoms,rods);
}
// Staggered towers with recessed glazing
if(k==8){
    double result=4;
    for(int i=-1;i<=1;i++){
        double u=x-i*.8,v=z-i*.24,h=i==0?1.48:i<0?.9:.48;
        double core=box(u,y-(h-1.3)/2,v,.32,(h+1.3)/2,.5,.03);
        double slab=max(box(u,rep(y,.19,8),v,.385,.042,.57,.018),max(y-h,-1.3-y));
        if(min(core,slab)<result){result=min(core,slab);m=core<slab;}
    }
    return result;
}
// Through arch bridge
if(k==9){
    rot(x,z,-.31);
    double deck=box(x,y+.38,z,1.78,.095,.51,.03);
    double arch=hypot(abs(z)-.45,(y-.65+.47*x*x)*.56)-.069;
    double ties=max(hypot(rep(x,.22,7),abs(z)-.45)-.028,max(-.38-y,y-.65+.47*x*x));
    m=ties<min(arch,deck);
    return min({max(arch,abs(x)-1.55),ties,deck,box(abs(x)-1.41,y+.7,z,.13,.36,.48,.04)})*.68;
}
// Turbine blades, spinner and shroud
if(k==10){
    double r=hypot(x,y),a=atan2(y,x);
    double casing=hypot(r-1.5,z)-.105;
    rot(x,y,-round(a*2.387324)*.418879);
    rot(y,z,.65);
    double blade=box(x-.85,y,z,.64,.26,.048,.045);
    double hub=V{x,y,z*.7}.len()-.43;
    m=blade<min(hub,casing);
    return min({blade,hub,casing});
}
// Ball bearing
if(k==11){
    double r=hypot(x,y),a=atan2(y,x);
    double race=max(abs(abs(r-1)-.45)-.11,abs(z)-.24)-.04;
    rot(x,y,-round(a*1.59155)*.6283185);
    double bearing=V{x-1,y,z}.len()-.289;
    m=race<bearing;
    return min(race,bearing);
}
// Satellite panels and antenna
if(k==12){
    rot(x,z,-.4);
    double panel=box(abs(x)-1.12,y,z,.653,.07,.49,.025);
    double cells=box(rep(abs(x)-1.12,.32,1),y-.075,rep(z,.31,1),.15,.035,.143,.01);
    double body=box(x,y,z,.48,.52,.5,.088);
    double dish=max(abs(V{x,y-1.43,z}.len()-.79)-.046,y-.92);
    double pole=max(hypot(x,z)-.055,abs(y-.74)-.46);
    m=cells<min(panel,body);
    return min({panel,cells,body,dish,pole});
}
// Signal spectrum, sampled along the horizontal axis
if(k==13){
    rot(x,z,-.42);
    double u=rep(x,.21,7),i=x-u;
    double height=.36+(.75+.38*cos(i*7))*(1-.39*abs(i));
    m=abs(i)>.9;
    return box(u,y,z,.078,height,.16,.072);
}
// Precessing nested rings
if(k==14){
    double best=p.len()-.47;
    for(int i=0;i<3;i++){
        rot(y,z,.85);rot(x,y,.46);
        double ring=hypot(hypot(x,y)-(.83+.37*i),z)-.105;
        if(ring<best){best=ring;m=i==1;}
    }
    return best;
}
// Trefoil: two strands exchange places on each pass around the torus.
if(k==15){
    double a=atan2(y,x)*1.5;
    double u=hypot(x,y)-1.01;
    rot(u,z,a);
    return (hypot(abs(u)-.49,z)-.21)*.38;
}
// Undulating sheet of parallel fins
if(k==16){
    double u=rep(z,.135,9);
    double wave=y-.51*sin(2.5*x+1.6*(z-u));
    return box(x,wave,u,1.34,.38,.038,.028)*.53;
}
// Suspended layers
if(k==17){
    m=abs(y)<.48;
    return box(x,rep(y,.76,1),z,1.25,.144,1.18,.095);
}
// Faceted cut stone
if(k==18){
    double a=atan2(z,x);
    rot(x,z,-round(a*1.59155)*.6283185);
    return max({x-1.39,y-1.05,(x-.83*y-1.19)*.72,(x+.79*y-1.58)*.74})-.025;
}
// Folded radial bloom
if(k==19){
    double a=atan2(y,x);
    rot(x,y,-round(a*1.909859)*.5235988);
    rot(y,z,.66);
    return (V{(x-.91)*.47,y,z*2.8}.len()-.365)*.35;
}
// ECE — mirrored package and leads
x=abs(x);z=abs(z);if(x<z)swap(x,z);
double b=min(box(x,y,z,1.17,.21,1.17,.07),box(x,y-.25,z,.84,.12,.84,.04));
double pin=box(x-1.34,y+.07,rep(z,.17,5),.22,.045,.045,.02);
m=b<pin&&y<.24;return min(b,pin);}
void frame(int size){
double scale=(k>=4?195.:(k==1?184.:212.))*size/960.;
for(int j=0;j<size;j++)for(int i=0;i<size;i++){
V p{(i-size/2)/scale,(size/2-j)/scale,4};double h;
for(int s=0;s<260;s++){h=d(p);if(h<.0002||p.z< -3)break;p.z-=h*(k==1?.32:1);}
if(h>.001){fwrite("\0\0\0\0",1,4,stdout);continue;}
int dark=m;
V n=V{d(p+V{.0001,0,0})-h,d(p+V{0,.0001,0})-h,d(p+V{0,0,.0001})-h}.unit();
V r=n*(2*n.z)+V{0,0,-1};
double ao=1;for(double a:{.05,.15,.45})ao-=.26*(1-d(p+n*a)/a);
double light=.46+.36*n.y-.22*n.x+.14*n.z+.14*r.y;
double spec=pow(abs(r.y*.87-r.x*.49),12)+.6*pow(abs(r.x),24)+.6*pow(1-abs(n.z),4);
V colors[]={{.14,1,.75},{1,.56,.13},{.44,.69,1},{.72,.42,1},
{.19,.9,1},{.39,1,.63},{1,.47,.72},{.68,.77,1},
{.85,.82,.72},{1,.52,.28},{.67,.87,1},{1,.79,.4},
{.49,.7,1},{.48,.97,.77},{.73,.6,1},{1,.51,.29},
{.22,.77,1},{.51,.72,1},{.39,.99,.84},{1,.51,.71}};
V c=(colors[k]*(light*(dark?.32:1))+V{1,1,1}*(spec*.87+.08*light))*ao;
for(double a:{c.x,c.y,c.z,1.})putchar(clamp(a*255,0.,255.));
}}

int main(int argc, char** argv){
    if(argc==1) {
        for(k=0;k<20;k++) frame(960);
        return 0;
    }
    if(argc!=4) return 1;
    k=atoi(argv[1]);
    int count=atoi(argv[2]), size=atoi(argv[3]);
    if(k<0 || k>=20 || count<2 || size<1) return 1;
    for(int i=0;i<count;i++){
        turn=-cos(3.141592653589793*i/(count-1));
        frame(size);
    }
}
