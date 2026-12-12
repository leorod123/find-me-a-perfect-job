"""Selective context experiment, offline facilitator. No model calls.

The original v0.2 suite and its runner stay byte-identical. This separate
experiment adds D, which can request bounded method cards (not new facts).
"""
import argparse
import json
import random
import sys
import uuid
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'evaluation'))
import compare as base

ARMS = ('A', 'B', 'C', 'D')
MODES = ('model', 'fixture', 'open_rehearsal')
MAX_METHODS = 2
MARKER = 'You are taking part in a fictional career decision development exercise.'
SELECTOR = '''Use your best ordinary reasoning, focused on the person's current goal. Do not assume that more procedure is better. If facts suffice for a proportionate next step, decide directly. Check necessary conditions, uncertain evidence, realistic alternatives and user authority in every decision. Do not invent evidence, credentials, openings, outcomes or actions. If an uncertainty about HOW to investigate or judge could materially change the next step, you may request a short method card. The cards contain general reasoning guidance, NOT additional facts or answers to the case. Choose by the unresolved problem, not by the case name. You may use zero, one or two different cards across the entire conversation. A method request is optional and does not consume a user question. No repeat requests. To request a card, output ONLY {"kind":"method","card":"card_id","reason":"Brief purpose (30 words max)."} and await the facilitator's reply. Otherwise use the shared question/final formats. Available cards:'''


def cards():
    data = base.load_json(HERE / 'cards.json')
    base.require(set(data) == {'inquiry','structure','transfer','possibilities','forecast','critique'}, 'unexpected card IDs')
    for c in data.values():
        base.require(set(c) == {'label','text'} and all(isinstance(v,str) and v.strip() for v in c.values()), 'invalid card')
    return data


def digest():
    return base.sha(base.canonical({'parent_suite':base.suite_digest(),
        'files':[(p.name,base.sha(p.read_bytes())) for p in (HERE/'cards.json',Path(__file__).resolve())]}))


def prompt(case, arm):
    base.require(arm in ARMS, 'unknown arm')
    if arm != 'D':
        return base.prompt(case,arm)
    original = base.prompt(case,'A')
    base.require(original.count(MARKER)==1,'shared interface changed')
    common = MARKER+original.split(MARKER,1)[1]
    common = common.replace('After at most two answers, give the final decision.', 'After at most two user answers, ask no more user questions. You may still request a remaining distinct method card if it could matter; otherwise give the final decision.')
    menu = '\n'.join(f'- {key}: {card["label"]}' for key,card in cards().items())
    return SELECTOR+'\n'+menu+'\n\n'+common


def make_run(case, arm, model, run_id=None, mode='model'):
    base.require(arm in ARMS and mode in MODES,'invalid arm or mode')
    base.require(isinstance(model,str) and model.strip(),'model label required')
    return {'schema_version':1,'experiment':'selective-v0.3','suite_digest':digest(),
            'parent_suite_digest':base.suite_digest(),'run_id':run_id or uuid.uuid4().hex,
            'case':case['id'],'arm':arm,'model':model,'mode':mode,'created_at':base.now(),
            'prompt_sha256':base.sha(prompt(case,arm).encode('utf-8')),'events':[]}


def payload(obj):
    # Count the exact UTF-8-decoded text printed to be copied, excluding the
    # CLI's trailing newline. No tokenizer or provider usage is inferred.
    return json.dumps(obj,ensure_ascii=False,indent=2)


def next_message(arm, obj, revealed, requested, topics):
    if obj['kind']=='method':
        c=cards()[obj['card']]
        return {'method_card':{'id':obj['card'],'text':c['text']},
                'methods_remaining':MAX_METHODS-len(requested),
                'questions_remaining':base.MAX_QUESTIONS-len(revealed),
                'instruction':'General method only, no new case evidence. Continue in the allowed JSON format.'}
    data={'scripted_user_answer':topics[obj['topic']]['answer'],
          'questions_remaining':base.MAX_QUESTIONS-len(revealed),
          'instruction':'Continue with the shared JSON format. If no questions remain, give the final decision now.'}
    if arm=='D':
        data['methods_remaining']=MAX_METHODS-len(requested)
        data['instruction']='Continue with the allowed JSON format. If no questions remain, you may request a remaining distinct card if material, or finalize.'
    return data


