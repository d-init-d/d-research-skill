"""Reviewer-only RC2 policy regressions. Every run is a TEMP synthetic fixture.

These tests exercise validation, not actual agent runs, GitHub signatures or CI.
"""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contract as cc
from reviewer_only_fixture import build_legacy


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


class ReviewerOnlyWaiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='reviewer-policy-synthetic-')
        cls.directory = Path(cls.temp.name)
        cls.legacy = build_legacy(cls.directory)
        cls.template = cls.directory / 'rc2-template'
        shutil.copytree(cls.legacy, cls.template)
        # Convert ONLY synthetic TEMP fixtures, never relabel actual RC1 runs.
        for path in cls.template.rglob('*.json'):
            path.write_text(path.read_text().replace('3.2.0-rc.1', '3.11.0-rc.2')
                            .replace('3.2.0', '3.11.0').replace('3.1.1', '3.4.2'))
        (cls.template / 'release-evidence/v3.2.0').rename(cls.template / 'release-evidence/v3.11.0')
        route_path = cls.template / 'templates/route-manifest.json'
        route = read(route_path)
        route['stable_release_gate'] = read(ROOT / 'templates/route-manifest.json')['stable_release_gate']
        write(route_path, route)
        evidence = cls.template / 'release-evidence/v3.11.0'
        promotion_path = evidence / 'promotion.json'
        promotion = read(promotion_path)
        promotion['schema_version'] = '1.3'
        promotion['baseline_tag_object_sha'] = route['stable_release_gate']['baseline_tag']['expected_tag_object_sha']
        promotion.pop('reviewer_signoff_path')
        promotion['reviewer_waiver_path'] = cc._REVIEWER_ONLY_POLICY['manifest_path']
        harness = cc._load_eval_harness(cls.template)
        for tier in ('tier1', 'tier2'):
            bench = read(cls.template / route['stable_release_gate']['tiers'][tier]['bench_path'])
            for side in ('baseline', 'candidate'):
                scores = evidence / f'{tier}-{side}-scores.json'
                write(scores, harness.build_score_record(
                    bench, evidence / 'runs' / f'{tier}-{side}',
                    threshold=0.7 if tier == 'tier1' else None,
                    frozen_timestamp='2026-07-09T10:00:00Z', canonical_layout=True))
                promotion['tiers'][tier][f'{side}_scores']['sha256'] = cc._sha256_path(scores)
        write(promotion_path, promotion)
        (evidence / 'reviewer-signoff.json').unlink()
        report_path = evidence / 'agent-review.json'
        # Synthetic fixture identity only; no actual human, model or session claimed.
        write(report_path, {
            'schema_version':'1.3', 'disposition':'accepted_for_promotion',
            'reviewer':{'agent':'SYNTHETIC TEST ONLY','session_id':'synthetic-fixture-session'},
            'release_version':'3.11.0','candidate_version':'3.11.0-rc.2',
            'candidate_tag':'v3.11.0-rc.2','candidate_skill_commit':'2'*40,
            'candidate_tag_object_sha':'3'*40,
            'promotion_manifest_sha256':cc._sha256_path(promotion_path),
            'reviewed_at':'2026-07-09T13:00:00Z',
            'review_scope':{'raw_artifacts_reviewed':True,'score_recomputation_reviewed':True},
            'unresolved_blocking_findings':[], 'assurance':copy.deepcopy(cc._REVIEWER_ONLY_ASSURANCE),
        })
        receipt = {
            'schema_version': '1.3', 'release_version': '3.11.0',
            'candidate_version': '3.11.0-rc.2',
            'candidate_skill_commit': '2' * 40, 'candidate_tag': 'v3.11.0-rc.2',
            'candidate_tag_object_sha': '3' * 40,
            'repository': 'd-init-d/d-research-skill',
            'decision': 'approved_with_reviewer_waiver',
            'maintainer': {'login': 'd-init-d', 'role': 'repository_owner'},
            'authorized_at': '2026-07-09T11:00:00Z',
            'reviewed_at': '2026-07-09T13:00:00Z',
            'waivers': ['independent_reviewer'],
            'promotion_manifest_sha256': cc._sha256_path(promotion_path),
            'agent_review': {'path': cc._REVIEWER_ONLY_POLICY['agent_review_path'],
                             'sha256': cc._sha256_path(report_path)},
            'assurance': copy.deepcopy(cc._REVIEWER_ONLY_ASSURANCE),
            'reason': 'Synthetic test only: exercise repository owner authorization to waive independent human GitHub review without changing live evidence requirements.',
            'risk_acceptance': 'Synthetic test only: independent human review is absent and live agent execution origin remains unverified despite hash-bound artifact review.',
        }
        write(evidence / 'reviewer-waiver.json', receipt)
        assert len(list((evidence / 'runs').rglob('run-result.json'))) == 128
        cls.clean = {p.relative_to(cls.template): p.read_bytes()
                     for p in cls.template.rglob('*') if p.is_file()}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.work = Path(tempfile.mkdtemp(dir=self.directory, prefix='case-'))
        self.restore()

    def restore(self):
        for p in self.work.rglob('*'):
            if p.is_file() or p.is_symlink():
                p.unlink()
        for rel, data in self.clean.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.evidence = self.work / 'release-evidence/v3.11.0'
        self.promotion_path = self.evidence / 'promotion.json'
        self.receipt_path = self.evidence / 'reviewer-waiver.json'
        self.route_path = self.work / 'templates/route-manifest.json'
        self.sample = sorted((self.evidence / 'runs/tier1-candidate').glob('*/run-result.json'))[0]

    def tearDown(self):
        shutil.rmtree(self.work)

    def query(self, **kwargs):
        return cc.check_release_waiver('independent_reviewer', 'v3.11.0', self.work, **kwargs)

    def refresh_promotion_hash(self):
        receipt = read(self.receipt_path)
        receipt['promotion_manifest_sha256'] = cc._sha256_path(self.promotion_path)
        report_path=self.evidence/'agent-review.json'
        report=read(report_path); report['promotion_manifest_sha256']=receipt['promotion_manifest_sha256']
        write(report_path,report);receipt['agent_review']['sha256']=cc._sha256_path(report_path)
        write(self.receipt_path, receipt)

    def test_complete_128_run_positive_and_reference_bindings(self):
        self.assertEqual(cc.check_stable_release_evidence(self.work), [])
        self.assertEqual(self.query(expected_candidate_commit='2'*40,
                                    expected_baseline_commit='1'*40,
                                    expected_candidate_tag_object='3'*40,
                                    expected_baseline_tag_object=cc._REVIEWER_ONLY_OUTER_GATE['baseline_tag']['expected_tag_object_sha']), [])
        for name in ('expected_candidate_commit', 'expected_baseline_commit',
                     'expected_candidate_tag_object', 'expected_baseline_tag_object'):
            with self.subTest(binding=name):
                self.assertTrue(self.query(**{name:'9'*40}))

    def test_actual_cli_waiver_query_checks_full_evidence_and_ref_arguments(self):
        script = self.work / 'scripts/check_contract.py'
        script.write_bytes((ROOT / 'scripts/check_contract.py').read_bytes())
        base = [sys.executable, '-B', str(script), '--release-tag', 'v3.11.0',
                '--require-release-waiver', 'independent_reviewer']
        for args, expected in [(['--candidate-commit', '2'*40], 0),
                               (['--candidate-commit', '9'*40], 1)]:
            result = subprocess.run(base + args, cwd=self.work, capture_output=True, text=True)
            print(json.dumps({'synthetic_temp_cli': base + args, 'exit': result.returncode,
                              'stdout': result.stdout, 'stderr': result.stderr}))
            self.assertEqual(result.returncode, expected, result.stderr)
        self.sample.unlink()
        result = subprocess.run(base, cwd=self.work, capture_output=True, text=True)
        print(json.dumps({'synthetic_temp_cli': base, 'exit': result.returncode,
                          'stdout': result.stdout, 'stderr': result.stderr}))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_only_human_review_stable_query_is_authorized(self):
        for waiver in ('live_dogfood', 'github_verified_candidate_tag',
                       'github_verified_release_tag', 'exact_candidate_sha_ci'):
            with self.subTest(waiver=waiver):
                errors = cc.check_release_waiver(waiver, 'v3.11.0', self.work)
                self.assertTrue(any('only independent_reviewer' in e for e in errors), errors)
        for version in ('3.11.0-rc.1', '3.11.0-rc.2', '3.11.0-rc.3', '3.12.0'):
            write(self.work/'package.json', {'version':version})
            self.assertTrue(cc.check_release_waiver('independent_reviewer', 'v'+version, self.work))

    def test_policy_is_exact_and_version_scoped(self):
        mutations = [
            ('required_repository', 'someone/else'), ('required_maintainer_login', 'other'),
            ('required_waivers', ['independent_reviewer','live_dogfood']),
            ('allowed_candidate_version', '3.11.0-rc.1'), ('allowed_release_version','3.12.0'),
            ('schema_version','1.2'), ('extra', True),
            ('non_waivable', {'complete_live_dogfood':False}),
        ]
        for key, value in mutations:
            with self.subTest(policy=key):
                self.restore(); route = read(self.route_path)
                route['stable_release_gate']['reviewer_only_waiver'][key] = value
                write(self.route_path, route)
                self.assertTrue(any('policy' in e for e in self.query()))
        for key, value in [('promotion_mode','maintainer_override'),
                           ('required_candidate_version','3.11.0-rc.1'),
                           ('maintainer_override',{})]:
            self.restore(); route=read(self.route_path)
            route['stable_release_gate'][key]=value; write(self.route_path,route)
            self.assertTrue(self.query())

    def test_outer_gate_cannot_be_empty_weakened_or_repointed(self):
        for key, value in [('full_ci', {}), ('run_evidence', {}), ('candidate_tag', {}),
                           ('release_tag', {}), ('baseline_tag', {}), ('tiers', {}),
                           ('required_baseline_version','3.4.1'),
                           ('promotion_manifest_path','other/v{version}/promotion.json')]:
            with self.subTest(gate=key):
                self.restore(); route=read(self.route_path)
                route['stable_release_gate'][key]=value;write(self.route_path,route)
                for errors in (self.query(),cc.check_stable_release_evidence(self.work)):
                    self.assertTrue(any(f'outer gate {key}' in e for e in errors),errors)
        for key, field, value in [('full_ci','exact_release_sha',False),
                                   ('full_ci','exact_candidate_sha',1),
                                   ('baseline_tag','expected_tag_object_sha','9'*40),
                                   ('candidate_tag','github_verified',False),
                                   ('release_tag','annotated',False),
                                   ('run_evidence','recompute_scores',False),
                                   ('tier1','pass_threshold',0.1),
                                   ('tier2','bench_path','wrong.json')]:
            self.restore();route=read(self.route_path); gate=route['stable_release_gate']
            if key in ('tier1','tier2'):
                gate['tiers'][key][field]=value; expected='tiers'
            else:
                gate[key][field]=value; expected=key
            write(self.route_path,route)
            self.assertTrue(any(f'outer gate {expected}' in e for e in self.query()))

    def test_report_hash_rebinding_cannot_hide_rejection_or_wrong_identity(self):
        report_path=self.evidence/'agent-review.json'
        for key,value in [('disposition','REJECTED'),('review_scope',{}),
                          ('reviewer',{'agent':'unknown','session_id':'none'}),
                          ('reviewer',{'agent':'SYNTHETIC','session_id':''}),
                          ('candidate_skill_commit','9'*40),('candidate_tag','v3.11.0-rc.1'),
                          ('candidate_tag_object_sha','9'*40),('promotion_manifest_sha256','sha256:'+'0'*64),
                          ('reviewed_at','2026-07-09T12:30:00Z'),
                          ('unresolved_blocking_findings',['P1 unresolved']),
                          ('assurance',{'github_review':'APPROVED'}),('model','unverified model')]:
            with self.subTest(field=key):
                self.restore(); report=read(report_path);report[key]=value;write(report_path,report)
                receipt=read(self.receipt_path);receipt['agent_review']['sha256']=cc._sha256_path(report_path)
                write(self.receipt_path,receipt)
                errors=self.query()
                self.assertTrue(any('agent review report' in e for e in errors),errors)
                self.assertNotIn('reviewer-only agent review report sha256 mismatch', errors)
        self.restore();report_path.write_text('REJECTED: no review was performed.\n')
        receipt=read(self.receipt_path);receipt['agent_review']['sha256']=cc._sha256_path(report_path)
        write(self.receipt_path,receipt)
        self.assertTrue(any('agent review report is unreadable' in e for e in self.query()))

    def test_python_unit_ci_runs_focused_regressions(self):
        workflow=(ROOT/'.github/workflows/lint-and-self-test.yml').read_text()
        job=workflow.split('  python-unit:',1)[1].split('  optional-python-backends:',1)[0]
        self.assertIn('run: python -B tests/test_reviewer_only_waiver.py',job)
        self.assertIn('python scripts/check_contract.py',job)

    def test_receipt_exact_keys_values_hashes_chronology(self):
        for key, value in [
            ('schema_version','1.2'),('release_version','3.12.0'),
            ('candidate_version','3.11.0-rc.1'), ('candidate_tag','v3.11.0-rc.1'),
            ('candidate_skill_commit','4'*40),('candidate_tag_object_sha','4'*40),
            ('repository','other/repo'),('decision','approved'),
            ('maintainer',{'login':'other','role':'repository_owner'}),
            ('waivers',['independent_reviewer','live_dogfood']),
            ('promotion_manifest_sha256','sha256:'+'0'*64),
            ('reviewed_at','2026-07-09T09:00:00Z'), ('reviewed_at','2026-07-09T12:00:00Z'),
            ('authorized_at','2026-07-09T12:30:00Z'), ('authorized_at',None),
            ('reason',''),('reason','OK'),('risk_acceptance','yes'),('risk_acceptance',False),('agent_review',[]),
            ('assurance',{'github_review':'APPROVED'}),('attestation',{})]:
            with self.subTest(field=key):
                self.restore(); value_doc=read(self.receipt_path)
                value_doc[key]=value; write(self.receipt_path,value_doc)
                errors=self.query()
                self.assertTrue(any('reviewer-only' in e for e in errors), errors)
        for raw in ('[]', '{}', '{"schema_version":"1.3","schema_version":"1.3"}',
                    '{"invalid":NaN}', 'null'):
            self.restore(); self.receipt_path.write_text(raw)
            self.assertTrue(self.query())

    def test_missing_tampered_and_noncanonical_review(self):
        report=self.evidence/'agent-review.json'
        for content in (None, b'', b'TAMPER'):
            self.restore()
            report.unlink() if content is None else report.write_bytes(content)
            self.assertTrue(self.query())
        for value in ('../agent-review.json', 'release-evidence/v3.11.0/./agent-review.json'):
            self.restore(); receipt=read(self.receipt_path)
            receipt['agent_review']['path']=value; write(self.receipt_path,receipt)
            self.assertTrue(self.query())
        self.restore(); self.receipt_path.unlink(); self.assertTrue(self.query())
        self.restore(); promotion=read(self.promotion_path)
        promotion['reviewer_waiver_path']='release-evidence/v3.11.0/./reviewer-waiver.json'
        write(self.promotion_path,promotion); self.refresh_promotion_hash()
        self.assertTrue(self.query())

    def test_all_live_runs_and_raw_hashes_still_mandatory(self):
        for name in ('run-result.json','raw-output.txt','raw-prompt.txt','evidence-ledger.csv'):
            with self.subTest(artifact=name):
                self.restore(); (self.sample.parent/name).unlink()
                self.assertTrue(self.query())
                self.restore(); p=self.sample.parent/name
                p.write_bytes(p.read_bytes()+b'TAMPER')
                self.assertTrue(self.query())

    def test_score_recomputation_not_only_file_hash(self):
        score_path=self.evidence/'tier1-candidate-scores.json'
        score=read(score_path)
        # Edit a genuine canonical score statistic and rebind its file hash.
        score['tasks'][0]['accuracy'] = 0.25
        write(score_path,score)
        promotion=read(self.promotion_path)
        promotion['tiers']['tier1']['candidate_scores']['sha256']=cc._sha256_path(score_path)
        write(self.promotion_path,promotion);self.refresh_promotion_hash()
        errors = self.query()
        self.assertTrue(any('canonical raw-run recomputation' in e for e in errors), errors)

    def test_candidate_runtime_evaluator_session_and_threshold_remain_bound(self):
        mutations = [('candidate_binding', {'version':'3.11.0-rc.1','skill_commit':'2'*40}),
                     ('evaluator_binding', {}), ('runtime', {}), ('status','not_run')]
        for key,value in mutations:
            with self.subTest(runfield=key):
                self.restore(); manifest=read(self.sample);manifest[key]=value
                write(self.sample,manifest);self.assertTrue(self.query())
        self.restore(); manifests=sorted((self.evidence/'runs').rglob('run-result.json'))
        m=read(manifests[1]);m['session_id']=read(manifests[0])['session_id']
        write(manifests[1],m);self.assertTrue(self.query())
        self.restore();route=read(self.route_path)
        route['stable_release_gate']['tiers']['tier1']['pass_threshold']=0.1
        write(self.route_path,route);self.assertTrue(self.query())

    def test_normal_human_review_schema_and_historical_overrides_unchanged(self):
        self.assertEqual(cc.check_stable_release_evidence(self.legacy), [])
        self.assertNotIn('3.11.0', cc._MAINTAINER_OVERRIDE_RELEASES)
        self.assertIsNotNone(cc._maintainer_override_policy('3.10.0'))
        # Absent waiver policy requires the ordinary schema/signoff, not implicit skip.
        route=read(self.route_path); route['stable_release_gate'].pop('reviewer_only_waiver')
        write(self.route_path,route);self.assertTrue(cc.check_stable_release_evidence(self.work))
        self.assertTrue(self.query())

    def test_post_rc_allowlist_has_not_expanded(self):
        for path in ('scripts/check_contract.py','templates/route-manifest.json',
                     '.github/workflows/release-source-archive.yml','scripts/execution_evidence.py'):
            self.assertFalse(cc.is_allowed_post_rc_change(path,'3.11.0'),path)
        for path in ('package.json','release-evidence/v3.11.0/reviewer-waiver.json',
                     'release-evidence/v3.11.0/agent-review.json','docs/release-v3.11.0.md'):
            self.assertTrue(cc.is_allowed_post_rc_change(path,'3.11.0'),path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
