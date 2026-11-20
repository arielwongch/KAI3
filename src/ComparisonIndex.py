"""Persistent comparison-only projections; full exports remain authoritative."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from threading import RLock

from BenchmarkStore import atomic_json
from ResultAnalysis import enrich_report
from RunIdentity import result_identity

_LOCK = RLock()
VERSION = 1
REPORT_FIELDS = ('run_id', 'updated_at', 'status', 'protocol', 'config')


def compact_report(report):
    """Only values read by Compare Runs; no cases, recordings, or memory text."""
    summary = {key: deepcopy(report[key]) for key in REPORT_FIELDS if key in report}
    comparison = report.get('comparison', {})
    summary['comparison'] = {key: deepcopy(comparison[key]) for key in ('version', 'rows', 'warnings') if key in comparison}
    # The page uses only these aggregate compaction values, not conversation/depth details.
    for row in summary['comparison'].get('rows', []):
        compaction = row.get('overall', {}).get('compaction')
        if compaction and isinstance(compaction.get('analysis'), dict):
            analysis = compaction['analysis']
            final = analysis.get('final_one_shot_cohort', {})
            latency = analysis.get('history', {}).get('event_latency', {})
            compaction['analysis'] = dict(final_one_shot_cohort={
                key: final.get(key) for key in ('aggregate_compression_factor', 'weighted_retained_percent')},
                history=dict(event_latency=dict(p95_seconds=latency.get('p95_seconds'))))
    return summary


def revision():
    digest = hashlib.sha256()
    for name in ('ComparisonIndex.py', 'ResultAnalysis.py', 'CompactionAnalysis.py', 'RunIdentity.py'):
        digest.update(Path(__file__).with_name(name).read_bytes())
    return digest.hexdigest()


def source_signature(path):
    stat = path.stat()
    return [stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size]


def read_index(cache_path, library):
    try:
        index = json.loads(cache_path.read_text(encoding='utf-8'))
        if (index.get('version') == VERSION and index.get('library') == str(library.resolve())
                and index.get('revision') == revision() and isinstance(index.get('entries'), dict)):
            return index
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return dict(version=VERSION, library=str(library.resolve()), revision=revision(), entries={})


def comparison_index(cache_path, library, paths, resolve, requested=None):
    """Update changed entries and atomically persist one index for the whole library.

    A path-scoped request can fill a single entry without loading other exports.
    File signatures invalidate replacements, even when the name and size match.
    Failed rebuilds replace stale metrics with an explicit error.
    """
    with _LOCK:
        index = read_index(cache_path, library)
        entries = index['entries']
        changed = False
        for name in list(entries):
            if name not in paths:
                del entries[name]
                changed = True
        for name in ([requested] if requested is not None else paths):
            candidate = resolve(name)
            if candidate is None:
                continue
            signature = source_signature(candidate)
            if entries.get(name, {}).get('signature') == signature and 'report' in entries[name]:
                continue
            entry = dict(signature=signature)
            try:
                with candidate.open(encoding='utf-8-sig') as source:
                    original = json.load(source)
                report = enrich_report(original, source_name=name)
                entry.update(report=compact_report(report), identity=result_identity(original))
                del original, report
                if source_signature(candidate) != signature:
                    entry = dict(error='Result changed while its summary was being built. Refresh to retry.')
            except (OSError, ValueError, TypeError, KeyError) as error:
                entry['error'] = 'Could not build comparison summary: ' + str(error)
            entries[name] = entry
            changed = True
        if changed or not cache_path.exists():
            atomic_json(cache_path, index)
        selected = {name: entries[name] for name in ([requested] if requested is not None else paths) if name in entries}
        return dict(files=paths, sizes={name: entry.get('signature', [0, 0, 0])[2] for name, entry in selected.items()},
                    reports={name: entry['report'] for name, entry in selected.items() if 'report' in entry},
                    identities={name: entry['identity'] for name, entry in selected.items() if 'identity' in entry},
                    errors={name: entry['error'] for name, entry in selected.items() if 'error' in entry})
