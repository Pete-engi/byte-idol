from pathlib import Path
import json,hashlib,statistics
here=Path(__file__).resolve().parent
root=here.parent
bank=json.loads((root/'singers.json').read_text())
def voice(name):
    if name not in bank:raise ValueError('Choose a registered Byte Idol singer')
    return root/'Singers'/name/'Voice.wav'
def get_profile(name):
    audio=voice(name)
    profile=json.loads((audio.parent/'SoulX.json').read_text())
    if profile['digest']!=hashlib.sha256(audio.read_bytes()).hexdigest():
        raise ValueError('Singer recording changed. Run Singing/profiles.py to align the new voice.')
    return profile
def install(folder,name,octave='Auto'):
    profile=get_profile(name)
    score=json.loads((folder/'score.json').read_text())
    target=json.loads((folder/'target.json').read_text())
    pitches=[m for s in target for w,a,b,m in s['words'] if m>0]
    middle=statistics.median(pitches)
    register={'Miles':54,'Reed':53,'Kai':53,'June':62}.get(name.split()[0],profile['median'])
    shift=min((0,-12,12),key=lambda v:abs(middle+v-register)) if octave=='Auto' else int(octave)
    if shift not in [-12,0,12]:raise ValueError('Expected an octave shift')
    score.update(prompt=profile['prompt'],singer=name,octave=shift)
    (folder/'prompt.json').write_text(json.dumps(profile['notes'],indent=1))
    (folder/'score.json').write_text(json.dumps(score,indent=2))
    print(name,'reference MIDI',profile['median'],'guide',middle,'shift',shift,flush=True)
