"""First-run asset installation. Never uploads prompts or recordings."""
from pathlib import Path
import os,sys,subprocess
root=Path(__file__).resolve().parent
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
os.environ['HF_HOME']=str(root/'models/hf')
import torch
from huggingface_hub import snapshot_download
if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
    raise RuntimeError('A compatible NVIDIA GPU with BF16 support and current driver is needed.')
with_voices=(root/'Singing/SoulX-Singer-main/cli/inference.py').exists() and any((root/'Singers').glob('*/SoulX.json'))
for repo,folder,patterns,revision in [
    ('openai/whisper-small.en','checker',['*.json','*.txt','model.safetensors'],'e8727524f962ee844a7319d92be39ac1bd25655a'),
    ('Qwen/Qwen2.5-1.5B-Instruct','writer',['*.json','*.safetensors','*.txt','LICENSE*'],'989aa7980e4cf806f80c7fef2b1adb7bc71aa306'),
    ('Runware/acestep-v15-turbo-diffusers','models/ace',['*.json','*.safetensors','*.pt','LICENSE*'],'be23effe449c5957947f3020fd63bee23c64abe4'),
    ('Soul-AILab/SoulX-Singer','Singing/weights',['model.pt','config.yaml'],'40493ad90286056c7a9095035164434a79daa8c9')]:
    if folder=='Singing/weights' and not with_voices:continue
    print('Downloading '+repo,flush=True)
    snapshot_download(repo,revision=revision,local_dir=root/folder,allow_patterns=patterns,max_workers=3)
if not with_voices:sys.exit(0)
snapshot_download('adefossez/HTDemucs',allow_patterns=['955717e8.safetensors','htdemucs.yaml'])
torch.hub.set_dir(str(root/'Singing/torch'))
import torchaudio
torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()
print('Downloads finished.')
