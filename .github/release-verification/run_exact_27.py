#!/usr/bin/env python3
"""Supplemental verification, not a frozen receipt/authorization. No live dogfood."""
import argparse, datetime, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time

COMMIT = '7a08a88ab6c918f85a02e2ad2ffc26cd451fe87f'
PARENT = '6f1ba0e21ae3363ff065096c5faea433370cadb1'
PR_BASE = '299f205cbd65e5e825881427ff384226f534eb38'
TREE = '5f484b8f63e2701f4c82b85d22d5f54c2c2138a2'
SOURCE = 'ec00f560ae2ca4de471dd9a63cbf4455c2be5b13d6c5d16f3381a7bffc1af356'
BRANCH = 'refs/heads/verification/rc2-7a08a88'
ACTIONLINT_VERSION = '1.7.7'
ACTIONLINT_SHA256 = '023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757'
EXPECTED_IDS = ('npm_ci','node_self_test','python_self_test','runtime_self_test','artifact_self_test','artifact_build','package_check_after_bytecode','npm_pack_dry_run','ruff','compileall','node_syntax','internal_refs','decision_tree','docs_examples','contract','contract_self_test','bench_strict','quality_triple','promotion_anti_spoof','actionlint','git_diff_check','npm_audit','quick_validate','capability_superset','pytest','acceptance','browser_smoke')

def sha(data): return hashlib.sha256(data).hexdigest()
def json_digest(data): return sha(json.dumps(data, sort_keys=True, separators=(',',':')).encode())
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def require(ok, msg):
    if not ok: raise RuntimeError(msg)

