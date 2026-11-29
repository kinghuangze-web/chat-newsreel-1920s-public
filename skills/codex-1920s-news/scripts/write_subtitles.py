"""Write reviewed timed cues verbatim; never split text or invent timing."""
from pathlib import Path
import argparse,json
from preflight import check

def stamp(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def render(episode,timeline,editorial):
    r=check(episode,timeline,editorial)
    if r['structure']!='PASS': raise ValueError('Subtitle/event structure failed; do not export SRT')
    blocks=[]
    for index,cue in enumerate(timeline['cues'],start=1):
        lines=cue.get('display_lines',[cue['text']])
        blocks.append('\n'.join([str(index),f"{stamp(cue['t0'])} --> {stamp(cue['t1'])}",*lines]))
    return '\n\n'.join(blocks)+'\n'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['episode','timeline','editorial','out']:ap.add_argument('--'+key,type=Path,required=True)
    ap.add_argument('--replace',action='store_true');a=ap.parse_args()
    if a.out.resolve() in {a.episode.resolve(),a.timeline.resolve(),a.editorial.resolve()}:raise ValueError('Cannot overwrite input')
    if a.out.exists() and not a.replace:raise FileExistsError('Output exists; preserve a prior version before --replace')
    read=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
    result=render(read(a.episode),read(a.timeline),read(a.editorial))
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(result,encoding='utf-8')
    print('SRT written from exact reviewed cues; semantic/hearing acceptance is separate')

if __name__=='__main__':main()
