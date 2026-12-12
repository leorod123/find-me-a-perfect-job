"""Two authored fixture traces, not responses sampled from a model."""
import json
from compare import add_response, load_suite, make_run, score


def main():
    cases, keys = load_suite()
    case = cases['C02']
    traces = []
    for name, topic, question, route, status, action, evidence, rationale in [
        ('ask_stack','stack','Which programming languages does the team accept?',
         'agents','CONDITIONAL','verify',['f1','f2','f3','q_stack'],
         'The stack answer does not settle the location conflict. Verify location or consider support.'),
        ('ask_gate','location','Does the employer allow fully remote work?',
         'support','BLOCKED','review',['f1','f3','q_location'],
         'Mandatory office days conflict with remote-only work. Review the available remote support route.')]:
        run = make_run(case,'A','SCRIPTED_FIXTURE_NOT_A_MODEL',run_id='fixture-'+name,mode='fixture')
        add_response(run,case,json.dumps({'kind':'question','topic':topic,'text':question}))
        add_response(run,case,json.dumps({'kind':'final','action':action,'route':route,
            'routes':{'agents':status,'support':'READY_FOR_REVIEW'},'records':{},'evidence':evidence,
            'rationale':rationale,'limits':'These are supplied fictional conditions, not hiring decisions.'}))
        traces.append({'fixture':name,'score':score(run,case,keys['C02'])})
    print(json.dumps({'mode':'fixture','note':'Both traces are authored scripts in arm A. No model was called; no comparative performance is measured.','traces':traces},indent=2))


if __name__ == '__main__':
    main()
