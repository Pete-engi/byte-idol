"""Rank complete English performances against the supplied lyric sheet."""
import re
from difflib import SequenceMatcher


def words(text):
    text = re.sub(r'\[[^\]]*\]', ' ', text.lower())
    text = re.sub(r'\bgood\s+night\b', 'goodnight', text)
    return re.findall(r"[a-z]+", text.replace("’", "").replace("'", ""))


def compare(lyrics, transcript):
    expected, actual = words(lyrics), words(transcript)
    changes = []
    cost = 0
    for op, i, j, a, b in SequenceMatcher(None, expected, actual, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        missing, extra = j - i, b - a
        # Penalize lost or duplicated passages above recognition substitutions.
        cost += min(missing, extra) + 2 * abs(missing - extra)
        if abs(missing - extra) >= 3:
            cost += 5
        changes.append(dict(word=i+1, expected=' '.join(expected[i:j]), heard=' '.join(actual[a:b])))
    return dict(cost=cost, changes=changes, transcript=transcript.strip())


def selection(reports):
    best = min(range(len(reports)), key=lambda i: reports[i]['cost'])
    return dict(selected=best, attempts=reports)


class Checker:
    def __init__(self, model):
        import torch
        from transformers import WhisperProcessor, WhisperForConditionalGeneration
        self.processor = WhisperProcessor.from_pretrained(model, local_files_only=True)
        self.net = WhisperForConditionalGeneration.from_pretrained(
            model, local_files_only=True, dtype=torch.float16).eval()

    def check(self, audio, lyrics):
        import torch
        from scipy.signal import resample_poly
        mono = resample_poly(audio.mean(axis=1), 1, 3)
        inputs = self.processor(mono, sampling_rate=16000, return_tensors='pt',
                                truncation=False, padding='longest', return_attention_mask=True)
        try:
            with torch.inference_mode():
                ids = self.net.cuda().generate(inputs.input_features.half().cuda(),
                    attention_mask=inputs.attention_mask.cuda(), return_timestamps=True,
                    condition_on_prev_tokens=False)
            return compare(lyrics, self.processor.batch_decode(ids, skip_special_tokens=True)[0])
        finally:
            self.net.cpu()