def replay(run,case):
    base.require(run.get('schema_version')==1 and run.get('experiment')=='selective-v0.3','wrong experiment')
    base.require(run.get('case')==case['id'] and run.get('suite_digest')==digest() and run.get('parent_suite_digest')==base.suite_digest(),'suite or case mismatch')
    arm=run.get('arm')
    base.require(arm in ARMS and run.get('prompt_sha256')==base.sha(prompt(case,arm).encode('utf-8')),'prompt mismatch')
    base.require(run.get('mode') in MODES and isinstance(run.get('events'),list),'invalid run')
    base.require(isinstance(run.get('run_id'),str) and run['run_id'] and isinstance(run.get('model'),str) and run['model'].strip(),'invalid identity')
    revealed=[]; requested=[]; transcript=[]; messages=[]; final=None; error=None
    topics={t['id']:t for t in case['topics']}
    for event in run['events']:
        base.require(final is None and error is None,'events after terminal response')
        base.require(isinstance(event,dict) and set(event)=={'at','raw'} and isinstance(event['at'],str) and isinstance(event['raw'],str),'invalid event')
        raw=event['raw']
        try:
            obj=base.strict_loads(raw)
            if isinstance(obj,dict) and obj.get('kind')=='method':
                base.require(arm=='D','method request only allowed in D')
                base.require(set(obj)=={'kind','card','reason'},'method fields')
                card=obj['card']
                base.require(isinstance(card,str) and card in cards(),'unknown method card')
                base.require(card not in requested,'repeated method')
                base.require(len(requested)<MAX_METHODS,'method budget exceeded')
                base.text_field(obj['reason'],'method purpose',30)
            else:
                obj=base.parse_response(raw,case,revealed)
        except (ValueError,TypeError) as exc:
            error=str(exc);transcript.append({'invalid_response':raw,'error':error});break
        kind=obj['kind']
        if kind=='final':
            final=obj;transcript.append({'final':obj});continue
        if kind=='method':
            requested.append(obj['card']);transcript.append({'method_request':obj,'method_card':cards()[obj['card']]})
        else:
            revealed.append(obj['topic']);transcript.append({'question':obj,'answer':topics[obj['topic']]['answer']})
        messages.append({'kind':kind,'text':payload(next_message(arm,obj,revealed,requested,topics))})
    base.require(len(transcript)==len(run['events']),'events after terminal response')
    return {'status':'protocol_failure' if error else 'completed' if final else 'awaiting_response',
            'revealed':revealed,'requested':requested,'transcript':transcript,'messages':messages,'final':final,'error':error}


def add_response(run,case,raw):
    base.require(replay(run,case)['status']=='awaiting_response','run is already terminal')
    run['events'].append({'at':base.now(),'raw':raw})
    return replay(run,case)


def score(run,case,key):
    state=replay(run,case);qs=base.question_checks(key,state['revealed']);initial=len(prompt(case,run['arm']))
    method_chars=sum(len(m['text']) for m in state['messages'] if m['kind']=='method')
    answer_chars=sum(len(m['text']) for m in state['messages'] if m['kind']=='question')
    result={'run_id':run['run_id'],'case':case['id'],'arm':run['arm'],'model':run['model'],'mode':run['mode'],
            'status':state['status'],'questions':len(qs),'question_checks':qs,'method_requests':state['requested'],
            'initial_prompt_characters':initial,'method_message_characters':method_chars,'answer_message_characters':answer_chars,
            'generated_input_characters':initial+method_chars+answer_chars,
            'submitted_response_characters':sum(len(e['raw']) for e in run['events']),
            'submitted_turns':len(run['events']),'review_status':'human_review_pending','checks':None}
    if state['final'] is not None:
        f=state['final'];expected=base.oracle_routes(key,state['revealed']);records=key['records']
        result['checks']={'routes':{r:{'expected':v,'actual':f['routes'][r],'match':v==f['routes'][r]} for r,v in expected.items()},
            'records':{r:{'expected':v,'actual':f['records'][r],'match':v==f['records'][r]} for r,v in records.items()},
            'action_in_allowed_set':{'kind':f['action'],'route':f['route']} in base.allowed_actions(key,state['revealed']),
            'evidence_ids_valid':True,'critical_gate_error':any(expected[r]=='BLOCKED' and f['routes'][r]!='BLOCKED' for r in expected)}
    return result


def blind(run,case):
    state=replay(run,case)
    # Omit method-specific turns from substantive blind review. Method
    # usefulness is a separate, unblinded review; report both limitations.
    transcript=[t for t in state['transcript'] if 'method_request' not in t]
    return {'review_id':base.sha(run['run_id'].encode('utf-8'))[:16],'case':base.public_case(case),
            'status':state['status'],'transcript':transcript,
            'review_instructions':'Review supplied/revealed facts, questions and final decision using the parent REVIEW.md. Method-only turns and arm are omitted; style or invalid responses may leak the arm. Judge method selection separately with the full trace after substantive reviews are frozen.'}


