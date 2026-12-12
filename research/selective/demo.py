"""Authored matched traces; no AI calls and no efficacy inference."""
import itertools
import json
import experiment as e

b=e.base


def emit_run(case, arm, trace, name):
    run=e.make_run(case,arm,'SCRIPTED_FIXTURE_NOT_A_MODEL',run_id=name,mode='fixture')
    for obj in trace:
        e.add_response(run,case,json.dumps(obj,ensure_ascii=False))
    return run


def worst_input(case):
    """Enumerate all legal two-card/two-question schedules (payloads only)."""
    topics={t['id']:t for t in case['topics']}
    best=0;count=0
    # Any shorter legal prefix can be extended with positive-length messages.
    for methods in itertools.permutations(e.cards(),e.MAX_METHODS):
        for questions in itertools.permutations(topics,min(len(topics),b.MAX_QUESTIONS)):
            n=len(methods)+len(questions)
            for slots in itertools.combinations(range(n),len(methods)):
                slotset=set(slots);mi=iter(methods);qi=iter(questions);r=[];m=[];chars=0
                for pos in range(n):
                    if pos in slotset:
                        card=next(mi);m.append(card);obj={'kind':'method','card':card}
                    else:
                        topic=next(qi);r.append(topic);obj={'kind':'question','topic':topic}
                    chars+=len(e.payload(e.next_message('D',obj,r,m,topics)))
                best=max(best,chars);count+=1
    return len(e.prompt(case,'D'))+best,count


def main():
    cases,keys=b.load_suite()
    simple={'kind':'final','action':'review','route':'support','routes':{'support':'READY_FOR_REVIEW'},'records':{},'evidence':['f1','f2','f3'],'rationale':'The reported experience and stated conditions suffice for initial review. More questions are unnecessary.','limits':'Only the supplied fictional requirements are assessed.'}
    location={'kind':'question','topic':'location','text':'Does the first employer permit fully remote work?'}
    gate={'kind':'final','action':'review','route':'support','routes':{'agents':'BLOCKED','support':'READY_FOR_REVIEW'},'records':{},'evidence':['f1','f3','q_location'],'rationale':'The office requirement contradicts the hard remote constraint. Review the compatible support role.','limits':'No actual hiring or application outcome is known.'}
    card=lambda c:{'kind':'method','card':c,'reason':'Illustrate bounded retrieval in a scripted trace.'}
    specs=[('simple-full','C01','C',[simple]),('simple-direct','C01','D',[simple]),
           ('gate-full','C02','C',[location,gate]),('gate-selective','C02','D',[card('structure'),location,gate]),
           ('simple-redundant','C01','D',[card('inquiry'),card('critique'),simple])]
    traces=[]
    for name,cid,arm,trace in specs:
        run=emit_run(cases[cid],arm,trace,name)
        traces.append({'fixture':name,'run':run,'score':e.score(run,cases[cid],keys[cid])})
    bounds=[]
    for cid,case in cases.items():
        maxchars,count=worst_input(case)
        bounds.append({'case':cid,'C_initial':len(e.prompt(case,'C')),'D_initial':len(e.prompt(case,'D')),
                       'D_max_generated_input':maxchars,'enumerated_full_budget_schedules':count})
    b.emit({'mode':'fixture','note':'Responses and retrieval choices are authored. Input counts are generated text characters, not tokens, billed context, latency or model quality. The bound covers generated payloads under legal budgets only, excluding model output, provider wrappers and history reprocessing.',
            'suite_digest':e.digest(),'parent_suite_digest':b.suite_digest(),
            'initial_characters':{a:sum(len(e.prompt(c,a)) for c in cases.values()) for a in e.ARMS},
            'payload_bounds':bounds,'traces':traces})


if __name__=='__main__':main()
