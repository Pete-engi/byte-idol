"""Shared prompt request builder for the launcher and local tests."""
from pathlib import Path
import json,re,datetime,subprocess,secrets,os
root=Path(__file__).resolve().parent
profiles=json.loads((root/'singers.json').read_text())
def plan(prompt,voice,seconds=180,takes=1):
    prompt=prompt.strip()
    if not prompt:raise ValueError('Describe the song first.')
    if voice not in profiles and voice!='Instrumental':raise ValueError('Choose a voice or Instrumental.')
    # Keep the UI selection when the prompt mentions another voice.
    if re.search(r'\b(?:instrumental only|no vocals|no singing)\b|^instrumental\b',prompt,re.I):voice='Instrumental'
    bpm=next((v for pattern,v in [(r'house|dance pop',124),(r'garage',132),(r'lo.fi',76),(r'country',88),(r'ballad',72),(r'rock',116),(r'pop',104)] if re.search(r'\b(?:'+pattern+r')\b',prompt,re.I)),84)
    tempo=re.search(r'\b(\d{2,3})\s*bpm\b',prompt,re.I)
    if tempo:bpm=int(tempo[1])
    length=re.search(r'\b(\d+(?:\.\d+)?)\s*[- ]?\s*(minutes?|mins?|seconds?|secs?)\b',prompt,re.I)
    if length:seconds=round(float(length[1])*(60 if length[2].lower().startswith('m') else 1))
    key='G major' if re.search(r'\b(happy|upbeat|country|joyful)\b',prompt,re.I) else 'D minor'
    k=re.search(r'\b([a-g])([#b]?)\s+(major|minor)\b',prompt,re.I)
    if k:key=k[1].upper()+k[2].lower()+' '+k[3].lower()
    if not 40<=bpm<=240 or not 10<=seconds<=240:raise ValueError('Use 40–240 BPM and 10–240 seconds.')
    vocal=voice!='Instrumental'
    return dict(style=prompt,lyrics='',singer=voice if vocal else '',seconds=seconds,bpm=bpm,key=key,
                takes=takes,seed=secrets.randbelow(2**30),auto=vocal,stems=True,produce=True,
                natural=True,soulx=vocal,clarity=vocal,hook=bool(re.search(r'\b(hook|chorus) first\b',prompt,re.I)))
