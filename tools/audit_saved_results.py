"""Read-only audit of portable results, saved checkpoints, and input datasets.

Run from the repository root. Never starts workers or calls a model/provider.
Only the requested audit JSON is written; original data stays unchanged.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from BenchmarkStore import read_json
from Benchmark import options_for
from ResultAnalysis import enrich_report
from RunIdentity import SETUP_FIELDS, setup_fingerprint


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def finite_number(value):
    import math
    return type(value) in (int, float) and math.isfinite(value)


def audit(path, kind, dataset):
    before = path.stat()
    result = dict(path=path.relative_to(ROOT).as_posix(), kind=kind, file_bytes=before.st_size, findings=[])
    findings = result['findings']
    def finding(code, detail, severity='warning', count=None, examples=None):
        row = dict(code=code, severity=severity, detail=detail)
        if count is not None: row['count'] = count
        if examples: row['examples'] = examples[:5]
        findings.append(row)
    try:
        report = read_json(path)
        if kind == 'input':
            data = report.get('dataset')
            result.update(dataset_hash=digest(data), samples=len(data) if isinstance(data,list) else None,
                          snapshot_run_id=report.get('snapshot',{}).get('run_id'))
            if not isinstance(data,list): finding('invalid_input_dataset','Input dataset is not an array','error')
            else:
                from Benchmark import validate_dataset
                validate_dataset(data)
            snapshot = report.get('snapshot')
            if snapshot:
                from ExperimentRecording import validate
                validate(snapshot)
                result['archive_valid'] = True
                result['snapshot_dataset_hash'] = snapshot.get('dataset_hash')
                if result['dataset_hash'] != snapshot.get('dataset_hash'): finding('input_dataset_hash_mismatch','Dataset differs from the snapshot dataset hash','error')
            return result
        source_dataset = dataset
        result['dataset_source'] = 'current-locomo'
        if report.get('dataset_hash') != digest(dataset):
            archive = report.get('recording')
            if archive and report.get('dataset_artifact'):
                from ExperimentRecording import get
                source_dataset = get(archive, report['dataset_artifact'], 'dataset')
                result['dataset_source'] = 'recorded-artifact'
            else:
                input_path = path.with_name(path.stem + '.input.json')
                source_dataset = read_json(input_path).get('dataset') if input_path.is_file() else None
                result['dataset_source'] = 'saved-input' if source_dataset is not None else 'unavailable'
        if source_dataset is None:
            finding('source_dataset_unavailable','Original dataset is unavailable; option and selection checks are not inferred from an unrelated dataset','info')
        dataset = source_dataset or []
        config = report.get('config',{})
        cases = report.get('cases',[])
        memories = report.get('memories',[])
        manifest = report.get('question_manifest',[])
        module = (config.get('modules') or [None])[0]
        result.update(run_id=report.get('run_id'),status=report.get('status'),module=module,config=config,
                      protocol_version=report.get('protocol_version'),protocol=report.get('protocol'),
                      dataset_hash=report.get('dataset_hash'),question_manifest_hash=report.get('question_manifest_hash'),
                      answer_model=report.get('answer_model'),judge_model=report.get('judge_model'),
                      answer_prompt_version=report.get('answer_prompt_version'),judge_prompt_version=report.get('judge_prompt_version'),
                      answer_prompt_hash=report.get('answer_prompt_hash'),judge_prompt_hash=report.get('judge_prompt_hash'),
                      tokenizer_revision=report.get('tokenizer_revision'),packing_policy=report.get('packing_policy'),
                      retrieval_policy=report.get('retrieval_policy'),reranker=report.get('reranker'),
                      setup_fingerprint=setup_fingerprint(report),
                      missing_identity_fields=[key for key in SETUP_FIELDS if key not in report],
                      cases=len(cases),manifest=len(manifest),memory_snapshots=len(memories),
                      case_categories=dict(Counter(str(c.get('category')) for c in cases)),
                      correct=sum(c.get('correct') is True or type(c.get('correct')) in (int,float) and c.get('correct')==1 for c in cases),
                      judged=sum(type(c.get('correct')) in (bool,int,float) and c.get('correct') in (0,1) for c in cases),
                      memory_errors=[dict(sample_id=m.get('sample_id'),error=str(m.get('error'))[:500]) for m in memories if m.get('error')],
                      errors=[{k:str(v)[:500] for k,v in error.items()} if isinstance(error,dict) else str(error)[:500] for error in report.get('errors',[])],
                      cases_digest=digest(cases),configuration_digest=digest(config),
                      outcomes_digest=digest([{key:c.get(key) for key in ('module','sample_id','question_index','question','prediction','correct')} for c in cases]))
        result['accuracy_percent'] = 100*result['correct']/result['judged'] if result['judged'] else None
        if 'config_hash' in report:
            result['config_hash_matches'] = report['config_hash']==digest({k:v for k,v in config.items() if k!='question_workers'})
            if not result['config_hash_matches']: finding('config_hash_mismatch','Recorded configuration no longer matches its stored hash','error')
        if manifest and report.get('question_manifest_hash') != digest(manifest): finding('manifest_hash_mismatch','Selected-question manifest differs from its recorded hash','error')
        if not manifest: finding('missing_manifest','Selected-question manifest is absent; expected selection is inferred from the original dataset')
        if not report.get('recording'):
            finding('legacy_no_archive','No exact-state recording archive; hashes cannot prove historical execution or resume compatibility','info')
        if not result['setup_fingerprint']: finding('incomplete_setup_identity','Exact setup matching is unavailable because required provenance is incomplete','info')
        if result['memory_errors']: finding('ingestion_errors','Memory formation failed for one or more conversations','error',len(result['memory_errors']),result['memory_errors'])
        if result['judged']<len(cases): finding('unjudged_cases','Some recorded cases have no valid binary judgment','warning',len(cases)-result['judged'])
        if report.get('status')!='completed': finding('non_completed_status',f"Recorded status is {report.get('status')}; current worker liveness was not probed")
        if module in ('beta','alpha','gamma','windowed_summarization','windowed_fact_store'):
            match=re.search(r'(?:_k|windowed_summary_k)=(\d+)',path.name)
            if match and int(match.group(1))!=config.get('window_size'):
                finding('filename_window_mismatch',f"Filename suggests {match.group(1)} but recorded window_size is {config.get('window_size')}",'error')
        if module in ('vector_store','delta'):
            match=re.search(r'_k=(\d+)',path.name)
            if match and int(match.group(1))!=config.get('retrieval_k'):
                finding('filename_retrieval_k_mismatch',f"Filename suggests k={match.group(1)} but retrieval_k is {config.get('retrieval_k')}",'error')
        if module=='vector_store_reranker':
            match=re.search(r'_k=(\d+),(\d+)',path.name)
            if match:
                declared=(int(match.group(1)),int(match.group(2)))
                actual=(config.get('candidate_k'),config.get('retrieval_k'))
                if declared!=actual: finding('filename_reranker_pair_mismatch',f'Filename pair {declared} differs from (candidate_k, retrieval_k)={actual}; confirm intended naming convention','error')
            if finite_number(config.get('candidate_k')) and finite_number(config.get('retrieval_k')) and config['candidate_k']<config['retrieval_k']:
                finding('shortlist_smaller_than_requested_k','Candidate shortlist is smaller than final retrieval_k; final k cannot generally be reached')
        try:
            if source_dataset is None: raise LookupError('Original dataset is unavailable')
            normalized=options_for(dataset,config)
            result['current_options_accepted']=True
            result['current_normalized_config']=normalized
            changes={key:dict(recorded=config.get(key),current=normalized.get(key)) for key in set(config)|set(normalized) if config.get(key)!=normalized.get(key)}
            result['current_config_changes']=changes
            if changes: finding('current_config_normalization_diff','Current implementation normalizes this historical setup differently','info',examples=[changes])
        except LookupError:
            result['current_options_accepted']=None
        except Exception as error:
            result['current_options_accepted']=False
            finding('current_options_rejected',str(error),'error')
        expected=[]
        samples={str(s['sample_id']):s for s in dataset}
        for sample in dataset:
            sid=str(sample['sample_id'])
            if sid not in config.get('sample_ids',[]): continue
            selected=[(i,q) for i,q in enumerate(sample.get('qa',[])) if q.get('category') in config.get('categories',[1,2,3,4,5])]
            limit=config.get('question_limit',10)
            if limit: selected=selected[:limit]
            expected.extend((sid,i,q) for i,q in selected)
        expected_ids={(sid,index) for sid,index,q in expected}
        actual_ids=[(str(c.get('sample_id')),c.get('question_index')) for c in cases]
        result['expected_cases_from_dataset']=len(expected) if source_dataset is not None else None
        missing=expected_ids-set(actual_ids)
        result['missing_cases']=[dict(sample_id=s,question_index=i) for s,i in sorted(missing)]
        if missing: finding('missing_selected_cases','Selected questions have no recorded case','error' if report.get('status')=='completed' else 'warning',len(missing),result['missing_cases'])
        duplicates=[dict(sample_id=k[0],question_index=k[1],count=v) for k,v in Counter(actual_ids).items() if v>1]
        if duplicates: finding('duplicate_cases','Duplicate question identities in recorded cases','error',len(duplicates),duplicates)
        issues=defaultdict(list)
        for c in cases:
            d=c.get('diagnostics',{});sid=str(c.get('sample_id'));idx=c.get('question_index');ref=dict(sample_id=sid,question_index=idx)
            if c.get('prediction') is None or not str(c.get('prediction','')).strip(): issues['missing_prediction'].append(ref)
            if d.get('finish_reason')=='length': issues['truncated_answer'].append(ref)
            if d.get('status') not in ('completed',None): issues['case_failure_status'].append(dict(ref,status=d.get('status')))
            if module=='question_only' and (d.get('supplied_context') or d.get('retrieved')): issues['question_only_has_context'].append(ref)
            if module not in ('question_only','full_context','no_memory') and not d.get('supplied_context') and not d.get('retrieved'): issues['empty_memory_context'].append(ref)
            budget=config.get('memory_context_tokens');used=d.get('memory_context_tokens')
            if module not in ('question_only','full_context','no_memory') and finite_number(budget) and finite_number(used) and used>budget: issues['context_budget_exceeded'].append(dict(ref,used=used,budget=budget))
            sample=samples.get(sid)
            if sample and type(idx) is int and 0<=idx<len(sample.get('qa',[])):
                q=sample['qa'][idx]
                for field in ('question','answer','category'):
                    if c.get(field)!=q.get(field): issues['case_dataset_mismatch'].append(dict(ref,field=field))
            if not finite_number(d.get('memory_context_tokens')): issues['missing_context_token_count'].append(ref)
            if d.get('answer_tokens') is None: issues['missing_answer_usage'].append(ref)
        result['case_issue_counts']={key:len(value) for key,value in issues.items()}
        for code,refs in issues.items():
            severity='error' if code in ('question_only_has_context','context_budget_exceeded','case_dataset_mismatch') else 'warning'
            finding(code,code.replace('_',' '),severity,len(refs),refs)
        states=[]
        for m in memories:
            state=m.get('memory',{});effective=state.get('config',{})
            states.append(dict(sample_id=m.get('sample_id'),config=effective,entries=len(state.get('entries',[])),ingested_turns=m.get('ingestion',{}).get('ingested_turns'),memory_llm_calls=m.get('ingestion',{}).get('memory_llm_calls'),formation_complete=m.get('formation_complete')))
            if 'max_items' in effective and config.get('window_size') is not None and effective['max_items']!=config['window_size']:
                finding('effective_window_mismatch',f"{m.get('sample_id')}: recorded window_size {config['window_size']} vs effective max_items {effective['max_items']}",'error')
            if 'candidate_k' in effective and config.get('candidate_k') is not None and effective['candidate_k']!=config['candidate_k']:
                finding('effective_candidate_k_mismatch',f"{m.get('sample_id')}: candidate_k config and memory state disagree",'error')
        result['memory_states']=states
        # enrich_report validates every archive object/reference before deriving metrics.
        try:
            enriched=enrich_report(report,source_name=path.name)
            result['archive_and_metrics_valid']=True
            result['comparison_rows']=enriched['comparison']['rows']
            result['comparison_warnings']=enriched['comparison'].get('warnings',[])
            if report.get('comparison',{}).get('rows')!=enriched['comparison']['rows'] and 'comparison' in report:
                finding('stale_stored_comparison','Persisted comparison metrics differ from current recomputation; use refreshed index rather than stored metrics')
            archive=report.get('recording',{})
            result['artifact_count']=len(archive.get('artifacts',{}))
            if archive: result['artifact_kinds']=dict(Counter(obj.get('kind') for obj in archive.get('artifacts',{}).values()))
        except Exception as error:
            result['archive_and_metrics_valid']=False
            finding('archive_or_metrics_invalid',str(error),'error')
        after=path.stat()
        if (before.st_mtime_ns,before.st_size)!=(after.st_mtime_ns,after.st_size): finding('source_changed_during_audit','Snapshot changed during the read; findings may need a fresh audit')
    except Exception as error:
        finding('unreadable',str(error),'error')
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='reports/saved-run-audit-2026-11-18.json')
    args=parser.parse_args()
    started=time.monotonic()
    dataset=json.loads((ROOT/'data/locomo/locomo10.json').read_text(encoding='utf-8-sig'))
    paths=[(p,'export') for p in sorted((ROOT/'data/result').rglob('*.json'))]
    for directory in (ROOT/'instance/benchmark_runs',ROOT/'src/instance/benchmark_runs'):
        paths.extend((p,'saved') for p in sorted(directory.glob('*.json')) if re.fullmatch(r'[0-9a-f-]{36}\.json',p.name))
        paths.extend((p,'input') for p in sorted(directory.glob('*.input.json')))
    rows=[]
    output=ROOT/args.output;output.parent.mkdir(exist_ok=True)
    for i,(path,kind) in enumerate(paths,1):
        print(f'[{i}/{len(paths)}] {kind} {path.relative_to(ROOT)}',flush=True)
        rows.append(audit(path,kind,dataset))
        output.write_text(json.dumps(dict(dataset_hash=digest(dataset),rows=rows,complete=False),ensure_ascii=False,indent=2),encoding='utf-8')
    by_id=defaultdict(list)
    for row in rows:
        if row.get('run_id'):by_id[row['run_id']].append(row)
    cross=[]
    for run_id,group in by_id.items():
        for exported in [r for r in group if r['kind']=='export']:
            for saved in [r for r in group if r['kind']=='saved']:
                differences=[key for key in ('configuration_digest','cases_digest','outcomes_digest','dataset_hash','question_manifest_hash') if exported.get(key)!=saved.get(key)]
                cross.append(dict(run_id=run_id,export=exported['path'],saved=saved['path'],differences=differences))
    result=dict(dataset_hash=digest(dataset),dataset_samples=len(dataset),rows=rows,cross_workspace=cross,complete=True,elapsed_seconds=round(time.monotonic()-started,2))
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(output),files=len(rows),seconds=result['elapsed_seconds'])),flush=True)


if __name__=='__main__':main()
