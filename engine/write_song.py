from pathlib import Path
import sys,json,re,os
os.environ['HF_HUB_OFFLINE']='1'
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
path=Path(sys.argv[1])
j=json.loads(path.read_text(encoding='utf-8-sig'))
model=Path(__file__).parent/'writer'
tok=AutoTokenizer.from_pretrained(model,local_files_only=True)
torch.manual_seed(j['seed'])
net=AutoModelForCausalLM.from_pretrained(model,dtype=torch.bfloat16,local_files_only=True).to('cuda')
secs=j['seconds']
sections=['Verse 1','Chorus','Verse 2','Bridge'] if secs>=115 else ['Verse 1','Chorus'] if secs>=32 else ['Chorus']
n=8 if secs>=175 else 6 if secs>=130 else 4
form='\n'.join(f'[{s}]' for s in sections)
brief="""Write original singable lyrics for the user's song idea. Use English unless requested otherwise.
Give only these sections in order with the exact bracketed labels. No title, notes, line counts or markdown.
Each line should fit one or two bars, 5 to 10 syllables. Use natural conversational language, concrete details, internal rhyme and a specific setting.
Tell a story that changes in verse two. Make the chorus a catchy repeated phrase with a twist. Avoid generic imagery about echoes, shadows, neon or stars. Never mention the production instructions.
"""+form
brief+="""
Stay in the same point of view throughout. Default to I singing to you. Use objects and actions instead of explaining feelings. No strained rhymes or invented words. Sing the key image from the prompt in the first two lines of the hook. For example, for an unrelated song about missing a brother while cooking, a chorus might go:
I still set a plate for two
Fork on the left like you told me to
I eat mine standing up
Yours goes cold like it always does
Do not use any of these lines or images. Use four lines in each section. Spell numbers in words. Do not use artist names, abbreviations, stage directions or unusual spellings."""
messages=[dict(role='system',content=brief),dict(role='user',content=j['style'])]
x=tok(tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True),return_tensors='pt').to('cuda')
for attempt in range(3):
    with torch.inference_mode():
        y=net.generate(**x,max_new_tokens=650,do_sample=True,temperature=.78,top_p=.91,repetition_penalty=1.05)
    raw=tok.decode(y[0,x.input_ids.shape[1]:],skip_special_tokens=True)
    parts=re.split(r'\[([^\]]+)\]',raw.replace('*',''))
    found={}
    for key,body in zip(parts[1::2],parts[2::2]):
        lines=[l.strip() for l in body.splitlines() if l.strip() and not re.search(r'\d+ lines?',l,re.I)]
        found[key.strip().lower()]=lines[:n if 'verse' in key.lower() else 4]
    if all(len(found.get(s.lower(),[]))>=2 for s in sections):break
else:raise ValueError('Lyric sections incomplete. Try a new seed or edit the prompt.')
order=sections[:]
if secs>=115:order=['Verse 1','Chorus','Verse 2','Chorus','Bridge','Chorus']
if j.get('hook') and len(order)>1:
    if secs>=150:order.insert(0,'Chorus')
    else:order=['Chorus']+order[:1]+order[2:]
if secs>=195:order.insert(-1,'Instrumental')
song=[]
for key in order:
    song.append('['+key+']\n'+'\n'.join(found.get(key.lower(),[])))
j['lyrics']='\n\n'.join(song)+'\n\n[Outro]'
path.write_text(json.dumps(j,indent=2),encoding='utf8')
path.with_name('Lyrics.txt').write_text(j['lyrics'],encoding='utf8')
