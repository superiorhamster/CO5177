"""Execute an unchanged standalone notebook in a fresh Colab child kernel.

Smoke is the default; --mode full uses the full collector. EDA runs in full on CPU. Raw outputs and
kernel-issued execution counts are downloaded before the owned VM is released.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


def remote_script(notebook, kind, collector):
    return '\n'.join([
        'import hashlib, json, os, runpy, shutil, subprocess, sys, traceback, zipfile',
        'from pathlib import Path',
        'import nbformat',
        'from nbclient import NotebookClient',
        "os.environ['NOTEBOOK_SMOKE'] = '1'",
        "pretrained_archive = Path('/content/co5177-pretrained.zip')",
        "parts = sorted(Path('/content').glob('co5177-pretrained.zip.part-*'))",
        'if parts:',
        "    with pretrained_archive.open('wb') as target:",
        '        for part in parts:',
        "            with part.open('rb') as stream: shutil.copyfileobj(stream, target)",
        '            part.unlink()',
        'pretrained_source = None',
        'if pretrained_archive.is_file():',
        "    pretrained = Path('/content/co5177-phobert')",
        '    with zipfile.ZipFile(pretrained_archive) as archive:',
        '        assert all(Path(item.filename).name == item.filename for item in archive.infolist())',
        '        archive.extractall(pretrained)',
        "    pretrained_source = json.loads((pretrained / 'pretrained_source.json').read_text())",
        "    for entry in pretrained_source['files']:",
        "        path = pretrained / entry['file']",
        '        if path.is_file():',
        "            with path.open('rb') as stream: assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256']",
        "    os.environ['PHOBERT_MODEL_PATH'] = str(pretrained)",
        f'payload = {notebook.read_text()!r}',
        "source = Path('/content/smoke-input.ipynb')",
        "source.write_text(payload, encoding='utf-8')",
        "output = Path('/content/smoke-output.ipynb')",
        "events = Path('/content/smoke-events.jsonl')",
        "nb = nbformat.reads(payload, as_version=4)",
        'for cell in nb.cells:',
        "    if cell.cell_type == 'code':",
        '        cell.outputs = []',
        '        cell.execution_count = None',
        'def on_cell_start(cell, cell_index, **kwargs):',
        "    if cell.cell_type != 'code': return",
        "    event = {'cell_index': cell_index, 'cell_id': cell.id}",
        "    with events.open('a') as stream: stream.write(json.dumps(event) + '\\n')",
        "    print('Executing notebook cell', cell_index, flush=True)",
        "client = NotebookClient(nb, timeout=3600, kernel_name='python3', allow_errors=False,",
        "    resources={'metadata': {'path': '/content'}}, on_cell_start=on_cell_start)",
        "gpu = subprocess.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip() if shutil.which('nvidia-smi') else None",
        "state = {'status': 'running', 'kind': " + repr(kind) + ", 'training_mode': 'smoke', 'fresh_kernel': True, 'gpu': gpu, 'pretrained_source': pretrained_source}",
        'try:',
        '    client.execute()',
        "    counts = [cell.execution_count for cell in nb.cells if cell.cell_type == 'code']",
        "    assert counts == list(range(1, len(counts) + 1)), counts",
        "    state.update(status='passed', code_cells=len(counts), execution_counts=counts)",
        'except BaseException as error:',
        "    state.update(status='failed', error=str(error))",
        '    traceback.print_exc()',
        'finally:',
        '    nbformat.write(nb, output)',
        "    Path('/content/smoke-verification.json').write_text(json.dumps(state, indent=2))",
        "if state['status'] != 'passed': raise RuntimeError(state.get('error'))",
        ("target = Path('/content/smoke-artifacts.zip')\n"
         "with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:\n"
         f"    for path in Path({'/content/intel_eda_results' if kind == 'image-eda' else '/content/vlsp_eda_results'!r}).rglob('*'):\n"
         "        if path.is_file() and path.suffix in {'.csv', '.json', '.png'}:\n"
         "            archive.write(path, path.relative_to('/content'))") if kind in {'eda', 'image-eda'} else
        (f"Path('/content/collect_smoke.py').write_text({collector.read_text()!r})\n"
         f"os.environ.update(ARCHIVE_KIND={kind!r}, ARCHIVE_MODE='smoke')\n"
         "runpy.run_path('/content/collect_smoke.py')\n"
         f"Path('/content/oxford-{kind}-smoke.zip').replace('/content/smoke-artifacts.zip')"),
        "print('Passed: clean-kernel Colab execution and artifact collection.', flush=True)",
    ]) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('--kind', choices=['text', 'image', 'eda', 'image-eda'], required=True)
    parser.add_argument('--mode', choices=['smoke', 'full'], default='smoke')
    parser.add_argument('--session', required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--collect-existing', action='store_true',
                        help='Collect a completed run from this task\'s owned session after a local driver interruption')
    parser.add_argument('--pretrained-directory', type=Path,
                        help='Authorized original PhoBERT snapshot; transfers model files, never credentials')
    args = parser.parse_args()
    if args.mode == 'full':
        from run_colab_full import run_full
        run_full(args)
        return
    args.directory.mkdir(parents=True, exist_ok=True)
    source = args.directory / args.notebook.name
    if args.collect_existing:
        assert source.is_file(), 'Recovery requires the original dispatched source'
    else:
        source.write_bytes(args.notebook.read_bytes())
    remote = args.directory / 'execute_remote.py'
    if not args.collect_existing:
        remote.write_text(remote_script(source, args.kind, Path(__file__).with_name('collect_notebook_results.py')))
    base = ['colab', '--config', str(args.config)]
    state = {'status': 'starting', 'session': args.session, 'kind': args.kind,
             'started_utc': datetime.now(timezone.utc).isoformat(),
             'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
    created = False
    keepalive = None

    def command(arguments, **kwargs):
        return subprocess.run(base + arguments, check=True, stdin=subprocess.DEVNULL, **kwargs)

    try:
        if args.collect_existing:
            created = True
            state['recovered_collection'] = True
        else:
            command(['new', '-s', args.session] + ([] if args.kind in {'eda', 'image-eda'} else ['--gpu', 'T4']))
            created = True
        if args.pretrained_directory and not args.collect_existing:
            waiting = args.directory / 'wait_for_pretrained.py'
            waiting.write_text("from pathlib import Path\nimport time\n"
                               "print('Maintaining kernel connection during model transfer.', flush=True)\n"
                               "while not Path('/content/co5177-pretrained-ready').exists():\n"
                               "    time.sleep(5)\n")
            # A contents upload alone does not keep the kernel connection alive.
            with (args.directory / 'preparation.log').open('w') as log:
                keepalive = subprocess.Popen(base + ['exec', '-s', args.session, '--timeout', '0', '-f', str(waiting.resolve())],
                                             stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            with tempfile.TemporaryDirectory(prefix='co5177-pretrained-') as temporary:
                bundle = Path(temporary) / 'pretrained.zip'
                with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_STORED) as archive:
                    for path in args.pretrained_directory.iterdir():
                        if path.is_file() and (args.kind != 'eda' or path.suffix not in {'.bin', '.safetensors'}):
                            archive.write(path, path.name)
                # Bound each Jupyter contents request rather than sending a huge base64 body.
                parts = []
                with bundle.open('rb') as stream:
                    index = 0
                    while block := stream.read(16 * 1024 * 1024):
                        part = Path(temporary) / f'pretrained.part-{index:04d}'
                        part.write_bytes(block)
                        parts.append((part, f'/content/co5177-pretrained.zip.part-{index:04d}'))
                        index += 1
                def upload_part(item):
                    part, remote_path = item
                    for attempt in range(3):
                        try:
                            command(['upload', '-s', args.session, str(part), remote_path], timeout=240)
                            part.unlink()
                            return
                        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                            if attempt == 2:
                                raise
                            time.sleep(2)
                with ThreadPoolExecutor(max_workers=4) as pool:
                    list(pool.map(upload_part, parts))
                ready = Path(temporary) / 'ready'
                ready.write_text('ready\n')
                command(['upload', '-s', args.session, str(ready), '/content/co5177-pretrained-ready'], timeout=60)
            keepalive.wait(timeout=90)
            assert keepalive.returncode == 0, 'Preparation kernel connection failed'
        result = None
        if not args.collect_existing:
            with (args.directory / 'execution.log').open('w') as log:
                result = subprocess.run(base + ['exec', '-s', args.session, '--timeout', '0', '-f', str(remote.resolve())],
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        # Collect partial notebook/logs even when a cell fails.
        for remote_name, local_name in [('smoke-output.ipynb', source.stem + '_output.ipynb'),
                                        ('smoke-events.jsonl', 'events.jsonl'),
                                        ('smoke-verification.json', 'execution_verification.json')]:
            command(['download', '-s', args.session, '/content/' + remote_name, str(args.directory / local_name)])
        if result is not None:
            result.check_returncode()
        verification = json.loads((args.directory / 'execution_verification.json').read_text())
        assert verification['status'] == 'passed', verification
        command(['download', '-s', args.session, '/content/smoke-artifacts.zip', str(args.directory / 'artifacts.zip')])
        state['status'] = 'passed'
    except BaseException as error:
        state.update(status='failed', error=str(error))
        raise
    finally:
        if created:
            try:
                command(['stop', '-s', args.session])
                state['vm_released'] = True
            except BaseException as error:
                state.update(vm_released=False, cleanup_error=str(error))
        if keepalive is not None and keepalive.poll() is None:
            keepalive.terminate()
        state['completed_utc'] = datetime.now(timezone.utc).isoformat()
        (args.directory / 'driver.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(state, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
