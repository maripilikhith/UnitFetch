"""Aggregate sequential video/audio progress without treating one track as the whole file."""
import math

def positive(value):
    return value if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0 else None

def track_sizes(formats,selector):
    lookup={str(f.get('format_id')):f for f in formats}
    result=[]
    for identifier in selector.split('+'):
        item=lookup.get(identifier,{})
        exact=positive(item.get('filesize'));estimate=positive(item.get('filesize_approx'))
        result.append({'id':identifier,'total':exact or estimate,'estimated':exact is None})
    return result

class Progress:
    def __init__(self,selector,seeds=()):
        self.tracks={identifier:{'bytes':0,'total':None,'estimated':True,'finished':False} for identifier in selector.split('+')}
        for seed in seeds:
            if seed.get('id') in self.tracks:
                self.tracks[seed['id']].update(total=positive(seed.get('total')),estimated=bool(seed.get('estimated',True)))

    def update(self,event):
        identifier=str(event.get('info_dict',{}).get('format_id',''))
        if identifier not in self.tracks:return self.snapshot()
        track=self.tracks[identifier]
        received=positive(event.get('downloaded_bytes')) or 0
        track['bytes']=max(track['bytes'],received)
        exact=positive(event.get('total_bytes'));estimate=positive(event.get('total_bytes_estimate'))
        if exact:track.update(total=exact,estimated=False)
        elif estimate and track['estimated']:track['total']=estimate
        if event.get('status')=='finished':
            track.update(bytes=received,total=received,estimated=False,finished=True)
        if track['total'] is not None and track['bytes']>track['total']:
            # A low estimate must not claim the whole track has finished.
            track.update(total=track['bytes'],estimated=True)
        return self.snapshot(positive(event.get('speed')) if event.get('status')!='finished' else None)

    def snapshot(self,speed=None):
        tracks=list(self.tracks.values());received=sum(t['bytes'] for t in tracks)
        known=all(t['total'] is not None for t in tracks)
        total=sum(t['total'] for t in tracks) if known else None
        finished=sum(t['finished'] for t in tracks)
        remaining=max(0,total-received) if total is not None else None
        percent=min(100 if finished==len(tracks) else 99.9,received/total*100) if total else None
        return {'bytes':received,'totalBytes':total,'remainingBytes':remaining,
                'totalEstimated':any(t['estimated'] for t in tracks),'progress':percent,
                'speed':speed,'eta':remaining/speed if speed and remaining is not None else None,
                'tracksComplete':finished,'trackCount':len(tracks)}
