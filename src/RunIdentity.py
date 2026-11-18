"""Conservative setup matching shared by saved jobs and portable results."""
import hashlib
import json
import math
import mmap
import re


SETUP_FIELDS = ('dataset_hash', 'question_manifest_hash', 'protocol_version',
                'answer_model', 'judge_model', 'answer_prompt_hash', 'judge_prompt_hash',
                'answer_settings', 'judge_settings', 'memory_prompt_hash', 'memory_model',
                'memory_model_settings', 'embedding_model', 'tokenizer_revision', 'packing_policy')
METADATA_FIELDS = frozenset((*SETUP_FIELDS, 'run_id', 'updated_at', 'status', 'config',
                            'reranker', 'retrieval_policy', 'hybrid_components', 'embedding_identity'))
_STRING = rb'"[^"\\]*(?:\\.[^"\\]*)*"'
_TOKENS = re.compile(_STRING + rb'|[{}\[\]]', re.DOTALL)
_KEY = re.compile(_STRING, re.DOTALL)
_SPACE = re.compile(rb'\s*')
_SCALAR_END = re.compile(rb'[,}\]]')


def read_metadata(path):
    """Read small top-level fields while skipping archived payloads in mapped JSON.

    This is advisory metadata extraction, not full report/archive validation.
    Strings (including escaped delimiters) are skipped as single regex tokens;
    skipped values never become Python strings, lists, or dictionaries.
    """
    with path.open('rb') as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
        size = len(data)
        pos = 3 if data[:3] == b'\xef\xbb\xbf' else 0
        pos = _SPACE.match(data, pos).end()
        if pos >= size or data[pos] != ord('{'):
            raise ValueError('Expected report object')
        pos += 1
        result = {}
        while True:
            pos = _SPACE.match(data, pos).end()
            if pos >= size:
                raise ValueError('Truncated report')
            if data[pos] == ord('}'):
                pos += 1
                break
            key = _KEY.match(data, pos)
            if key is None or key.end() - key.start() > 1024:
                raise ValueError('Expected report field')
            name = json.loads(key.group())
            pos = _SPACE.match(data, key.end()).end()
            if pos >= size or data[pos] != ord(':'):
                raise ValueError('Expected field separator')
            start = _SPACE.match(data, pos + 1).end()
            if start >= size:
                raise ValueError('Missing field value')
            first = data[start]
            if first in (ord('{'), ord('[')):
                stack = [first]
                end = None
                for token in _TOKENS.finditer(data, start + 1):
                    char = data[token.start()]
                    if char == ord('"'):
                        continue
                    if char in (ord('{'), ord('[')):
                        stack.append(char)
                        if len(stack) > 1000:
                            raise ValueError('Report nesting too deep')
                    elif not stack or (stack.pop(), char) not in ((ord('{'), ord('}')), (ord('['), ord(']'))):
                        raise ValueError('Invalid report structure')
                    if not stack:
                        end = token.end()
                        break
                if end is None:
                    raise ValueError('Truncated field')
            elif first == ord('"'):
                token = _KEY.match(data, start)
                if token is None:
                    raise ValueError('Truncated string')
                end = token.end()
            else:
                token = _SCALAR_END.search(data, start)
                if token is None:
                    raise ValueError('Truncated scalar')
                end = token.start()
            if name in METADATA_FIELDS:
                if end - start > 1024 * 1024:
                    raise ValueError('Report metadata field too large')
                result[name] = json.loads(data[start:end])
            elif name == 'cases':
                if first != ord('['):
                    raise ValueError('Expected cases array')
                result['cases'] = []
            pos = _SPACE.match(data, end).end()
            if pos >= size or data[pos] not in (ord(','), ord('}')):
                raise ValueError('Expected next report field')
            if data[pos] == ord('}'):
                pos += 1
                break
            pos += 1
        if _SPACE.match(data, pos).end() != size or 'cases' not in result:
            raise ValueError('Not a report')
        return result


def setup_fingerprint(report):
    required = SETUP_FIELDS
    if not isinstance(report, dict) or not isinstance(report.get('config'), dict):
        return None
    if any(key not in report for key in required):
        return None
    if any(not report.get(key) for key in ('dataset_hash', 'question_manifest_hash',
                                         'protocol_version', 'answer_model', 'judge_model',
                                         'answer_prompt_hash', 'judge_prompt_hash')):
        return None
    config = {key: value for key, value in report['config'].items()
              if key not in ('background', 'review_memory', 'question_workers',
                             'sample_ids', 'categories', 'question_limit')}
    if (not isinstance(config.get('modules'), list) or len(config['modules']) != 1
            or not isinstance(report.get('answer_settings'), dict)
            or not isinstance(report.get('judge_settings'), dict)):
        return None
    if (config['modules'][0] not in ('full_context', 'question_only', 'no_memory')
            and not report.get('tokenizer_revision')):
        return None
    identity = dict(version=1, **{key: report[key] for key in required})
    identity.update(config=config, reranker=report.get('reranker'),
                    embedding_identity=report.get('embedding_identity'),
                    retrieval_policy=report.get('retrieval_policy'),
                    hybrid_components=report.get('hybrid_components'))
    try:
        encoded = json.dumps(identity, sort_keys=True, ensure_ascii=True, allow_nan=False)
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(encoded.encode()).hexdigest()


def result_identity(report):
    date = report.get('updated_at')
    if (not isinstance(date, (str, int, float)) or isinstance(date, bool)
            or isinstance(date, (int, float)) and not math.isfinite(date)):
        date = None
    config = report.get('config') if isinstance(report.get('config'), dict) else {}
    try:
        json.dumps(config, allow_nan=False)
    except (TypeError, ValueError):
        config = {}
    return dict(run_id=report.get('run_id') if isinstance(report.get('run_id'), str) else None,
                updated_at=date,
                status=report.get('status') if isinstance(report.get('status'), str) else None,
                config=config,
                setup_fingerprint=setup_fingerprint(report))


def matching_runs(rows, fingerprint):
    if not fingerprint:
        return []
    return [row for row in rows if row.get('setup_fingerprint') == fingerprint]
