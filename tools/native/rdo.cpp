// Makes ASTC data easier to zip: swaps parts of a block for the same bytes of a nearby earlier block when the picture hardly changes.
// Busy areas may change a little more than smooth ones. rdo <file.astx> <out.astx> <lambda>     Builds against the astc-encoder library.
#include "astcenc_internal.h"
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <string>
using namespace std;typedef unsigned char u8;
static float px[4][216];static int NT;
struct Dec{const block_size_descriptor*b;image_block blk;symbolic_compressed_block s;
  bool run(const u8*p,float*o){physical_to_symbolic(*b,p,s);if(s.block_type==SYM_BTYPE_ERROR)return false;decompress_symbolic_block(ASTCENC_PRF_LDR,*b,0,0,0,s,blk);for(int i=0;i<NT;i++){o[i]=blk.data_r[i]*255.f;o[NT+i]=blk.data_g[i]*255.f;o[2*NT+i]=blk.data_b[i]*255.f;o[3*NT+i]=blk.data_a[i]*255.f;}return true;}};
static int num(const string&h,const char*k){size_t a=h.find(string("\"")+k+"\"");return atoi(h.c_str()+h.find(':',a)+1);}
int main(int c,char**v){
  FILE*f=fopen(v[1],"rb");fseek(f,0,2);size_t n=ftell(f);rewind(f);vector<u8>d(n);if(fread(d.data(),1,n,f)!=n)return 1;fclose(f);float lam=atof(v[3]);unsigned hl;memcpy(&hl,d.data(),4);string h((char*)d.data()+4,hl);
  int w=num(h,"w"),H=num(h,"h"),L=num(h,"layers");size_t q=h.find("\"blk\"");q=h.find_first_of("0123456789",q+5);int bx=atoi(h.c_str()+q);q=h.find('x',q);int by=atoi(h.c_str()+q+1);bool cut=c>4&&!strcmp(v[4],"cut");
  static block_size_descriptor B;init_block_size_descriptor(bx,by,1,false,4,1.f,B);NT=bx*by;static Dec D;D.b=&B;D.blk.texel_count=NT;vector<float>base(4*NT),t(4*NT);size_t a=4+hl;double es=0;long ne=0,ch=0;
  static const int SO[][2]={{0,16},{4,12},{6,10},{8,8},{10,6},{12,4},{0,12},{0,10},{0,8},{0,6},{0,4},{3,8},{3,6},{2,4},{4,6},{6,6}};
  for(int m=0;a<n;m++){int W=max(1,w>>m),Y=max(1,H>>m),nx=(W+bx-1)/bx,ny=(Y+by-1)/by;for(int l=0;l<L;l++,a+=size_t(nx)*ny*16){if(a+size_t(nx)*ny*16>n){fprintf(stderr,"size mismatch %s\n",v[1]);return 2;}u8*P=&d[a];long N=long(nx)*ny;if(N<64)continue;
    for(long i=0;i<N;i++){u8*b=P+i*16,best[16];memcpy(best,b,16);if(!D.run(b,base.data()))return 3;float va=0;for(int k=0;k<3;k++){float s=0,s2=0;for(int j=0;j<NT;j++){float x=base[k*NT+j];s+=x;s2+=x*x;}va+=s2/NT-(s/NT)*(s/NT);}va/=3;float sc=1.f/(2.2f+.075f*va);float bj=lam*16*7.6f;long cand[72];int nc=0;for(long k=1;k<=44&&i-k>=0;k++)cand[nc++]=i-k;for(int k=-9;k<=9;k++){long z=i-nx+k;if(z>=0&&z<i-44)cand[nc++]=z;}int bm=(b[0]|b[1]<<8)&2047;bool any=false;
      for(int z=0;z<nc;z++){const u8*e=P+cand[z]*16;bool same=((e[0]|e[1]<<8)&2047)==bm;for(auto&S:SO){if(S[1]<16&&!same)continue;if(S[1]<16&&!memcmp(e+S[0],b+S[0],S[1])&&0)continue;float bits=lam*((16-S[1])*7.6f+21.f+(S[1]<16&&S[0]>0&&S[0]+S[1]<16?2.f:0.f));if(bits>=bj)continue;u8 T[16];memcpy(T,b,16);memcpy(T+S[0],e+S[0],S[1]);if(!D.run(T,t.data()))continue;float er=0,lim=(bj-bits)/sc*NT*4.f;for(int j=0;j<NT&&er<lim;j++){float g=cut?max(base[3*NT+j],t[3*NT+j])/255.f:1.f;float r=t[j]-base[j],gg=t[NT+j]-base[NT+j],bb=t[2*NT+j]-base[2*NT+j],aa=t[3*NT+j]-base[3*NT+j];er+=g*(r*r+gg*gg+bb*bb)*1.3333f+aa*aa*(cut?2.f:1.f);}float J=er/(NT*4.f)*sc+bits;if(J<bj){bj=J;memcpy(best,T,16);any=true;if(er==0&&S[1]==16)goto done;}}}
      done:if(any){D.run(best,t.data());for(int j=0;j<4*NT;j++){float r=t[j]-base[j];es+=r*r;}memcpy(b,best,16);ch++;}ne+=4*NT;}}}
  f=fopen(v[2],"wb");fwrite(d.data(),1,n,f);fclose(f);printf("%s rmse %.2f changed %.0f%%\n",v[1],sqrt(es/max(ne,1L)),100.*ch/(n/16.));return 0;}
