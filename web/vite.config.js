import { defineConfig } from 'vite';
import { resolve } from 'node:path';
import { createReadStream } from 'node:fs';
const assets = resolve(import.meta.dirname, '../assets');
const types={'.glb':'model/gltf-binary','.json':'application/json','.ttf':'font/ttf','.mp3':'audio/mpeg','.wav':'audio/wav','.ogg':'audio/ogg'};
import { extname } from 'node:path';
function assetMiddleware(req,res,next){
  if(!req.url.startsWith('/assets/')) return next();
  const file=resolve(assets, '.'+decodeURIComponent(req.url.split('?')[0].slice(7)));
  if(!file.startsWith(assets+'/')&&!file.startsWith(assets+'\\')){res.writeHead(403);return res.end();}
  res.setHeader('Content-Type',types[extname(file)]||'application/octet-stream');
  const stream=createReadStream(file);stream.on('error',()=>{res.statusCode=404;res.end();});stream.pipe(res);
}
export default defineConfig({plugins:[{name:'original-assets',configureServer(s){s.middlewares.use(assetMiddleware);},configurePreviewServer(s){s.middlewares.use(assetMiddleware);}}],server:{port:5173,strictPort:true,proxy:{'/ws':{target:'ws://127.0.0.1:8787',ws:true}}},build:{chunkSizeWarningLimit:650}});
