"""Plan vocal space before asking the lyric model for words."""
import re


def layout(job):
    seconds = job['seconds']
    # Two bars per sung phrase. Leave space for a pickup and a resolving cadence.
    bpm = max(65, min(125, job['bpm']))
    phrases = max(2, int((seconds - min(6, seconds * .15)) * bpm / 480))
    if phrases < 6:
        order = ['Chorus']
        counts = {'Chorus': min(4, phrases)}
    elif phrases < 16:
        order = ['Verse 1', 'Chorus']
        counts = {'Verse 1': min(6, phrases // 2), 'Chorus': min(4, phrases // 2)}
        if phrases >= 12:
            order += ['Verse 2', 'Chorus']
            counts = dict.fromkeys(order, min(4, phrases // 4))
    else:
        order = ['Verse 1', 'Chorus', 'Verse 2', 'Chorus']
        if phrases >= 22:
            order += ['Bridge', 'Chorus']
        verse = min(8, (phrases - (16 if 'Bridge' in order else 8)) // 2)
        counts = {key: verse if 'verse' in key.lower() else 4 for key in order}
    if job.get('hook') and len(order) > 1:
        order = ['Chorus'] + order[:-1]
    return order, counts


def parse_lines(raw, counts):
    parts = re.split(r'\[([^\]]+)\]', raw.replace('*', ''))
    found = {}
    for name, body in zip(parts[1::2], parts[2::2]):
        key = name.strip().lower()
        lines = []
        for line in body.splitlines():
            line = re.sub(r'^\s*(?:[-•]|\d+[.)])\s*', '', line).strip()
            if not line or re.search(r'\d+ lines?|^\(.*\)$|^\w+\s*:', line, re.I):
                continue
            if 'verse' in key and line.lower() in [s.lower() for s in lines]:
                continue
            lines.append(line)
        found.setdefault(key, lines)
    return {name: found.get(name.lower(), [])[:limit] for name, limit in counts.items()}


def delivery(job):
    if job['seconds'] <= 60:
        return ('Short pickup, vocals enter early, continuous live performance, steady groove, '
                'smooth connected phrases, audible word endings, final chord rings out. ')
    return 'Connected lead vocal phrases, clear word endings, continuous accompaniment, natural transitions. '


def link_short_lines(text):
    """Offer the singer one longer phrase for two short lines, keeping all words."""
    result = []
    pending = ''
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith('[') and len(line.split()) <= 4:
            if pending:
                # A comma can trigger an extra breath in the middle of a phrase.
                result.append(pending + ' ' + line)
                pending = ''
            else:
                pending = line
        else:
            if pending:
                result.append(pending)
                pending = ''
            result.append(line)
    if pending:
        result.append(pending)
    return '\n'.join(result)