def main():
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
    c=a.candidate.resolve();o=a.output.resolve();require(not o.is_relative_to(c),'Output must be outside candidate');o.mkdir(parents=True,exist_ok=False)
    logs=o/'logs';logs.mkdir(); records=[]; setup=[]; prepared=pathlib.Path(__file__).resolve().parent
    want=json.loads((prepared/'expected-source.json').read_text());require(len(want)==867 and json_digest(want)==SOURCE,'Expected map mismatch')
    run_meta={k:os.environ.get(k) for k in ('GITHUB_REPOSITORY','GITHUB_SHA','GITHUB_REF','GITHUB_EVENT_NAME','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_JOB','GITHUB_WORKFLOW_REF','GITHUB_WORKFLOW_SHA','RUNNER_NAME','RUNNER_OS','RUNNER_ARCH','ImageOS','ImageVersion')}
    require(run_meta['GITHUB_REPOSITORY']=='d-init-d/d-research-skill' and run_meta['GITHUB_REF']==BRANCH and run_meta['GITHUB_EVENT_NAME']=='push','Unexpected repository/ref/event');require(run_meta['RUNNER_OS']=='Linux' and run_meta['RUNNER_ARCH']=='X64','Wrong runner architecture')
    require(all(run_meta[x] for x in ('GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_JOB','RUNNER_NAME')),'Missing actual runner identity')
    # No token/secret transport to child processes. Package tools use public registries.
    work=o.parent/(o.name+'-work');work.mkdir(exist_ok=False);home=work/'home';home.mkdir();tmp=work/'tmp';tmp.mkdir();tool=work/'tools';tool.mkdir();browser=tmp/'playwright'
    e={'PATH':os.environ['PATH'],'HOME':str(home),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','CI':'true','PYTHONDONTWRITEBYTECODE':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1','PIP_NO_INPUT':'1','PIP_INDEX_URL':'https://pypi.org/simple','npm_config_cache':str(tmp/'npm-cache'),'npm_config_registry':'https://registry.npmjs.org/','npm_config_offline':'false','npm_config_update_notifier':'false','npm_config_fund':'false','PLAYWRIGHT_BROWSERS_PATH':str(browser),'D_RESEARCH_LEDGER_KEY':'','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0'}
    # Python executable/bin path from setup-python is already in PATH. No caches from coordination.
    def git(*args): return subprocess.check_output(['git',*args],cwd=c,env=e).decode().strip()
    def identity():
        require(git('rev-parse','HEAD')==COMMIT and git('rev-parse','HEAD^{tree}')==TREE,'Candidate commit/tree mismatch')
        require(git('rev-parse','HEAD^')==PARENT,'Candidate parent mismatch')
        require(git('rev-parse','HEAD^^')==PR_BASE,'Candidate PR base mismatch')
        require(subprocess.run(['git','merge-base','--is-ancestor',PR_BASE,COMMIT],cwd=c,env=e,check=False).returncode==0,'PR base is not candidate ancestor')
        paths=subprocess.check_output(['git','ls-files','-z'],cwd=c,env=e).decode().split('\0');paths=[x for x in paths if x]
        require(set(paths)==set(want) and len(paths)==867,'Tracked source set mismatch')
        got={}
        for n in paths:
            f=c/n;require(f.is_file() and not f.is_symlink(),f'Nonregular tracked source: {n}');got[n]=sha(f.read_bytes())
        require(got==want and json_digest(got)==SOURCE,'Tracked source bytes mismatch')
        require(git('status','--porcelain','--untracked-files=no')=='','Tracked working tree not clean')
        return got
    def dump(name,val): (o/name).write_text(json.dumps(val,indent=2,sort_keys=True)+'\n')
    def persist():
        dump('check-records.json',records);dump('setup-records.json',setup)
    before=identity();dump('source-before.json',before);dump('expected-source.json',want)
    coordination=prepared.parent.parent
    dump('run-identity.json',{'candidate_commit':COMMIT,'candidate_tree':TREE,'candidate_parent':PARENT,'pr_base':PR_BASE,'source_tree_sha256':SOURCE,'source_files':867,'runner':run_meta,'runner_script_sha256':sha(pathlib.Path(__file__).read_bytes()),'workflow_sha256':sha((coordination/'.github/workflows/rc2-exact-release-verification.yml').read_bytes()),'utc_started':utc(),'status':'ACTUAL_SUPPLEMENTAL_CHECKS_NOT_FROZEN_RECEIPT'})
    def execute(name,argv,*,timeout=900,additional=None,is_setup=False):
        identity(); start=utc();t=time.monotonic();stdout=logs/(name+'.stdout');stderr=logs/(name+'.stderr');rc=None;problem=None
        with stdout.open('wb') as out,stderr.open('wb') as err:
            try:
                completed=subprocess.run(argv,cwd=c,env={**e,**(additional or {})},stdout=out,stderr=err,timeout=timeout,check=False);rc=completed.returncode
            except (OSError,subprocess.TimeoutExpired) as exc:
                problem=str(exc);err.write(('RUNNER_ERROR: '+problem+'\n').encode())
        immutable=True
        try:identity()
        except Exception as exc: immutable=False;problem=str(exc)
        row={'id':name,'argv':argv,'cwd':'candidate','exit_code':rc,'runner_error':problem,'started_at':start,'finished_at':utc(),'duration_seconds':round(time.monotonic()-t,3),'candidate_commit':COMMIT,'candidate_tree':TREE,'source_sha256':SOURCE,'tracked_source_unchanged':immutable,'stdout_path':str(stdout.relative_to(o)),'stdout_sha256':sha(stdout.read_bytes()),'stderr_path':str(stderr.relative_to(o)),'stderr_sha256':sha(stderr.read_bytes()),'environment_overrides':additional or {},'github_run_id':run_meta['GITHUB_RUN_ID'],'github_run_attempt':run_meta['GITHUB_RUN_ATTEMPT'],'github_job':run_meta['GITHUB_JOB'],'status':'PASS' if rc==0 and immutable and problem is None else 'FAIL'}
        (setup if is_setup else records).append(row);persist();print(f'{name}: {row["status"]} exit={rc}',flush=True)
        # Raw outputs are retained as artifacts; never interpret untrusted output as workflow commands.
        print(f'  stdout_sha256={row["stdout_sha256"]} stderr_sha256={row["stderr_sha256"]}',flush=True)
        require(immutable,'Source drift: stop immediately, preserve diagnostics')
        return row
    def run(n,*args,**kw): return execute(n,list(args),**kw)
    def npm(n,s,**kw):return run(n,'npm','run',s,**kw)
    # Actual tools and dependencies, with independent setup output records.
    run('setup_versions','bash','-c','set -e; python --version; node --version; npm --version; git --version; uname -a',is_setup=True)
    run('setup_system_deps','bash','-c','set -e; sudo apt-get update; sudo apt-get install -y pandoc poppler-utils tesseract-ocr tesseract-ocr-vie',is_setup=True,timeout=1200)
    run('setup_python_deps','python','-m','pip','install','--disable-pip-version-check','ruff==0.15.21','pytest>=7.0','jsonschema>=4.20',is_setup=True,timeout=1200)
    # Official upstream release asset and checksum manifest plus independently documented pinned digest.
    base=f'https://github.com/rhysd/actionlint/releases/download/v{ACTIONLINT_VERSION}/'
    tarname=f'actionlint_{ACTIONLINT_VERSION}_linux_amd64.tar.gz';sumname=f'actionlint_{ACTIONLINT_VERSION}_checksums.txt'
    script='''set -euo pipefail
cd "$1"; curl --fail --silent --show-error --location --retry 2 "$2$3" -o "$3"
curl --fail --silent --show-error --location --retry 2 "$2$4" -o "$4"
awk -v file="$3" '$2==file {print}' "$4" > selected-checksum.txt
test "$(wc -l < selected-checksum.txt)" -eq 1
cat selected-checksum.txt
sha256sum -c selected-checksum.txt
printf '%s  %s\\n' "$5" "$3" | sha256sum -c -
tar -xzf "$3" actionlint; chmod 755 actionlint; ./actionlint -version'''
    run('setup_actionlint','bash','-c',script,'bash',str(tool),base,tarname,sumname,ACTIONLINT_SHA256,is_setup=True)
    run('npm_ci','npm','ci','--ignore-scripts','--no-audit','--no-fund',timeout=1200)
    run('setup_chromium','npx','--no-install','playwright','install','chromium','--with-deps',is_setup=True,timeout=1200)
    run('setup_dependency_versions','bash','-c','set -e; python -m pip freeze; npm ls --all; npx --no-install playwright --version',is_setup=True)
    npm('node_self_test','self-test:node');npm('python_self_test','self-test:python');npm('runtime_self_test','self-test:runtime');npm('artifact_self_test','artifact:self-test',timeout=1200);npm('artifact_build','artifact:build',timeout=1200)
    # compile before package check, additionally use the actual CI package-boundary bytecode probe.
    run('compileall','python','-m','compileall','-q','scripts')
    run('package_check_after_bytecode','bash','-c','set -euo pipefail; d=examples/evals/quality/__pycache__; f="$d/package_boundary_ci_probe.pyc"; test ! -e "$f"; mkdir -p "$d"; trap \'rm -f "$f"\' EXIT; printf "generated bytecode probe\\n" > "$f"; npm run package:check')
    run('npm_pack_dry_run','npm','pack','--dry-run','--json')
    run('ruff','ruff','check','scripts/')
    for n,args in [('node_syntax',['scripts/check_node_syntax.py']),('internal_refs',['scripts/check_internal_refs.py']),('decision_tree',['scripts/check_internal_refs.py','--decision-tree']),('docs_examples',['scripts/check_doc_examples.py']),('contract',['scripts/check_contract.py']),('contract_self_test',['scripts/check_contract.py','self-test']),('bench_strict',['scripts/bench_harness_check.py','check-all','--strict']),('quality_triple',['scripts/quality_eval.py','triple']),('promotion_anti_spoof',['scripts/quality_eval.py','promotion-anti-spoof'])]:run(n,'python',*args)
    run('actionlint',str(tool/'actionlint'),'-color=false')
    run('git_diff_check','bash','-c','set -euo pipefail; git merge-base --is-ancestor "$1" "$2"; printf "Complete PR range: %s..%s\\n" "$1" "$2"; git diff --check "$1" "$2"; printf "Parent range: %s..%s\\n" "$3" "$2"; git diff --check "$3" "$2"','bash',PR_BASE,COMMIT,PARENT)
    run('npm_audit','npm','audit','--audit-level=moderate',timeout=300)
    run('quick_validate','python','scripts/check_contract.py');npm('capability_superset','capability:check')
    pytests=run('pytest','python','-m','pytest','-q','-ra','--junitxml='+str(o/'pytest-junit.xml'),'tests',timeout=1800)
    pytest_text=(logs/'pytest.stdout').read_text(errors='replace')
    if re.search(r'\b[1-9][0-9]* (?:skipped|xfailed|xpassed|deselected)\b',pytest_text):
        pytests['status']='COVERAGE_REVIEW_REQUIRED';pytests['coverage_note']='Pytest exit and actual skips/xfail/deselection preserved; no complete-suite credit pending independent review. Expected fixture tests should run on exact source.';persist()
    # CI-delegated browser tests are never credited until the real matched smoke passes.
    acc=npm('acceptance','acceptance',timeout=1200,additional={'D_RESEARCH_SKIP_BROWSER_SMOKE':'1'})
    smoke=npm('browser_smoke','browser:smoke',timeout=1200)
    acc_text=(logs/'acceptance.stdout').read_text(errors='replace')
    smoke_text=(logs/'browser_smoke.stdout').read_text(errors='replace')
    if smoke['status']=='PASS' and 'browser_smoke ok:' not in smoke_text:smoke['status']='FAIL'
    delegate_ok=('Total: 34  PASS: 32  DELEGATED: 2  FAIL: 0' in acc_text and '[DELEGATED] 04_robots_disallow_no_extract' in acc_text and '[DELEGATED] 27_real_chromium_smoke' in acc_text and smoke['status']=='PASS')
    acc['delegation_matched_to']='browser_smoke';acc['delegation_resolved_by_actual_smoke']=delegate_ok
    if not delegate_ok:acc['status']='FAIL'
    persist(); after=identity();dump('source-after.json',after)
    require(len(records)==27 and set(r['id'] for r in records)==set(EXPECTED_IDS),'Wrong check inventory')
    success=all(r['status']=='PASS' for r in records+setup) and before==after
    dump('summary.json',{'state':'ACTUAL_SUPPLEMENTAL_CHECKS_NOT_FROZEN_RECEIPT','candidate_commit':COMMIT,'candidate_tree':TREE,'candidate_parent':PARENT,'pr_base':PR_BASE,'source_digest':SOURCE,'runner':run_meta,'completed':len(records),'passed':sum(r['status']=='PASS' for r in records),'setup_passed':all(r['status']=='PASS' for r in setup),'tracked_source_unchanged':before==after,'all_passed':success,'finished_at':utc(),'acceptance_delegation_resolved':delegate_ok,'note':'Local runner results only. No tag/signature/waiver/authorization generated. Separate exact-candidate required CI and signed RC2 verification still mandatory.'})
    # Hash the complete retained evidence set (not generated dependency caches).
    files=sorted(f for f in o.rglob('*') if f.is_file() and f.name!='SHA256SUMS')
    (o/'SHA256SUMS').write_text(''.join(f'{sha(f.read_bytes())}  {f.relative_to(o).as_posix()}\n' for f in files))
    return 0 if success else 1

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        print('VERIFICATION STOPPED:',exc,file=sys.stderr);sys.exit(1)
