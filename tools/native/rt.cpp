// Offline tools for the asset pipeline: orthographic rasteriser (branch cards, impostors) and a two-level BVH ray tracer
// with alpha-tested leaves (baked sun map, sky visibility, per-vertex tree occlusion). Built as a shared library, driven from Python.
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cfloat>
#include <cstring>
#include <omp.h>
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
struct Tex{const uint8_t*p;int w,h;};
static inline const uint8_t* texel(const Tex&t,float u,float v){int x=(int)floorf(u*t.w)%t.w,y=(int)floorf(v*t.h)%t.h;if(x<0)x+=t.w;if(y<0)y+=t.h;return t.p+4*(y*(size_t)t.w+x);}
extern "C" {
// pos: x,y in pixels, z = height toward the viewer. out: rgba(4), normal(3), z(1) per pixel, nearest surface only.
void raster(int W,int H,const float*pos,const float*nrm,const float*uv,const int32_t*idx,const uint8_t*mat,long nt,const uint8_t**tp,const int*tw,const int*th,int aref,int keep,float*out){
  if(!keep)for(long i=0;i<(long)W*H;i++)out[i*8+7]=-FLT_MAX;
  for(long t=0;t<nt;t++){const int32_t*I=idx+3*t;const float*a=pos+3*(size_t)I[0],*b=pos+3*(size_t)I[1],*c=pos+3*(size_t)I[2];
    float x0=std::min({a[0],b[0],c[0]}),x1=std::max({a[0],b[0],c[0]}),y0=std::min({a[1],b[1],c[1]}),y1=std::max({a[1],b[1],c[1]});
    if(x1<0||y1<0||x0>=W||y0>=H)continue;float ar=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);if(fabsf(ar)<1e-9f)continue;float ia=1/ar;
    int X0=std::max(0,(int)floorf(x0)),X1=std::min(W-1,(int)ceilf(x1)),Y0=std::max(0,(int)floorf(y0)),Y1=std::min(H-1,(int)ceilf(y1));Tex T{tp[mat[t]],tw[mat[t]],th[mat[t]]};
    const float*na=nrm+3*(size_t)I[0],*nb=nrm+3*(size_t)I[1],*nc=nrm+3*(size_t)I[2],*ua=uv+2*(size_t)I[0],*ub=uv+2*(size_t)I[1],*uc=uv+2*(size_t)I[2];
    for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){float px=x+.5f,py=y+.5f;float w1=((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))*ia,w2=((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))*ia,w0=1-w1-w2;if(w0<0||w1<0||w2<0)continue;
      float z=a[2]*w0+b[2]*w1+c[2]*w2;float*o=out+8*((size_t)y*W+x);if(z<=o[7])continue;const uint8_t*q=texel(T,ua[0]*w0+ub[0]*w1+uc[0]*w2,ua[1]*w0+ub[1]*w1+uc[1]*w2);if(q[3]<aref)continue;
      V n{na[0]*w0+nb[0]*w1+nc[0]*w2,na[1]*w0+nb[1]*w1+nc[1]*w2,na[2]*w0+nb[2]*w1+nc[2]*w2};float l=sqrtf(dot(n,n))+1e-9f;if(n.z<0)l=-l;
      o[0]=q[0];o[1]=q[1];o[2]=q[2];o[3]=255;o[4]=n.x/l;o[5]=n.y/l;o[6]=n.z/l;o[7]=z;}}
}
// ---- connected components over shared vertices (vertices must be welded by the caller)
void components(const int32_t*idx,long nt,long nv,int32_t*lab){std::vector<int32_t>p(nv);for(long i=0;i<nv;i++)p[i]=i;auto f=[&](int32_t a){while(p[a]!=a){p[a]=p[p[a]];a=p[a];}return a;};
  for(long t=0;t<nt;t++){int32_t a=f(idx[3*t]),b=f(idx[3*t+1]),c=f(idx[3*t+2]);if(b<a)std::swap(a,b);p[b]=a;c=f(c);a=f(a);if(c<a)std::swap(a,c);p[c]=a;}for(long i=0;i<nv;i++)lab[i]=f(i);}
}
// ---- BVH
struct Node{V lo,hi;int l,n;};// n>0 leaf(first=l) else children l,l+1
struct Bvh{std::vector<Node>nd;std::vector<int>id;
  template<class B>void build(int n,B box){id.resize(n);std::vector<V>lo(n),hi(n),c(n);for(int i=0;i<n;i++){id[i]=i;box(i,lo[i],hi[i]);c[i]=(lo[i]+hi[i])*.5f;}nd.clear();nd.reserve(2*n+2);nd.push_back({});struct S{int nd,a,b;};std::vector<S>st{{0,0,n}};
    while(!st.empty()){S s=st.back();st.pop_back();V l{FLT_MAX,FLT_MAX,FLT_MAX},h{-FLT_MAX,-FLT_MAX,-FLT_MAX},cl=l,ch=h;for(int i=s.a;i<s.b;i++){int k=id[i];l={std::min(l.x,lo[k].x),std::min(l.y,lo[k].y),std::min(l.z,lo[k].z)};h={std::max(h.x,hi[k].x),std::max(h.y,hi[k].y),std::max(h.z,hi[k].z)};cl={std::min(cl.x,c[k].x),std::min(cl.y,c[k].y),std::min(cl.z,c[k].z)};ch={std::max(ch.x,c[k].x),std::max(ch.y,c[k].y),std::max(ch.z,c[k].z)};}
      Node&N=nd[s.nd];N.lo=l;N.hi=h;if(s.b-s.a<=3){N.l=s.a;N.n=s.b-s.a;continue;}V e=ch-cl;int ax=e.x>e.y&&e.x>e.z?0:e.y>e.z?1:2;
      // binned SAH
      const int K=12;float mn=(&cl.x)[ax],ex=(&e.x)[ax];int m=(s.a+s.b)/2;if(ex>1e-9f){struct Bn{V l{FLT_MAX,FLT_MAX,FLT_MAX},h{-FLT_MAX,-FLT_MAX,-FLT_MAX};int n=0;}b[K];auto bi=[&](int k){return std::min(K-1,(int)(((&c[k].x)[ax]-mn)/ex*K));};auto gr=[](Bn&q,V a,V d){q.l={std::min(q.l.x,a.x),std::min(q.l.y,a.y),std::min(q.l.z,a.z)};q.h={std::max(q.h.x,d.x),std::max(q.h.y,d.y),std::max(q.h.z,d.z)};};auto A=[](const Bn&q){if(!q.n)return 0.f;V d=q.h-q.l;return d.x*d.y+d.y*d.z+d.z*d.x;};
        for(int i=s.a;i<s.b;i++){int q=bi(id[i]);gr(b[q],lo[id[i]],hi[id[i]]);b[q].n++;}float R[K];{Bn r;for(int i=K-1;i>0;i--){if(b[i].n)gr(r,b[i].l,b[i].h);r.n+=b[i].n;R[i]=A(r)*r.n;}}Bn L;float best=FLT_MAX;int bs=1;for(int i=1;i<K;i++){if(b[i-1].n)gr(L,b[i-1].l,b[i-1].h);L.n+=b[i-1].n;float C=A(L)*L.n+R[i];if(C<best&&L.n&&L.n<s.b-s.a){best=C;bs=i;}}
        auto it=std::partition(id.begin()+s.a,id.begin()+s.b,[&](int k){return bi(k)<bs;});m=it-id.begin();}
      if(m<=s.a||m>=s.b){m=(s.a+s.b)/2;std::nth_element(id.begin()+s.a,id.begin()+m,id.begin()+s.b,[&](int a,int d){return(&c[a].x)[ax]<(&c[d].x)[ax];});}
      int L=nd.size();nd[s.nd].l=L;nd[s.nd].n=0;nd.push_back({});nd.push_back({});st.push_back({L,s.a,m});st.push_back({L+1,m,s.b});}}
};
struct Mesh{std::vector<V>p;std::vector<float>uv;std::vector<int32_t>ix;std::vector<uint8_t>mt;std::vector<Tex>tx;Bvh b;};
struct Inst{int m;float f[12],inv[12];V lo,hi;};
struct Scene{std::vector<Inst>in;Bvh b;};
static std::vector<Mesh*>M;static std::vector<Scene*>S;
static inline bool box(const Node&n,V o,V i,float tm,float&t0){float a=(n.lo.x-o.x)*i.x,b=(n.hi.x-o.x)*i.x,c=(n.lo.y-o.y)*i.y,d=(n.hi.y-o.y)*i.y,e=(n.lo.z-o.z)*i.z,f=(n.hi.z-o.z)*i.z;float lo=std::max({std::min(a,b),std::min(c,d),std::min(e,f),0.f}),hi=std::min({std::max(a,b),std::max(c,d),std::max(e,f),tm});t0=lo;return lo<=hi;}
static inline V safe(V d){auto g=[](float v){return 1/(fabsf(v)<1e-9f?(v<0?-1e-9f:1e-9f):v);};return{g(d.x),g(d.y),g(d.z)};}
static bool hitMesh(const Mesh&m,V o,V d,float&tm,bool any){V iv=safe(d);int st[64],sp=0;st[sp++]=0;bool h=false;float t0;while(sp){const Node&n=m.b.nd[st[--sp]];if(!box(n,o,iv,tm,t0))continue;if(n.n){for(int k=0;k<n.n;k++){int t=m.b.id[n.l+k];const int32_t*I=&m.ix[3*t];V a=m.p[I[0]],e1=m.p[I[1]]-a,e2=m.p[I[2]]-a,p=cross(d,e2);float dt=dot(e1,p);if(fabsf(dt)<1e-12f)continue;float id=1/dt;V s=o-a;float u=dot(s,p)*id;if(u<0||u>1)continue;V q=cross(s,e1);float v=dot(d,q)*id;if(v<0||u+v>1)continue;float T=dot(e2,q)*id;if(T<=1e-4f||T>=tm)continue;
        const Tex&x=m.tx[m.mt[t]];if(x.p){float w=1-u-v;const float*A=&m.uv[2*I[0]],*B=&m.uv[2*I[1]],*C=&m.uv[2*I[2]];if(texel(x,A[0]*w+B[0]*u+C[0]*v,A[1]*w+B[1]*u+C[1]*v)[3]<110)continue;}tm=T;h=true;if(any)return true;}}
    else{float a,b;bool ha=box(m.b.nd[n.l],o,iv,tm,a),hb=box(m.b.nd[n.l+1],o,iv,tm,b);if(ha&&hb){if(a<b){st[sp++]=n.l+1;st[sp++]=n.l;}else{st[sp++]=n.l;st[sp++]=n.l+1;}}else if(ha)st[sp++]=n.l;else if(hb)st[sp++]=n.l+1;}}return h;}
