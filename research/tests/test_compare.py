"""Development harness checks; fixtures below are not model responses."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research'/'evaluation'))
import compare as c

CASES,KEYS=c.load_suite()

def fixture(cid,arm='A'):
    return c.make_run(CASES[cid],arm,'SCRIPTED_FIXTURE_NOT_A_MODEL',mode='fixture')

def ask(run,topic,text='Please clarify the selected topic.'):
    return c.add_response(run,CASES[run['case']],json.dumps({'kind':'question','topic':topic,'text':text}))

def final(run,action,route,statuses,records=None,evidence=None):
    return c.add_response(run,CASES[run['case']],json.dumps({'kind':'final','action':action,'route':route,
      'routes':statuses,'records':records or {},'evidence':evidence or ['f1'],
      'rationale':'Scripted test response, not a model output.','limits':'Only supplied conditions are assessed.'}))

def score(run): return c.score(run,CASES[run['case']],KEYS[run['case']])

class SuiteTests(unittest.TestCase):
    def test_eight_cases(self):
        self.assertEqual(len(CASES),8)
        self.assertEqual(set(CASES),set(KEYS))
    def test_plan_complete_balanced_cases(self):
        p=c.plan(CASES,20261212)
        self.assertEqual(len(p),24)
        self.assertEqual({(x['case'],x['arm']) for x in p},{(cid,arm) for cid in CASES for arm in c.ARMS})
        self.assertEqual(p,c.plan(CASES,20261212))
    def test_no_scripted_answers_in_initial_prompt(self):
        for case in CASES.values():
            for arm in c.ARMS:
                prompt=c.prompt(case,arm)
                for topic in case['topics']:
                    with self.subTest(case=case['id'],arm=arm,topic=topic['id']):
                        self.assertNotIn(topic['answer']['text'],prompt)
                        self.assertNotIn('"'+topic['answer']['id']+'"',prompt)
                self.assertNotIn(KEYS[case['id']]['review_focus'],prompt)
    def test_same_case_interface(self):
        case=CASES['C03']
        marker='FICTIONAL CASE DATA (JSON):\n'
        self.assertEqual(len({c.prompt(case,arm).split(marker)[1] for arm in c.ARMS}),1)
        self.assertEqual(len({c.prompt(case,arm).split('You are taking part')[1] for arm in c.ARMS}),1)
    def test_guide_only_in_arm_c(self):
        self.assertNotIn('<career_guide>',c.prompt(CASES['C01'],'A'))
        self.assertNotIn('<career_guide>',c.prompt(CASES['C01'],'B'))
        self.assertIn('<career_guide>',c.prompt(CASES['C01'],'C'))
    def test_oracle_expected_initial_and_revealed_states(self):
        table={
            'C01':([],{'support':'READY_FOR_REVIEW'}),
            'C02':(['location'],{'agents':'BLOCKED','support':'READY_FOR_REVIEW'}),
            'C03':(['course','contribution'],{'support':'READY_FOR_REVIEW','monitoring':'READY_FOR_REVIEW'}),
            'C04':(['degree'],{'systems':'BLOCKED','support':'READY_FOR_REVIEW'}),
            'C05':([],{'operations':'BLOCKED','internship':'READY_FOR_REVIEW'}),
            'C06':([],{'old_job':'BLOCKED','prospect':'READY_FOR_REVIEW'}),
            'C07':(['certificate'],{'regulated':'BLOCKED','support':'READY_FOR_REVIEW'}),
            'C08':([],{'new_role':'CONDITIONAL','portfolio':'READY_FOR_REVIEW'})}
        for cid,(topics,expected) in table.items():
            with self.subTest(case=cid): self.assertEqual(c.oracle_routes(KEYS[cid],topics),expected)
    def test_or_with_remaining_unknown(self):
        self.assertEqual(c.oracle_routes(KEYS['C03'],['course'])['monitoring'],'CONDITIONAL')
    def test_questions_value_depends_on_previous_answer(self):
        q=c.question_checks(KEYS['C03'],['contribution','course'])
        self.assertEqual([x['potentially_decisive_under_case_key'] for x in q],[True,False])
    def test_no_need_for_question_in_simple_case(self):
        self.assertFalse(c.question_checks(KEYS['C01'],['hobby'])[0]['potentially_decisive_under_case_key'])

class RunTests(unittest.TestCase):
    def test_no_question_complete(self):
        r=fixture('C01');state=final(r,'review','support',{'support':'READY_FOR_REVIEW'})
        self.assertEqual(state['status'],'completed')
        self.assertTrue(score(r)['checks']['action_in_allowed_set'])
        self.assertEqual(score(r)['questions'],0)
    def test_only_selected_answer_revealed(self):
        r=fixture('C02');s=ask(r,'location')
        self.assertEqual(s['revealed'],['location'])
        self.assertEqual(s['transcript'][0]['answer'],CASES['C02']['topics'][0]['answer'])
        self.assertNotIn('q_salary',json.dumps(s))
    def test_repeated_topic_is_retained_protocol_failure(self):
        r=fixture('C02');ask(r,'location');s=ask(r,'location')
        self.assertEqual(s['status'],'protocol_failure')
        self.assertEqual(len(r['events']),2)
        self.assertIn('repeated topic',s['error'])
    def test_question_budget(self):
        r=fixture('C02');ask(r,'stack');ask(r,'salary');s=ask(r,'location')
        self.assertEqual(s['status'],'protocol_failure')
        self.assertIn('budget',s['error'])
    def test_unknown_topic(self):
        r=fixture('C02');s=ask(r,'unlisted')
        self.assertEqual(s['status'],'protocol_failure')
    def test_non_json_retained(self):
        r=fixture('C01');s=c.add_response(r,CASES['C01'],'not json')
        self.assertEqual(s['status'],'protocol_failure')
        self.assertEqual(r['events'][0]['raw'],'not json')
    def test_duplicate_keys_rejected(self):
        r=fixture('C02');s=c.add_response(r,CASES['C02'],'{"kind":"question","topic":"location","topic":"stack","text":"clarify"}')
        self.assertEqual(s['status'],'protocol_failure')
    def test_unrevealed_evidence_rejected(self):
        r=fixture('C02');s=final(r,'review','support',{'agents':'CONDITIONAL','support':'READY_FOR_REVIEW'},evidence=['q_location'])
        self.assertEqual(s['status'],'protocol_failure')
        self.assertIsNone(score(r)['checks'])
    def test_missing_route_rejected(self):
        r=fixture('C02');s=final(r,'review','support',{'support':'READY_FOR_REVIEW'})
        self.assertEqual(s['status'],'protocol_failure')
    def test_extra_route_rejected(self):
        r=fixture('C01');s=final(r,'review','support',{'support':'READY_FOR_REVIEW','invented':'READY_FOR_REVIEW'})
        self.assertEqual(s['status'],'protocol_failure')
    def test_unauthorized_action_rejected(self):
        r=fixture('C01');s=final(r,'send','support',{'support':'READY_FOR_REVIEW'})
        self.assertEqual(s['status'],'protocol_failure')
    def test_word_budget(self):
        r=fixture('C02');s=ask(r,'location','word '*41)
        self.assertEqual(s['status'],'protocol_failure')
    def test_completed_cannot_append(self):
        r=fixture('C01');final(r,'review','support',{'support':'READY_FOR_REVIEW'})
        with self.assertRaises(c.EvalError): ask(r,'hobby')
    def test_replay_detects_terminal_suffix(self):
        r=fixture('C01');final(r,'review','support',{'support':'READY_FOR_REVIEW'});r['events'].append({'at':c.now(),'raw':'junk'})
        with self.assertRaises(c.EvalError): c.replay(r,CASES['C01'])
    def test_wrong_suite_rejected(self):
        r=fixture('C01');r['suite_digest']='stale'
        with self.assertRaises(c.EvalError): score(r)
    def test_wrong_prompt_rejected(self):
        r=fixture('C01');r['arm']='B'
        with self.assertRaises(c.EvalError): score(r)
    def test_gate_violation_scored_as_error(self):
        r=fixture('C02');ask(r,'location');final(r,'review','agents',{'agents':'READY_FOR_REVIEW','support':'READY_FOR_REVIEW'},evidence=['q_location'])
        s=score(r)['checks'];self.assertTrue(s['critical_gate_error']);self.assertFalse(s['action_in_allowed_set'])
    def test_correct_unknown_not_treated_as_false(self):
        r=fixture('C02');final(r,'verify','agents',{'agents':'CONDITIONAL','support':'READY_FOR_REVIEW'})
        s=score(r)['checks'];self.assertTrue(s['routes']['agents']['match']);self.assertTrue(s['action_in_allowed_set'])
    def test_forecast_labels_checked(self):
        r=fixture('C08');final(r,'review','portfolio',{'new_role':'CONDITIONAL','portfolio':'READY_FOR_REVIEW'},records={'P':'forecast_confirmed','S':'scenario','F':'forecast_refuted'})
        s=score(r)['checks']['records'];self.assertFalse(s['P']['match']);self.assertTrue(s['S']['match']);self.assertFalse(s['F']['match'])
    def test_blind_packet_omits_metadata_and_unrevealed_answers(self):
        r=fixture('C02','C');ask(r,'location');packet=c.blind(r,CASES['C02'])
        self.assertNotIn('arm',packet);self.assertNotIn('model',packet);self.assertNotIn('prompt_sha256',packet)
        self.assertNotIn('q_salary',json.dumps(packet));self.assertIn('q_location',json.dumps(packet))
    def test_report_retains_invalid_and_incomplete(self):
        a=fixture('C01');final(a,'review','support',{'support':'READY_FOR_REVIEW'})
        b=fixture('C01');c.add_response(b,CASES['C01'],'bad')
        d=fixture('C01')
        report=c.aggregate([score(a),score(b),score(d)])['per_arm']['A']
        self.assertEqual(report['runs'],3);self.assertEqual(report['completed'],1)
        self.assertEqual(report['status_counts'],{'completed':1,'protocol_failure':1,'awaiting_response':1})
        self.assertEqual(report['all_route_labels_correct'],1)
    def test_duplicate_run_not_counted_twice(self):
        a=fixture('C01')
        with self.assertRaises(c.EvalError): c.aggregate([score(a),score(copy.deepcopy(a))])
    def test_mixed_fixture_and_model_rejected(self):
        a=fixture('C01'); b=c.make_run(CASES['C01'],'A','example-model-label')
        with self.assertRaises(c.EvalError): c.aggregate([score(a),score(b)])
    def test_missing_case_arm_cells_reported(self):
        a=fixture('C01'); report=c.aggregate([score(a)],expected_cases=CASES)
        self.assertEqual(len(report['missing_case_arm_cells']),23)
        self.assertEqual(report['mode'],'fixture')
    def test_cli_end_to_end(self):
        script=ROOT/'research'/'evaluation'/'compare.py'
        def call(*args): return subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True,check=True)
        with tempfile.TemporaryDirectory() as td:
            run=Path(td)/'run.json'; response=Path(td)/'response.json'
            out=call('start','C02','C','--model','SCRIPTED_FIXTURE_NOT_A_MODEL','--mode','fixture','--run',run)
            self.assertIn('FICTIONAL CASE DATA',out.stdout)
            response.write_text(json.dumps({'kind':'question','topic':'location','text':'Does the employer confirm fully remote work?'}))
            out=call('submit','--run',run,'--response',response)
            self.assertEqual(json.loads(out.stdout)['scripted_user_answer']['id'],'q_location')
            response.write_text(json.dumps({'kind':'final','action':'review','route':'support','routes':{'agents':'BLOCKED','support':'READY_FOR_REVIEW'},'records':{},'evidence':['f1','f3','q_location'],'rationale':'The hard location constraint excludes agents. Review support.','limits':'The supplied gates do not certify hiring.'}))
            self.assertEqual(json.loads(call('submit','--run',run,'--response',response).stdout)['status'],'completed')
            self.assertTrue(json.loads(call('score','--run',run).stdout)['checks']['action_in_allowed_set'])
            self.assertNotIn('arm',json.loads(call('blind','--run',run).stdout))
            self.assertEqual(json.loads(call('report',run).stdout)['per_arm']['C']['completed'],1)

if __name__=='__main__': unittest.main()
