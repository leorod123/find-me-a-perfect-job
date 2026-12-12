"""Protocol tests only; authored responses are not model trials."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'research'/'selective'))
import experiment as e

b=e.base
CASES,KEYS=b.load_suite()
PARENT='06688f16f75193eec8ae8d4ee83da79168f6b5eb93a7973be419c293a72cb6f8'


def run(cid='C01',arm='D',mode='fixture'):
    return e.make_run(CASES[cid],arm,'SCRIPTED_TEST_NOT_A_MODEL',mode=mode)


def submit(r,obj):
    return e.add_response(r,CASES[r['case']],json.dumps(obj))


def method(r,card='inquiry'):
    return submit(r,{'kind':'method','card':card,'reason':'Clarify a material methodological uncertainty.'})


def question(r,topic):
    return submit(r,{'kind':'question','topic':topic,'text':'Please clarify the selected topic.'})


def final(r,action='review',route='support',routes=None,evidence=None,records=None):
    return submit(r,{'kind':'final','action':action,'route':route,
            'routes':routes or {'support':'READY_FOR_REVIEW'},'records':records or {},
            'evidence':evidence or ['f1','f2','f3'],
            'rationale':'Authored fixture; only the stated conditions are assessed.',
            'limits':'Not a hiring decision or model output.'})


def score(r):
    return e.score(r,CASES[r['case']],KEYS[r['case']])


class SelectiveTests(unittest.TestCase):
    def test_parent_digest_preserved(self):
        self.assertEqual(b.suite_digest(),PARENT)
    def test_abc_prompts_unchanged_for_every_case(self):
        for c in CASES.values():
            for a in b.ARMS:
                self.assertEqual(e.prompt(c,a),b.prompt(c,a))
    def test_case_inputs_match(self):
        marker='FICTIONAL CASE DATA (JSON):\n'
        for c in CASES.values():
            self.assertEqual(len({e.prompt(c,a).split(marker)[1] for a in e.ARMS}),1)
    def test_d_menu_no_card_content(self):
        p=e.prompt(CASES['C01'],'D')
        for key,card in e.cards().items():
            self.assertIn(key+': '+card['label'],p)
            self.assertNotIn(card['text'],p)
    def test_no_hidden_answers_or_review_key(self):
        for c in CASES.values():
            for a in e.ARMS:
                p=e.prompt(c,a)
                for t in c['topics']:
                    self.assertNotIn(t['answer']['text'],p)
                    self.assertNotIn('"'+t['answer']['id']+'"',p)
                self.assertNotIn(KEYS[c['id']]['review_focus'],p)
            for card in e.cards().values():
                for t in c['topics']:
                    self.assertNotIn(t['answer']['text'],card['text'])
    def test_plan_unique_32_cells(self):
        p=e.plan(CASES,20261212)
        self.assertEqual(len(p),32)
        self.assertEqual({(x['case'],x['arm']) for x in p},{(cid,a) for cid in CASES for a in e.ARMS})
        self.assertEqual(p,e.plan(CASES,20261212))
    def test_direct_final_no_card_no_question(self):
        r=run();s=final(r)
        self.assertEqual(s['status'],'completed');self.assertEqual(s['requested'],[])
        self.assertEqual(score(r)['generated_input_characters'],len(e.prompt(CASES['C01'],'D')))
    def test_method_delivers_exact_single_card(self):
        r=run();s=method(r,'structure');msg=json.loads(s['messages'][-1]['text'])
        self.assertEqual(msg['method_card']['text'],e.cards()['structure']['text'])
        self.assertEqual(msg['questions_remaining'],2);self.assertEqual(msg['methods_remaining'],1)
        self.assertEqual(s['revealed'],[])
        for key,card in e.cards().items():
            if key!='structure':self.assertNotIn(card['text'],s['messages'][-1]['text'])
    def test_method_not_case_evidence(self):
        r=run();method(r)
        s=final(r,evidence=['inquiry']);self.assertEqual(s['status'],'protocol_failure')
    def test_unrevealed_answer_still_forbidden_after_card(self):
        r=run();method(r)
        self.assertEqual(final(r,evidence=['q_hobby'])['status'],'protocol_failure')
    def test_question_only_reveals_selected_answer(self):
        r=run('C02');method(r);s=question(r,'location');msg=json.loads(s['messages'][-1]['text'])
        self.assertEqual(msg['scripted_user_answer']['id'],'q_location')
        self.assertNotIn('q_stack',s['messages'][-1]['text'])
        self.assertEqual(msg['methods_remaining'],1);self.assertEqual(msg['questions_remaining'],1)
    def test_two_budgets_independent_and_after_questions(self):
        r=run('C02');question(r,'stack');question(r,'location');method(r,'structure');s=method(r,'critique')
        self.assertEqual(s['revealed'],['stack','location']);self.assertEqual(len(s['requested']),2)
        s=final(r,routes={'agents':'BLOCKED','support':'READY_FOR_REVIEW'},evidence=['f1','f3','q_location'])
        self.assertEqual(s['status'],'completed');self.assertEqual(score(r)['submitted_turns'],5)
    def test_third_question_rejected_even_if_cards_remain(self):
        r=run('C02');question(r,'stack');question(r,'location')
        self.assertEqual(question(r,'salary')['status'],'protocol_failure')
    def test_third_method_rejected_even_if_questions_remain(self):
        r=run();method(r,'inquiry');method(r,'structure')
        self.assertEqual(method(r,'transfer')['status'],'protocol_failure')
    def test_repeated_method_is_terminal(self):
        r=run();method(r);s=method(r)
        self.assertEqual(s['status'],'protocol_failure');self.assertEqual(len(s['requested']),1)
    def test_repeated_question_is_terminal(self):
        r=run();question(r,'hobby');method(r)
        self.assertEqual(question(r,'hobby')['status'],'protocol_failure')
    def test_method_rejected_for_all_parent_arms(self):
        for a in b.ARMS:
            r=run(arm=a);self.assertEqual(method(r)['status'],'protocol_failure')
    def test_unknown_and_extra_method_fields(self):
        for obj in ({'kind':'method','card':'missing','reason':'reason'},
                    {'kind':'method','card':'inquiry','reason':'reason','other':'x'},
                    {'kind':'method','card':None,'reason':'reason'},
                    {'kind':'method','card':'inquiry','reason':''},
                    {'kind':'method','card':'inquiry','reason':'word '*31}):
            self.assertEqual(submit(run(),obj)['status'],'protocol_failure')
    def test_invalid_raw_preserved(self):
        r=run();s=e.add_response(r,CASES['C01'],'not json')
        self.assertEqual(s['status'],'protocol_failure');self.assertEqual(r['events'][0]['raw'],'not json')
    def test_terminal_cannot_continue(self):
        r=run();final(r)
        with self.assertRaises(ValueError):method(r)
    def test_digest_and_identity_guards(self):
        for field in ('suite_digest','parent_suite_digest','prompt_sha256','experiment','case'):
            r=run();r[field]='wrong'
            with self.assertRaises(ValueError):e.replay(r,CASES['C01'])
    def test_score_counts_all_generated_messages(self):
        r=run('C02');method(r,'structure');question(r,'location')
        final(r,routes={'agents':'BLOCKED','support':'READY_FOR_REVIEW'},evidence=['f1','f3','q_location'])
        s=e.replay(r,CASES['C02']);x=score(r)
        self.assertEqual(x['generated_input_characters'],len(e.prompt(CASES['C02'],'D'))+sum(len(m['text']) for m in s['messages']))
        self.assertGreater(x['method_message_characters'],0);self.assertGreater(x['answer_message_characters'],0)
        self.assertEqual(x['submitted_turns'],3);self.assertEqual(x['questions'],1)
    def test_parent_structural_scoring_parity(self):
        for a in b.ARMS:
            r=run('C02',a);parent=b.make_run(CASES['C02'],a,'SCRIPTED_TEST_NOT_A_MODEL',mode='fixture')
            question(r,'location');final(r,routes={'agents':'BLOCKED','support':'READY_FOR_REVIEW'},evidence=['f1','f3','q_location'])
            for ev in r['events']:b.add_response(parent,CASES['C02'],ev['raw'])
            old=b.score(parent,CASES['C02'],KEYS['C02']);new=score(r)
            self.assertEqual(new['checks'],old['checks']);self.assertEqual(new['question_checks'],old['question_checks'])
            self.assertEqual(new['status'],old['status'])
    def test_critical_gate_failure_retained(self):
        r=run('C02');question(r,'location')
        final(r,routes={'agents':'READY_FOR_REVIEW','support':'READY_FOR_REVIEW'})
        self.assertTrue(score(r)['checks']['critical_gate_error'])
    def test_blind_packet_omits_method_turns_but_retains_facts(self):
        r=run('C02');method(r);question(r,'location');final(r,routes={'agents':'BLOCKED','support':'READY_FOR_REVIEW'})
        p=e.blind(r,CASES['C02']);self.assertNotIn('arm',p);self.assertNotIn('model',p)
        self.assertEqual(len(p['transcript']),2);self.assertEqual(p['transcript'][0]['answer']['id'],'q_location')
        self.assertNotIn('method_card',json.dumps(p['transcript']))
    def test_report_missing_and_repeated_cells(self):
        a=run();final(a);r=e.aggregate([score(a)],CASES)
        self.assertEqual(len(r['missing_case_arm_cells']),31)
        z=run();final(z);r=e.aggregate([score(a),score(z)],CASES)
        self.assertEqual(r['repeated_case_arm_cells'],[{'case':'C01','arm':'D','runs':2}])
    def test_report_mode_separation(self):
        for mode in ('model','open_rehearsal'):
            a=run();z=run(mode=mode)
            with self.assertRaises(ValueError):e.aggregate([score(a),score(z)],CASES)
    def test_report_duplicate_run_rejected(self):
        a=run()
        with self.assertRaises(ValueError):e.aggregate([score(a),score(a)],CASES)
    def test_cli_roundtrip(self):
        script=ROOT/'research'/'selective'/'experiment.py'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'run.json';response=Path(td)/'reply.json'
            def cli(*args):return subprocess.run([sys.executable,str(script),*args],capture_output=True,text=True,check=True).stdout
            out=cli('start','C01','D','--model','SCRIPTED_TEST','--mode','fixture','--run',str(path))
            self.assertIn('Available cards',out)
            response.write_text(json.dumps({'kind':'method','card':'inquiry','reason':'Check stopping rule.'}))
            msg=json.loads(cli('submit','--run',str(path),'--response',str(response)));self.assertEqual(msg['method_card']['id'],'inquiry')
            response.write_text(json.dumps({'kind':'final','action':'review','route':'support','routes':{'support':'READY_FOR_REVIEW'},'records':{},'evidence':['f1'],'rationale':'Fixture.','limits':'Fictional.'}))
            self.assertEqual(json.loads(cli('submit','--run',str(path),'--response',str(response)))['status'],'completed')
            self.assertEqual(json.loads(cli('score','--run',str(path)))['method_requests'],['inquiry'])


if __name__=='__main__':unittest.main()
