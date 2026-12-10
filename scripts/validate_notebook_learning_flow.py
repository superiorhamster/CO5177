"""Check the teaching structure without importing notebook dependencies."""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = [ROOT / 'ipynb/text/sentimentanalysis.ipynb',
         ROOT / 'ipynb/text/sentimentanalysis_eda.ipynb',
         ROOT / 'ipynb/image/intel_image_classification_eda.ipynb',
         ROOT / 'ipynb/image/intel_image_classification_trained.ipynb']


def main():
    for path in PATHS:
        notebook = json.loads(path.read_text())
        titles = [c for c in notebook['cells'] if c['cell_type'] == 'markdown'
                  and re.match(r'^# [^#]', ''.join(c['source']))]
        assert len(titles) == 1, path
        code = [c for c in notebook['cells'] if c['cell_type'] == 'code']
        assert code[0]['metadata']['task'] == 'Cài đặt và import'
        assert code[1]['metadata']['task'] == 'Cấu hình tập trung'
        exceptions = []
        for index, cell in enumerate(notebook['cells']):
            if cell['cell_type'] != 'code':
                continue
            source = ''.join(cell['source'])
            tree = ast.parse(source)
            assert index > 0 and notebook['cells'][index - 1]['cell_type'] == 'markdown'
            assert cell['metadata'].get('task')
            if cell is not code[0]:
                assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree)), (path, index)
            if len(source.splitlines()) > 30:
                assert cell['metadata'].get('length_exception'), (path, index)
                if cell not in code[:2]:
                    assert all(isinstance(n, (ast.FunctionDef, ast.ClassDef)) for n in tree.body)
                exceptions.append((index, len(source.splitlines())))
            assert not [o for o in cell.get('outputs', []) if o['output_type'] == 'error']
        assert ''.join(notebook['cells'][-1]['source']).startswith('## Tổng kết')
        compile('\n'.join(''.join(c['source']) for c in code), str(path), 'exec')
        print(f'{path.name}: {len(code)} code cells; documented long definition/setup cells: {exceptions}')


if __name__ == '__main__':
    main()
