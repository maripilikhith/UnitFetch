export function duration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return 'Duration unknown';
  const n = Math.floor(seconds), h = Math.floor(n / 3600), m = Math.floor(n % 3600 / 60), s = String(n % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2,'0')}:${s}` : `${m}:${s}`;
}
export function bytes(value) {
  if (!Number.isFinite(value) || value <= 0) return '';
  const units = ['B','KB','MB','GB'], i = Math.min(3, Math.floor(Math.log(value)/Math.log(1024)));
  return `${(value/1024**i).toFixed(i > 1 ? 1 : 0)} ${units[i]}`;
}
export function statusLabel(job) {
  return ({queued:'Queued',downloading:'Downloading',processing:'Combining video and audio',complete:'Saved',cancelled:'Cancelled',failed:'Failed',interrupted:'Interrupted'})[job.status] || 'Preparing';
}
export function dateLabel(value) {
  return new Intl.DateTimeFormat(undefined,{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}).format(new Date(value));
}
export function timeLeft(seconds) {
  if(!Number.isFinite(seconds)||seconds<0)return 'Calculating…';
  if(seconds<1)return 'Finishing…';
  const minutes=Math.ceil(seconds/60);
  if(seconds<60)return `${Math.ceil(seconds)} sec`;
  if(minutes<60)return `${minutes} min`;
  return `${Math.floor(minutes/60)} hr ${minutes%60} min`;
}
export function downloadDetails(job) {
  const received=Number.isFinite(job.bytes)&&job.bytes>=0?job.bytes:0;
  const total=Number.isFinite(job.totalBytes)&&job.totalBytes>0?Math.max(received,job.totalBytes):null;
  const estimated=job.totalEstimated?'~':'';
  const progress=Number.isFinite(job.progress)?Math.max(0,Math.min(100,job.progress)):total?Math.min(100,received/total*100):null;
  const processing=job.status==='processing';
  return {
    progress:processing?100:progress,
    percent:processing?'Download finished':progress==null?'Downloading…':`${estimated}${Math.floor(progress)}% downloaded`,
    size:total?`${bytes(received)||'0 B'} / ${estimated}${bytes(total)}`:`${bytes(received)||'0 B'} downloaded · total unknown`,
    remaining:processing?'0 B':total?`${estimated}${bytes(Math.max(0,total-received))||'0 B'}`:'Unknown',
    speed:processing?'—':Number.isFinite(job.speed)&&job.speed>0?`${bytes(job.speed)}/s`:'Measuring…',
    eta:processing?'Combining…':timeLeft(job.eta),
  };
}
