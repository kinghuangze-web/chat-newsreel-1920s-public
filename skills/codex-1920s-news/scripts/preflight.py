"""Read-only structure checks; this cannot certify semantic editing or hearing."""
from pathlib import Path
import argparse,json,math,re

def finite(value):
    return type(value) in (int,float) and math.isfinite(value)

def compact(s): return re.sub(r'\s+','',s)

def check(episode,timeline,editorial):
    errors=[];review=[]
    def fail(code,**data): errors.append(dict(code=code,**data))
    def flag(code,**data): review.append(dict(code=code,**data))
    lines=episode.get('lines',[]);ids=[x['id'] for x in lines]
    if not lines: fail('NO_LINES')
    if len(ids)!=len(set(ids)): fail('DUPLICATE_LINE_IDS')
    plans=episode.get('subtitle_parts',{})
    for line in lines:
        lid=line['id'];parts=plans.get(lid)
        if not isinstance(parts,list) or not parts or not all(isinstance(s,str) and s.strip() for s in parts):
            fail('EXPLICIT_SUBTITLE_PLAN_REQUIRED',line=lid);continue
        joined=''.join(compact(s) for s in parts)
        if joined!=compact(line['text']): fail('SUBTITLE_TEXT_CHANGED',line=lid)
        boundaries=[];at=0
        for part in parts[:-1]: at+=len(compact(part));boundaries.append(at)
        for term in episode.get('protected_terms',[]):
            term=compact(term)
            if not term: continue
            for m in re.finditer(re.escape(term),joined):
                for b in boundaries:
                    if m.start()<b<m.end(): fail('PROTECTED_PHRASE_SPLIT',line=lid,term=term,boundary=b)
        for i,part in enumerate(parts):
            if re.match(r'^(?:的|地|得)(?:[A-Za-z]|[，。！？；：、]|$)',part.strip()):
                fail('DEPENDENT_FRAGMENT',line=lid,index=i,text=part)
            if re.search(r'(?:说|提醒|答复是)[，：:]?$',part.strip()): flag('INTRODUCER_WITHOUT_PAYLOAD',line=lid,index=i,text=part)
            if len(compact(part))>28: flag('MEASURE_REAL_FONT_WIDTH',line=lid,index=i)
    cues=timeline.get('cues',[])
    if not cues: fail('NO_ACTUAL_TIMED_CUES')
    duration=timeline.get('dur')
    if not finite(duration) or duration<=0: fail('BAD_FILM_DURATION')
    previous=0
    expected_order=[l['id'] for l in lines if isinstance(plans.get(l['id']),list) for _ in plans[l['id']]]
    if [q.get('line') for q in cues]!=expected_order: fail('CUE_LINE_ORDER')
    cue_ids=[q.get('id') for q in cues]
    if not all(cue_ids) or len(set(cue_ids))!=len(cue_ids): fail('MISSING_OR_DUPLICATE_CUE_ID')
    for cue in cues:
        a,b=cue.get('t0'),cue.get('t1');lid=cue.get('line')
        if re.match(r'^(?:的|地|得)(?:[A-Za-z]|[，。！？；：、]|$)',cue.get('text','').strip()):
            fail('DEPENDENT_TIMED_FRAGMENT',cue=cue.get('id'),text=cue.get('text'))
        if lid not in ids: fail('UNKNOWN_CUE_LINE',line=lid)
        rows=cue.get('display_lines')
        if rows is not None:
            if (not isinstance(rows,list) or not 1<=len(rows)<=2
                    or not all(isinstance(row,str) and row.strip() for row in rows)
                    or compact(''.join(rows))!=compact(cue.get('text',''))):
                fail('DISPLAY_LINES_CHANGED_TEXT',cue=cue.get('id'))
            elif len(rows)==2:
                boundary=len(compact(rows[0]))
                display_text=compact(''.join(rows))
                for term in map(compact,episode.get('protected_terms',[])):
                    if term and any(m.start()<boundary<m.end() for m in re.finditer(re.escape(term),display_text)):
                        fail('DISPLAY_SPLITS_PROTECTED_PHRASE',cue=cue.get('id'),term=term)
        if not finite(a) or not finite(b) or b<=a or a<0:
            fail('BAD_CUE_TIME',cue=cue.get('id'));continue
        if round(a*1000)<round(previous*1000): fail('CUE_OVERLAP_OR_REORDER',cue=cue.get('id'))
        previous=b
        if finite(duration) and b>duration+0.002: fail('CUE_BEYOND_FILM',cue=cue.get('id'))
        if b-a<.75: flag('SHORT_CUE_REVIEW',cue=cue.get('id'),text=cue.get('text'),duration=round(b-a,4))
        if round(b*1000)<=round(a*1000): fail('CUE_EMPTY_AFTER_ROUNDING',cue=cue.get('id'))
        if b-a<.45 and not cue.get('short_cue_reason'): fail('VERY_SHORT_CUE_NEEDS_REASON',cue=cue.get('id'))
    for line in lines:
        qs=[q for q in cues if q.get('line')==line['id']]
        if compact(''.join(q.get('text','') for q in qs))!=compact(line['text']): fail('TIMED_TEXT_CHANGED',line=line['id'])
        parts=plans.get(line['id'])
        if parts and [compact(q.get('text','')) for q in qs]!=[compact(s) for s in parts]: fail('TIMED_CUES_DIFFER_FROM_PLAN',line=line['id'])
    if not editorial or not editorial.get('stories'): fail('EVENT_OBJECT_MAPPING_REQUIRED')
    known_sources={s for l in lines for s in l.get('source_ids',[])}
    covered=set()
    for story in (editorial or {}).get('stories',[]):
        st=story.get('id');events=story.get('events',[]);events_by_id={e.get('id'):e for e in events}
        if not events: fail('NO_EVENTS',story=st)
        if len(events_by_id)!=len(events): fail('DUPLICATE_EVENT_IDS',story=st)
        if not story.get('line_ids'): fail('STORY_LINES_REQUIRED',story=st)
        for lid in story.get('line_ids',[]):
            if lid not in ids: fail('UNKNOWN_STORY_LINE',story=st,line=lid)
            covered.add(lid)
        story_text=''.join(l['text'] for l in lines if l['id'] in story.get('line_ids',[]))
        for e in events:
            if not all(e.get(k) for k in ['id','subject','object','source_ids']): fail('EVENT_OBJECT_INCOMPLETE',story=st,event=e.get('id'))
            if any(s not in known_sources for s in e.get('source_ids',[])): fail('UNKNOWN_EVENT_SOURCE',story=st,event=e.get('id'))
        links=story.get('links',[])
        if len(events)>1 and not links: fail('MULTI_EVENT_BRIDGE_REQUIRED',story=st)
        for link in links:
            relation=link.get('relation');bridge=link.get('bridge_text','')
            if link.get('from') not in events_by_id or link.get('to') not in events_by_id: fail('UNKNOWN_BRIDGE_EVENT',story=st)
            if relation not in ['same_event','response','same_topic','scene_change']: fail('UNKNOWN_RELATION',story=st)
            if not bridge or compact(bridge) not in compact(story_text): fail('EXPLICIT_BRIDGE_NOT_IN_NARRATION',story=st)
            if relation in ['same_event','response'] and not link.get('evidence_ids'): fail('RESPONSE_EVIDENCE_REQUIRED',story=st)
            if any(s not in known_sources for s in link.get('evidence_ids',[])): fail('UNKNOWN_RESPONSE_EVIDENCE',story=st)
            if relation in ['same_topic','scene_change'] and re.search(r'对此|却提醒|因此|回应',bridge):
                flag('POSSIBLE_FALSE_RESPONSE_BRIDGE',story=st,text=bridge)
    for line in lines:
        if line.get('source_ids') and line['id'] not in covered: fail('UNMAPPED_NEWS_LINE',line=line['id'])
    return dict(structure='FAIL' if errors else 'PASS',errors=errors,review_candidates=review,
                content_semantics='NOT_CHECKED',subtitle_semantics='NOT_CHECKED',sound='NOT_CHECKED',
                scope='Structure only. Read original context, consecutive subtitle cues and actual final audio separately.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--episode',type=Path,required=True);ap.add_argument('--timeline',type=Path,required=True)
    ap.add_argument('--editorial',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);args=ap.parse_args()
    read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    result=check(read(args.episode),read(args.timeline),read(args.editorial))
    inputs=[args.episode,args.timeline,args.editorial]
    if any(args.report.resolve()==p.resolve() for p in inputs): raise ValueError('Report must not overwrite any input')
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(structure=result['structure'],errors=len(result['errors']),review_candidates=len(result['review_candidates'])),ensure_ascii=False))
    return 1 if result['errors'] else 0

if __name__=='__main__':raise SystemExit(main())
