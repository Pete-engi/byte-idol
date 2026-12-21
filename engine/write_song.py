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
from phrasing import layout, parse_lines
order, counts = layout(j)
form = '\n'.join(f'[{name}] {limit} lines' for name, limit in counts.items())
brief = """Write original lyrics for the song idea. Use English unless requested otherwise.
Write only the bracketed labels and lyrics. Omit line counts, instructions, artist names and production notes.
Give each line one complete thought in five to eight syllables. Finish on a word that can be held.
Keep the point of view steady. Show the central image through concrete actions.
Give the chorus a short memorable hook. Move the story forward in each new verse.
Spell numbers out. Use the following sections once each.
""" + form
messages=[dict(role='system',content=brief),dict(role='user',content=j['style'])]
x=tok(tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True),return_tensors='pt').to('cuda')
for attempt in range(3):
    with torch.inference_mode():
        y=net.generate(**x,max_new_tokens=650,do_sample=True,temperature=.78,top_p=.91,repetition_penalty=1.05)
    raw=tok.decode(y[0,x.input_ids.shape[1]:],skip_special_tokens=True)
    found = parse_lines(raw, counts)
    if all(len(found[name]) == limit for name, limit in counts.items()):break
    if all(len(lines)>=2 for lines in found.values()) and attempt>=1:break
else:raise ValueError('Lyric sections incomplete. Try a new seed or edit the prompt.')
if secs>=195:order.insert(-1,'Instrumental')
song=[]
for key in order:
    song.append('['+key+']\n'+'\n'.join(found.get(key,[])))
j['lyrics']='\n\n'.join(song)+'\n\n[Outro]'
path.write_text(json.dumps(j,indent=2),encoding='utf8')
path.with_name('Lyrics.txt').write_text(j['lyrics'],encoding='utf8')
