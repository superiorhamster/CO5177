"""Bind smoke evidence to delivered source without inheriting a historical full run."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from record_notebook_execution import tidy_outputs

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cell_sources(notebook):
    return [(cell['cell_type'], ''.join(cell['source'])) for cell in notebook['cells']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('run_directory', type=Path)
    parser.add_argument('--eda', action='store_true')
    args = parser.parse_args()
    args.notebook = args.notebook.resolve()
    args.run_directory = args.run_directory.resolve()
    source_path = args.run_directory / args.notebook.name
    output_path = source_path.with_name(source_path.stem + '_output.ipynb')
    source = json.loads(source_path.read_text())
    output = json.loads(output_path.read_text())
    current = json.loads(args.notebook.read_text())
    assert cell_sources(source) == cell_sources(current) == cell_sources(output)
    driver = json.loads((args.run_directory / 'driver.json').read_text())
    execution = json.loads((args.run_directory / 'execution_verification.json').read_text())
    assert driver['status'] == 'passed' and driver['vm_released']
    assert driver['source_sha256'] == digest(source_path)
    assert execution['status'] == 'passed' and execution['fresh_kernel']
    if args.eda:
        assert 'gpu' in execution and execution['gpu'] is None
        gpu = None
    else:
        with zipfile.ZipFile(args.run_directory / 'artifacts.zip') as archive:
            environments = [name for name in archive.namelist() if name.endswith('/environment.json')]
            assert len(environments) == 1
            gpu = json.loads(archive.read(environments[0]))['gpu']
            assert 'T4' in gpu
    code_cells = [cell for cell in output['cells'] if cell['cell_type'] == 'code']
    assert [cell['execution_count'] for cell in code_cells] == list(range(1, len(code_cells) + 1))
    assert not [out for cell in code_cells for out in cell['outputs'] if out['output_type'] == 'error']
    events = [json.loads(line) for line in (args.run_directory / 'events.jsonl').read_text().splitlines()]
    assert [event['cell_index'] for event in events] == [i for i, cell in enumerate(output['cells']) if cell['cell_type'] == 'code']
    # *.log is ignored by this repository; keep a portable evidence copy.
    portable_log = args.run_directory / 'execution-log.txt'
    portable_log.write_bytes((args.run_directory / 'execution.log').read_bytes())
    evidence = {
        'status': 'passed', 'fresh_kernel': True, 'smoke_test': not args.eda,
        'runtime': 'CPU' if args.eda else 'T4', 'code_cells': len(code_cells),
        'gpu': gpu,
        'completed_utc': driver['completed_utc'],
        'source_sha256': digest(source_path), 'output_sha256': digest(output_path),
        'log_sha256': digest(args.run_directory / 'execution.log'),
        'log_file': portable_log.relative_to(ROOT).as_posix(),
        'artifacts_sha256': digest(args.run_directory / 'artifacts.zip'),
        'output_notebook': output_path.relative_to(ROOT).as_posix(),
        'run_directory': args.run_directory.relative_to(ROOT).as_posix(),
        'pretrained_source': execution.get('pretrained_source'),
    }
    if args.eda:
        current['cells'] = output['cells']
        tidy_outputs(current)
    current['metadata'].pop('verified_execution', None)
    current['metadata']['verified_smoke_execution'] = evidence
    current['metadata']['refactor']['status'] = 'verified_eda_cpu' if args.eda else 'verified_smoke'
    # IDs are presentation metadata, not executed code; make every delivered cell unique.
    for index, cell in enumerate(current['cells']):
        cell['id'] = hashlib.sha256((args.notebook.name + str(index) + ''.join(cell['source'])).encode()).hexdigest()[:12]
    if args.eda:
        current['metadata']['verified_execution'] = {
            'status': 'passed', 'runtime': 'CPU', 'smoke_test': False,
            'executed_utc': driver['completed_utc'],
            'cells_sha256': hashlib.sha256(json.dumps(current['cells'], ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        }
    args.notebook.write_text(json.dumps(current, ensure_ascii=False, indent=1) + '\n')
    (ROOT / 'pages/notebooks' / args.notebook.name).write_bytes(args.notebook.read_bytes())
    print('Recorded verified', evidence['runtime'], args.notebook.name, len(code_cells), 'cells')


if __name__ == '__main__':
    main()
