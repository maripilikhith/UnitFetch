import {readFile,writeFile} from 'node:fs/promises';
import * as library from '../UniFetch/vendor/engine.js';
import {remuxTracks} from '../UniFetch/engine/remux.js';
const [video,audio,output,extension]=process.argv.slice(2);
const blob=await remuxTracks(library,new Blob([await readFile(video)]),new Blob([await readFile(audio)]),extension);
const input=new library.Input({formats:[library.MP4,library.WEBM],source:new library.BlobSource(blob)});
try {
 const videoTrack=await input.getPrimaryVideoTrack(),audioTrack=await input.getPrimaryAudioTrack();
 if(!videoTrack||!audioTrack)throw new Error('Missing output track');
 const durations=await Promise.all([videoTrack.computeDuration(),audioTrack.computeDuration()]);
 console.log(JSON.stringify({duration:Math.min(...durations),bytes:blob.size}));
}finally{input.dispose();}
await writeFile(output,new Uint8Array(await blob.arrayBuffer()));