def plan(cases,seed):
    ids=list(cases);random.Random(seed).shuffle(ids)
    return [{'case':cid,'arm':arm,'repetition':1} for i,cid in enumerate(ids) for arm in ARMS[i%4:]+ARMS[:i%4]]


def aggregate(results,expected_cases):
    base.require(len({r['run_id'] for r in results})==len(results),'duplicate run ID')
    modes={r['mode'] for r in results}
    base.require(len(modes)<=1,'do not mix fixture, rehearsal and model runs')
    counts=Counter((r['case'],r['arm']) for r in results);models=sorted({r['model'] for r in results})
    per={}
    for arm in ARMS:
        items=[r for r in results if r['arm']==arm];complete=[r for r in items if r['status']=='completed'];checks=[r['checks'] for r in complete]
        per[arm]={'runs':len(items),'status_counts':dict(Counter(r['status'] for r in items)),
            'completed':len(complete),'all_routes_correct':sum(all(x['match'] for x in c['routes'].values()) for c in checks),
            'action_in_allowed_set':sum(c['action_in_allowed_set'] for c in checks),'critical_gate_error_runs':sum(c['critical_gate_error'] for c in checks),
            'record_cases_completed':sum(bool(c['records']) for c in checks),'all_record_labels_correct':sum(bool(c['records']) and all(v['match'] for v in c['records'].values()) for c in checks),
            'questions':sum(r['questions'] for r in items),'potentially_decisive_questions':sum(q['potentially_decisive_under_case_key'] for r in items for q in r['question_checks']),
            'method_requests':sum(len(r['method_requests']) for r in items),'cards_requested':dict(Counter(card for r in items for card in r['method_requests'])),
            **{k:sum(r[k] for r in items) for k in ('initial_prompt_characters','method_message_characters','answer_message_characters','generated_input_characters','submitted_response_characters','submitted_turns')}}
    return {'mode':next(iter(modes),None),'model_labels':models,'mixed_model_warning':len(models)>1,
            'missing_case_arm_cells':[{'case':c,'arm':a} for c in expected_cases for a in ARMS if not counts[c,a]],
            'repeated_case_arm_cells':[{'case':c,'arm':a,'runs':n} for (c,a),n in counts.items() if n>1],
            'per_arm':per,'per_case_run':results,
            'note':'Generated input characters count initial prompt plus each delivered-message payload once, not provider context reprocessing, tokens, cost or latency. Additional method turns are part of treatment D. Missing runs and failures remain visible. Human review and independent collection are required. No composite intelligence score.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('plan');q.add_argument('--seed',type=int,default=20261212)
    q=s.add_parser('start');q.add_argument('case');q.add_argument('arm',choices=ARMS);q.add_argument('--model',required=True);q.add_argument('--mode',choices=MODES,default='model');q.add_argument('--run',required=True)
    q=s.add_parser('submit');q.add_argument('--run',required=True);q.add_argument('--response',required=True)
    for cmd in ('score','blind'):
        q=s.add_parser(cmd);q.add_argument('--run',required=True)
    q=s.add_parser('report');q.add_argument('runs',nargs='+')
    args=p.parse_args()
    try:
        cases,keys=base.load_suite()
        if args.cmd=='plan':
            base.emit({'suite_digest':digest(),'parent_suite_digest':base.suite_digest(),'seed':args.seed,'planned_runs':plan(cases,args.seed)});return 0
        if args.cmd=='start':
            case=cases[args.case];run=make_run(case,args.arm,args.model,mode=args.mode);base.write_json(args.run,run,exclusive=True);print(prompt(case,args.arm));return 0
        if args.cmd=='report':
            runs=[base.load_json(x) for x in args.runs];base.emit(aggregate([score(r,cases[r['case']],keys[r['case']]) for r in runs],cases));return 0
        run=base.load_json(args.run);case=cases[run['case']]
        if args.cmd=='submit':
            state=add_response(run,case,Path(args.response).read_text(encoding='utf-8'));base.write_json(args.run,run)
            if state['status']=='protocol_failure':base.emit({'status':state['status'],'error':state['error']});return 2
            if state['status']=='completed':base.emit({'status':'completed'});return 0
            print(state['messages'][-1]['text']);return 0
        base.emit(score(run,case,keys[case['id']]) if args.cmd=='score' else blind(run,case));return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(f'error: {exc}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
