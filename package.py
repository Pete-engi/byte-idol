from pathlib import Path
import zipfile, hashlib
root=Path(__file__).resolve().parent
files=['Byte Idol.exe','Window.xaml','Read me.txt','LICENSE','THIRD_PARTY.md','PRIVACY.md',
       'tools/bin/uv.exe','engine/locked.txt','engine/singers.json']
files += ['tools/uv-0.14.0.dist-info/licenses/LICENSE-'+s for s in ('MIT','APACHE')]
files += ['engine/'+s+'.py' for s in ('create','quickjob','render','separate','setup','write_song','phrasing','lyric_check',
          'Singing/align','Singing/expression','Singing/polish','Singing/profiles','Singing/sing')]
if hashlib.sha256((root/'tools/bin/uv.exe').read_bytes()).hexdigest() != '6f6a56ca3972fb9cee588969bb47ae8578c8a19e484eb3cb6bea3aeaca8f4646':
    raise ValueError('Unexpected uv binary. Install uv 0.14.0 for Windows x64.')
with zipfile.ZipFile(root/'app.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in files:
        if not f.endswith('.exe'):
            text=(root/f).read_text(encoding='utf-8')
            if any(t in text for t in ('Users/', 'Users'+chr(92),'VoiceStudio','Image-Line','My Songs','FL Studio')):
                raise ValueError('Review private content in '+f)
        z.writestr(zipfile.ZipInfo(f), (root/f).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(root/'app.zip') as z:
    if z.testzip() or z.namelist()!=files:raise ValueError('Invalid package')
    print(len(z.namelist()),'files verified')
