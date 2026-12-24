"""TEMP-only schema-1.1 owner-policy tests, not genuine release evidence."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import check_contract as cc


def write(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n',encoding='utf-8')


class V311OwnerOverride(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-v311-override-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.route=self.root/'templates/route-manifest.json'
        self.gate=json.loads((ROOT/'templates/route-manifest.json').read_text())['stable_release_gate']
        self.evidence=self.root/'release-evidence/v3.11.0'
        self.receipt_path=self.evidence/'maintainer-override.json'
        self.verification_path=self.evidence/'local-verification.json'
        self.reset()

    def reset(self):
        write(self.root/'package.json',{'version':'3.11.0'})
        # All fake check records exist solely in this TEMP synthetic gate fixture.
        write(self.route,{'stable_release_gate':self.gate})
        checks=self.gate['maintainer_override']['required_checks']
        assert len(checks)==27 and len(set(checks))==27
        self.verification={
            'schema_version':'1.0','release_version':'3.11.0','candidate_version':'3.11.0-rc.2',
            'candidate_skill_commit':'2'*40,'candidate_tag_object_sha':'3'*40,
            'generated_at':'2026-07-09T00:05:00Z',
            'environment':{'os':'SYNTHETIC TEST ONLY','architecture':'fixture',
                           'python_versions':['fixture'],'node_versions':['fixture']},
            'commands':[{'id':check,'command':'SYNTHETIC TEST ONLY '+check,
                         'runtime':'fixture','exit_code':0,'result':'passed'} for check in checks],
            'summary':{'passed':27,'failed':0},
        }
        self.receipt={
            'schema_version':'1.1','authorization_timing':'post_candidate_owner_direction',
            'policy_deviation_paths':[],'policy_deviation_sha256':{},
            'release_version':'3.11.0','release_tag':'v3.11.0',
            'candidate_version':'3.11.0-rc.2','candidate_skill_commit':'2'*40,
            'candidate_tag':'v3.11.0-rc.2','candidate_tag_object_sha':'3'*40,
            'repository':'d-init-d/d-research-skill','decision':'approved_with_waivers',
            'maintainer':{'login':'d-init-d','role':'repository_owner'},
            'authorized_at':'2026-07-09T00:06:00Z',
            'waivers':['independent_reviewer','live_dogfood'],
            'reason':'SYNTHETIC TEST ONLY: exercise exact post-verification owner authorization schema.',
            'risk_acceptance':{'independent_reviewer':'SYNTHETIC TEST ONLY independent human review absent.',
                               'live_dogfood':'SYNTHETIC TEST ONLY comparative live benchmark not run.'},
            'local_verification':{},
        }
        self.rebind()

    def rebind(self):
        write(self.verification_path,self.verification)
        self.receipt['local_verification']={'path':self.verification_path.relative_to(self.root).as_posix(),
                                             'sha256':cc._sha256_path(self.verification_path)}
        write(self.receipt_path,self.receipt)

    def query(self, waiver='live_dogfood', tag='v3.11.0', **kwargs):
        return cc.check_release_waiver(waiver,tag,self.root,**kwargs)

    def test_complete_synthetic_schema_and_exact_ref_binding(self):
        self.assertEqual(cc.check_stable_release_evidence(self.root),[])
        for waiver in ('live_dogfood','independent_reviewer'):
            self.assertEqual(self.query(waiver,expected_candidate_commit='2'*40,
                                        expected_candidate_tag_object='3'*40),[])
            self.assertTrue(self.query(waiver,expected_candidate_commit='9'*40))
            self.assertTrue(self.query(waiver,expected_candidate_tag_object='9'*40))

    def test_other_requirements_never_waived_and_rc_query_not_approval(self):
        for waiver in ('github_verified_candidate_tag','github_verified_release_tag',
                       'exact_release_sha_ci','source_archive','provenance_attestation'):
            self.assertTrue(self.query(waiver))
        for version in ('3.11.0-rc.1','3.11.0-rc.2','3.11.0-rc.3','3.12.0'):
            write(self.root/'package.json',{'version':version})
            self.assertTrue(self.query(tag='v'+version))

    def test_stable_query_requires_actual_artifact_paths_and_exact_checks(self):
        self.receipt_path.unlink();self.assertTrue(self.query());self.reset()
        self.verification_path.unlink();self.assertTrue(self.query());self.reset()
        self.verification_path.write_bytes(self.verification_path.read_bytes()+b'\n')
        self.assertTrue(any('hash mismatch' in e for e in self.query()))
        for mutation in ('missing','failed','duplicate','wrong_runtime','wrong_candidate','wrong_tag','future'):
            self.reset()
            if mutation=='missing':self.verification['commands'].pop()
            elif mutation=='failed':self.verification['commands'][0].update(exit_code=1,result='failed')
            elif mutation=='duplicate':self.verification['commands'].append(self.verification['commands'][0])
            elif mutation=='wrong_runtime':self.verification['commands'][0]['runtime']=''
            elif mutation=='wrong_candidate':self.verification['candidate_skill_commit']='9'*40
            elif mutation=='wrong_tag':self.verification['candidate_tag_object_sha']='9'*40
            elif mutation=='future':self.verification['generated_at']='2026-07-09T00:07:00Z'
            self.rebind()
            with self.subTest(mutation=mutation):self.assertTrue(self.query())

    def test_receipt_scope_chronology_and_paths(self):
        for key,value in [('repository','other/repo'),('maintainer',{'login':'other','role':'repository_owner'}),
                          ('waivers',['live_dogfood']),('candidate_version','3.11.0-rc.1'),
                          ('candidate_tag','v3.11.0-rc.1'),('release_tag','v3.12.0'),
                          ('authorized_at','2026-07-09T00:04:00Z'),('decision','approved'),
                          ('policy_deviation_paths',['scripts/check_contract.py']),
                          ('risk_acceptance',{}),('reason','OK')]:
            self.reset();self.receipt[key]=value;write(self.receipt_path,self.receipt)
            with self.subTest(key=key):self.assertTrue(self.query())
        self.reset();self.receipt_path.write_text('{"schema_version":"1.1","schema_version":"1.1"}')
        self.assertTrue(self.query())

    def test_outer_gate_exact_and_fail_closed(self):
        for key,value in [('full_ci',{}),('baseline_tag',{}),('candidate_tag',{}),('release_tag',{}),
                          ('run_evidence',{}),('tiers',{}),('promotion_mode','live_evidence'),
                          ('maintainer_override',{}),('required_baseline_version','3.4.1')]:
            g=copy.deepcopy(self.gate);g[key]=value;write(self.route,{'stable_release_gate':g})
            with self.subTest(key=key):
                self.assertTrue(any(f'gate {key}' in e for e in self.query()))
                self.assertTrue(cc.check_stable_release_evidence(self.root))
        for key,field,value in [('full_ci','exact_release_sha',False),('full_ci','exact_candidate_sha',1),
                                ('baseline_tag','expected_tag_object_sha','9'*40),
                                ('candidate_tag','github_verified',False),('release_tag','annotated',False),
                                ('maintainer_override','required_checks',[]),
                                ('maintainer_override','policy_deviation_paths',['scripts/check_contract.py'])]:
            g=copy.deepcopy(self.gate);g[key][field]=value;write(self.route,{'stable_release_gate':g})
            self.assertTrue(any(f'gate {key}' in e for e in self.query()))

    def test_post_rc_policy_paths_remain_forbidden(self):
        for path in ('scripts/check_contract.py','templates/route-manifest.json','.github/workflows/release-source-archive.yml'):
            self.assertFalse(cc.is_allowed_post_rc_change(path,'3.11.0'))
        self.assertTrue(cc.is_allowed_post_rc_change('release-evidence/v3.11.0/maintainer-override.json','3.11.0'))
        self.assertEqual(cc._maintainer_override_policy('3.11.0')['policy_deviation_paths'],())
        self.assertEqual(cc._maintainer_override_policy('3.10.0')['candidate'],'3.10.0-rc.1')

    def test_actual_cli_full_receipt_and_ref(self):
        script=self.root/'scripts/check_contract.py';script.parent.mkdir();script.write_bytes((ROOT/'scripts/check_contract.py').read_bytes())
        base=[sys.executable,'-B',str(script),'--release-tag','v3.11.0','--require-release-waiver','live_dogfood']
        for extra,expected in [(['--candidate-commit','2'*40],0),(['--candidate-tag-object','9'*40],1)]:
            cp=subprocess.run(base+extra,cwd=self.root,capture_output=True,text=True)
            print(json.dumps({'synthetic_temp_cli':base+extra,'exit':cp.returncode,'stdout':cp.stdout,'stderr':cp.stderr}))
            self.assertEqual(cp.returncode,expected,cp.stderr)
        self.receipt_path.unlink();cp=subprocess.run(base,cwd=self.root,capture_output=True,text=True)
        self.assertEqual(cp.returncode,1,cp.stderr)
        self.assertNotIn('Traceback',cp.stderr)


if __name__=='__main__':unittest.main(verbosity=2)
