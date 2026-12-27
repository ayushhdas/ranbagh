// Converts older specular-gloss materials so every tool here can read them. node tools/mr.mjs in.glb out.glb
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {metalRough} from '@gltf-transform/functions';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);for(let i=2;i<process.argv.length;i+=2){const d=await io.read(process.argv[i]);await d.transform(metalRough());await io.write(process.argv[i+1],d);console.log(process.argv[i+1])}
