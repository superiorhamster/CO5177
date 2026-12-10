"""Install full-run outputs only when source, kernel counts and artifacts agree."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from record_notebook_execution import tidy_outputs

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def cell_sources(notebook):
    return [(cell['cell_type'], ''.join(cell['source'])) for cell in notebook['cells']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('run_directory', type=Path)
    parser.add_argument('--kind', choices=['text', 'image', 'eda', 'image-eda'], required=True)
    parser.add_argument('--batch-id', required=True)
    args = parser.parse_args()
    args.notebook = args.notebook.resolve();directory = args.run_directory.resolve()
    dispatched = directory / args.notebook.name
    raw_path = dispatched.with_name(dispatched.stem + '_output.ipynb')
    source = json.loads(dispatched.read_text());output = json.loads(raw_path.read_text())
    current = json.loads(args.notebook.read_text())
    assert cell_sources(source) == cell_sources(current) == cell_sources(output), 'Source changed after dispatch'
    driver = json.loads((directory / 'driver.json').read_text())
    execution = json.loads((directory / 'execution_verification.json').read_text())
    assert driver['status'] == 'passed' and driver['vm_released'] and driver['mode'] == 'full'
    assert driver['source_sha256'] == digest(dispatched)
    assert execution['status'] == 'passed' and execution['fresh_kernel'] and execution['mode'] == 'full'
    code = [cell for cell in output['cells'] if cell['cell_type'] == 'code']
    assert [cell['execution_count'] for cell in code] == list(range(1, len(code) + 1))
    assert not [out for cell in code for out in cell.get('outputs', []) if out['output_type'] == 'error']
    events = [json.loads(line) for line in (directory / 'events.jsonl').read_text().splitlines()]
    assert [event['cell_index'] for event in events] == [index for index, cell in enumerate(output['cells']) if cell['cell_type'] == 'code']
    artifacts = directory / 'artifacts';artifacts.mkdir(exist_ok=True)
    with zipfile.ZipFile(directory / 'artifacts.zip') as archive:
        assert all(not Path(name).is_absolute() and '..' not in Path(name).parts for name in archive.namelist())
        archive.extractall(artifacts)
    is_eda = args.kind in {'eda', 'image-eda'}
    assert (execution['gpu'] is None) if is_eda else ('T4' in execution['gpu'])
    if args.kind == 'eda':
        artifact_root = artifacts / 'vlsp_eda_results'
        verification = json.loads((artifact_root / 'source.json').read_text())
        assert verification['cpu_only']
    elif args.kind == 'image-eda':
        artifact_root = artifacts / 'intel_eda_results'
        verification = json.loads((artifact_root / 'verification.json').read_text())
        assert verification['cpu_only'] and verification['full_dataset'] and not verification['training_performed']
    else:
        roots = list(artifacts.glob('full*'));assert len(roots) == 1
        artifact_root = roots[0]
        verification = json.loads((artifact_root / 'verification.json').read_text())
        assert verification['status'] == 'passed' and verification['smoke_test'] is False
        assert (directory / 'selected-checkpoints.zip').is_file()
        if args.kind == 'text':
            config = json.loads((artifact_root / 'run.json').read_text())
            assert not config['smoke_test'] and config['epochs'] == {'neural': 15, 'phobert': 6}
            with (artifact_root / 'data_audit.csv').open() as stream:
                audit = {row['split']: row for row in csv.DictReader(stream)}
            for name in ('Base', 'Augmented', 'Test'):
                assert config['sample_counts'][name] == int(audit[name]['fit_or_test_rows']), 'Full run used a subset'
            assert config['sample_counts']['Test'] == int(audit['Test']['input_rows'])
        else:
            config = json.loads((artifact_root / 'config.json').read_text())
            assert not config['smoke_test'] and not config['resume'] and config['dataset_version'] == 2
            assert config['head_epochs'] == 3 and config['finetune_epochs'] == 15
            from validate_image_notebook_split import preparation_rows
            assert preparation_rows(artifact_root / 'split_manifest.csv') == preparation_rows(artifact_root / 'split_manifest_full.csv'), 'Full run used a subset'
    log = directory / 'execution-log.txt';log.write_bytes((directory / 'execution.log').read_bytes())
    removed = tidy_outputs(output)
    presentation_updates = []
    for index, cell in enumerate(output['cells']):
        if cell['cell_type'] != 'markdown': continue
        text = ''.join(cell['source'])
        old = 'Bản cấu trúc mới chỉ được kiểm chứng ở mức smoke đối với huấn luyện'
        if old in text:
            cell['source'] = text.replace(old, 'Bản hiện tại đã chạy full trong kernel sạch; xem metadata verified_execution và thư mục bằng chứng').splitlines(keepends=True)
            presentation_updates.append({'cell_index': index, 'change': 'Update verification status after full execution'})
    output['metadata'].pop('verified_smoke_execution', None)
    output['metadata'].pop('verified_execution', None)
    run_id = datetime.fromisoformat(driver['started_utc']).astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    if args.kind == 'text':run_id = config['run_id']
    metadata = {
        'status': 'passed', 'mode': 'full', 'smoke_test': False, 'fresh_kernel': True,
        'run_id': run_id, 'batch_id': args.batch_id, 'runtime': 'CPU' if is_eda else 'T4',
        'gpu': execution['gpu'], 'seed': 42, 'code_cells': len(code),
        'completed_utc': driver['completed_utc'], 'executed_utc': driver['completed_utc'],
        'recorded_utc': datetime.now(timezone.utc).isoformat(),
        'source_sha256': digest(dispatched), 'output_sha256': digest(raw_path),
        'log_sha256': digest(log), 'log_file': log.relative_to(ROOT).as_posix(),
        'artifacts_sha256': digest(directory / 'artifacts.zip'),
        'verification_sha256': digest(artifact_root / ('source.json' if args.kind == 'eda' else 'verification.json')),
        'output_notebook': raw_path.relative_to(ROOT).as_posix(),
        'run_directory': directory.relative_to(ROOT).as_posix(),
        'pretrained_source': execution.get('pretrained_source'),
        'presentation_updates': presentation_updates,
        'code_sources_sha256': hashlib.sha256(json.dumps([cell['source'] for cell in code], ensure_ascii=False).encode()).hexdigest(),
        'output_cleanup': {'removed_progress_fragments': removed, 'raw_output_preserved': raw_path.name},
        'execution_method': 'Colab nbclient, fresh child kernel, real execution counts, SHA-256 chunk collection',
    }
    if not is_eda:metadata['checkpoints_sha256'] = digest(directory / 'selected-checkpoints.zip')
    metadata['cells_sha256'] = hashlib.sha256(json.dumps(output['cells'], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    output['metadata']['verified_execution'] = metadata
    output['metadata']['refactor']['status'] = 'verified_full'
    args.notebook.write_text(json.dumps(output, ensure_ascii=False, indent=1) + '\n')
    (ROOT / 'pages/notebooks' / args.notebook.name).write_bytes(args.notebook.read_bytes())
    print('Installed full', args.kind, args.notebook.name, len(code), 'code cells; artifacts:', artifact_root)


if __name__ == '__main__':
    main()
