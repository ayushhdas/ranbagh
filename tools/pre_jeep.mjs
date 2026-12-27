// Flattens the jeep GLB into raw arrays for pack_jeep.py. Mirrored on z: forward becomes -z and the driver sits on the right, as in India.
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import fs from 'fs';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);const d=await io.read('/var/tmp/r/jeep/jeepb.glb');const P=[];
for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m)continue;const t=n.getWorldMatrix(),p=m.listPrimitives()[0],a=k=>{const A=p.getAttribute(k),o=[],v=[];for(let i=0;i<A.getCount();i++){A.getElement(i,v);o.push(...v)}return o};
const pos=a('POSITION'),nrm=a('NORMAL'),uv=a('TEXCOORD_0');for(let i=0;i<pos.length;i+=3){const[x,y,z]=pos.slice(i,i+3),[a1,b1,c1]=nrm.slice(i,i+3);for(let k=0;k<3;k++){pos[i+k]=t[k]*x+t[4+k]*y+t[8+k]*z+t[12+k];nrm[i+k]=t[k]*a1+t[4+k]*b1+t[8+k]*c1}pos[i+2]*=-1;nrm[i+2]*=-1}
const idx=Array.from(p.getIndices().getArray());for(let i=0;i<idx.length;i+=3)[idx[i+1],idx[i+2]]=[idx[i+2],idx[i+1]];P.push({name:n.getName(),mat:p.getMaterial().getName(),piv:[t[12],t[13],-t[14]],pos,nrm,uv,idx})}
fs.writeFileSync('/var/tmp/r/work/jeep.json',JSON.stringify(P));
