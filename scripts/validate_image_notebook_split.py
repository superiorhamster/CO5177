"""Check independent Image notebooks and identical leakage-safe preparation."""
import argparse
import ast
import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {'eda': 'intel_image_classification_eda.ipynb',
         'train-eval': 'intel_image_classification_trained.ipynb'}
KEYS = ('sample_id', 'source_split', 'row_index', 'label', 'rgb_hash', 'split')
FIGURES = {'eda-samples.png', 'eda-geometry.png', 'eda-quality.png', 'eda-extremes.png',
           'eda-class-counts.png', 'eda-duplicates.png', 'eda-transforms.png'}


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def preparation_rows(path):
    rows = read_csv(path)
    assert len({row['sample_id'] for row in rows}) == len(rows)
    groups = {split: [row for row in rows if row['split'] == split] for split in ('train', 'val', 'test')}
    for split, group in groups.items():
        assert group and {int(row['label']) for row in group} == set(range(6)), split
    for left, right in combinations(groups, 2):
        assert not {row['rgb_hash'] for row in groups[left]} & {row['rgb_hash'] for row in groups[right]}
    return sorted(tuple(row[key] for key in KEYS) for row in rows)


def check_eda(directory):
    verification = json.loads((directory / 'verification.json').read_text())
    assert verification['status'] == 'passed' and verification['cpu_only']
    assert verification['full_dataset'] and not verification['training_performed']
    assert set(verification['figures']) == FIGURES
    assert {path.name for path in (directory / 'eda').glob('*.png')} == FIGURES
    assert json.loads((directory / 'environment.json').read_text())['device'] == 'cpu'
    source = json.loads((directory / 'dataset_source.json').read_text())
    assert source['resolved_version'] == 2 and len(source['class_names']) == 6
    audit = read_csv(directory / 'image_audit.csv')
    assert len(audit) == sum(source['loaded_splits'].values())
    assert len({row['sample_id'] for row in audit}) == len(audit)
    manifest = preparation_rows(directory / 'split_manifest.csv')
    assert manifest == preparation_rows(directory / 'split_manifest_full.csv')
    raw_manifest = read_csv(directory / 'split_manifest.csv')
    import io
    text = io.StringIO(newline='')
    writer = csv.writer(text, lineterminator='\n')
    writer.writerow(['sample_id', 'label', 'rgb_hash', 'split'])
    writer.writerows([row[key] for key in ('sample_id', 'label', 'rgb_hash', 'split')] for row in raw_manifest)
    assert hashlib.sha256(text.getvalue().encode()).hexdigest() == verification['manifest_digest']
    source_eda = json.loads((directory / 'eda/eda_source.json').read_text())
    assert source_eda['manifest_digest'] == verification['manifest_digest']
    print(f'Image EDA: {len(audit)} raw images, {len(manifest)} prepared images, seven figures and CPU verification passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eda-results', type=Path)
    parser.add_argument('--training-results', type=Path)
    parser.add_argument('--baseline-results', type=Path)
    args = parser.parse_args()
    trees = {}
    for role, name in NAMES.items():
        path = ROOT / 'ipynb/image' / name
        notebook = json.loads(path.read_text())
        assert notebook['metadata']['workflow']['role'] == role
        assert notebook['metadata']['workflow']['independent_execution']
        source = '\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code')
        trees[role] = ast.parse(source)
    functions = lambda tree: {node.name: ast.dump(node, include_attributes=False)
                              for node in tree.body if isinstance(node, ast.FunctionDef)}
    eda, train = map(functions, (trees['eda'], trees['train-eval']))
    for name in ('decode_image', 'image_from_row', 'pixel_hash', 'clean_and_split', 'verify_splits', 'training_transform'):
        assert eda[name] == train[name], name
    assert not {'build_model', 'train_transfer', 'evaluate_final_model', 'train_epoch'} & eda.keys()
    assert not {'plot_transform_preview', 'geometry_summary', 'recommend', 'save_eda_figure'} & train.keys()
    for tree in trees.values():
        config = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Config')
        values = {node.target.id: ast.literal_eval(node.value) for node in config.body if isinstance(node, ast.AnnAssign)}
        assert values['seed'] == 42 and values['val_fraction'] == 0.2
        assert values['dataset_id'] == 'puneet6060/intel-image-classification'
    print('Independent EDA / train-eval structure and shared preparation functions passed')
    if args.eda_results:
        check_eda(args.eda_results)
        full = preparation_rows(args.eda_results / 'split_manifest.csv')
        for other in (args.training_results, args.baseline_results):
            if other:
                assert full == preparation_rows(other / 'split_manifest_full.csv')
                print('Full preparation manifest matches:', other)


if __name__ == '__main__':
    main()