static bool hitScene(const Scene&s,V o,V d,float&tm,bool any){V iv=safe(d);int st[64],sp=0;st[sp++]=0;bool h=false;float t0;while(sp){const Node&n=s.b.nd[st[--sp]];if(!box(n,o,iv,tm,t0))continue;if(n.n){for(int k=0;k<n.n;k++){const Inst&q=s.in[s.b.id[n.l+k]];const float*f=q.inv;V O{f[0]*o.x+f[1]*o.y+f[2]*o.z+f[3],f[4]*o.x+f[5]*o.y+f[6]*o.z+f[7],f[8]*o.x+f[9]*o.y+f[10]*o.z+f[11]},D{f[0]*d.x+f[1]*d.y+f[2]*d.z,f[4]*d.x+f[5]*d.y+f[6]*d.z,f[8]*d.x+f[9]*d.y+f[10]*d.z};if(hitMesh(*M[q.m],O,D,tm,any)){h=true;if(any)return true;}}}else{st[sp++]=n.l;st[sp++]=n.l+1;}}return h;}
extern "C" {
int mesh_new(const float*p,const float*uv,long nv,const int32_t*ix,const uint8_t*mt,long nt,const uint8_t**tp,const int*tw,const int*th,int nx){Mesh*m=new Mesh;m->p.assign((V*)p,(V*)p+nv);m->uv.assign(uv,uv+2*nv);m->ix.assign(ix,ix+3*nt);m->mt.assign(mt,mt+nt);for(int i=0;i<nx;i++)m->tx.push_back({tp[i],tw[i],th[i]});
  m->b.build(nt,[&](int i,V&l,V&h){V a=m->p[ix[3*i]],b=m->p[ix[3*i+1]],c=m->p[ix[3*i+2]];l={std::min({a.x,b.x,c.x}),std::min({a.y,b.y,c.y}),std::min({a.z,b.z,c.z})};h={std::max({a.x,b.x,c.x}),std::max({a.y,b.y,c.y}),std::max({a.z,b.z,c.z})};});M.push_back(m);return M.size()-1;}
int scene_new(const int32_t*mid,const float*f,int n){Scene*s=new Scene;for(int i=0;i<n;i++){Inst q;q.m=mid[i];memcpy(q.f,f+12*i,48);const float*a=q.f;float c00=a[5]*a[10]-a[6]*a[9],c01=a[2]*a[9]-a[1]*a[10],c02=a[1]*a[6]-a[2]*a[5],D=a[0]*c00+a[4]*c01+a[8]*c02,k=1/D;float*v=q.inv;v[0]=c00*k;v[1]=c01*k;v[2]=c02*k;v[4]=(a[6]*a[8]-a[4]*a[10])*k;v[5]=(a[0]*a[10]-a[2]*a[8])*k;v[6]=(a[2]*a[4]-a[0]*a[6])*k;v[8]=(a[4]*a[9]-a[5]*a[8])*k;v[9]=(a[1]*a[8]-a[0]*a[9])*k;v[10]=(a[0]*a[5]-a[1]*a[4])*k;for(int r=0;r<3;r++)v[r*4+3]=-(v[r*4]*a[3]+v[r*4+1]*a[7]+v[r*4+2]*a[11]);
    const Node&b=M[q.m]->b.nd[0];q.lo={FLT_MAX,FLT_MAX,FLT_MAX};q.hi={-FLT_MAX,-FLT_MAX,-FLT_MAX};for(int e=0;e<8;e++){V p{e&1?b.hi.x:b.lo.x,e&2?b.hi.y:b.lo.y,e&4?b.hi.z:b.lo.z};V w{a[0]*p.x+a[1]*p.y+a[2]*p.z+a[3],a[4]*p.x+a[5]*p.y+a[6]*p.z+a[7],a[8]*p.x+a[9]*p.y+a[10]*p.z+a[11]};q.lo={std::min(q.lo.x,w.x),std::min(q.lo.y,w.y),std::min(q.lo.z,w.z)};q.hi={std::max(q.hi.x,w.x),std::max(q.hi.y,w.y),std::max(q.hi.z,w.z)};}s->in.push_back(q);}
  s->b.build(n,[&](int i,V&l,V&h){l=s->in[i].lo;h=s->in[i].hi;});S.push_back(s);return S.size()-1;}
// first=1: distance to nearest hit (or tmax). first=0: 1 when unoccluded.
void trace(int sc,const float*o,const float*d,const float*tmax,long n,int first,float*out){const Scene&s=*S[sc];
#pragma omp parallel for schedule(dynamic,2048)
  for(long i=0;i<n;i++){float t=tmax[i];bool h=hitScene(s,{o[3*i],o[3*i+1],o[3*i+2]},{d[3*i],d[3*i+1],d[3*i+2]},t,!first);out[i]=first?t:(h?0.f:1.f);}}
// sky visibility: cosine-weighted hemisphere, k rays per point, deterministic
void sky(int sc,const float*o,const float*nr,long n,int k,float tmax,float*out){const Scene&s=*S[sc];
#pragma omp parallel for schedule(dynamic,512)
  for(long i=0;i<n;i++){uint32_t r=i*2654435761u+12345;auto rn=[&]{r^=r<<13;r^=r>>17;r^=r<<5;return(r>>8)*(1.f/16777216);};V N{nr[3*i],nr[3*i+1],nr[3*i+2]},T=fabsf(N.y)<.9f?V{0,1,0}:V{1,0,0},B=cross(N,T);B=B*(1/sqrtf(dot(B,B)));T=cross(B,N);float a=0,r0=rn(),r1=rn();
    for(int j=0;j<k;j++){float u=(j+r0)/k,v=fmodf(j*.618034f+r1,1.f)*6.2831853f,q=sqrtf(u),z=sqrtf(1-u);V d=T*(q*cosf(v))+B*(q*sinf(v))+N*z;if(d.y<.02f)d.y=.02f;float t=tmax;if(!hitScene(s,{o[3*i],o[3*i+1],o[3*i+2]},d,t,true))a+=1;}out[i]=a/k;}}
// per-vertex directional self visibility as first-order SH (4 floats)
void vissh(int sc,const float*o,const float*nr,long n,int k,float tmax,float bias,float*out){const Scene&s=*S[sc];
#pragma omp parallel for schedule(dynamic,256)
  for(long i=0;i<n;i++){float c[4]={0,0,0,0};for(int j=0;j<k;j++){float z=1-2*(j+.5f)/k,q=sqrtf(1-z*z),v=j*2.399963f+i*.7f;V d{q*cosf(v),z,q*sinf(v)};V O{o[3*i]+d.x*bias,o[3*i+1]+d.y*bias,o[3*i+2]+d.z*bias};float t=tmax;if(!hitScene(s,O,d,t,true)){c[0]+=1;c[1]+=3*d.x;c[2]+=3*d.y;c[3]+=3*d.z;}}for(int j=0;j<4;j++)out[4*i+j]=c[j]/k;}}
}
