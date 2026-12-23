#!/usr/bin/env python3
"""Copy the modules for one Odoo series: build.py 19.0|20.0 TARGET_DIR

The source is written for 19.0. For 20.0 the version number changes and ir.model.access.csv becomes
ir.access.csv, because Odoo 20 replaced access rights and record rules with one model.
"""
import csv
import shutil
import sys
from pathlib import Path

series, target = sys.argv[1], Path(sys.argv[2])
for manifest in sorted(Path(__file__).resolve().parent.glob('*/__manifest__.py')):
    module = target / manifest.parent.name
    if module.exists():
        shutil.rmtree(module)
    shutil.copytree(manifest.parent, module, ignore=shutil.ignore_patterns('__pycache__'))
    text = manifest.read_text().replace("'version': '19.0.", f"'version': '{series}.")
    if series == '20.0':
        text = text.replace('ir.model.access.csv', 'ir.access.csv')
        old = module / 'security/ir.model.access.csv'
        with old.open() as source, (module / 'security/ir.access.csv').open('w', newline='') as result:
            writer = csv.writer(result, lineterminator='\n')
            writer.writerow(['id', 'name', 'model_id', 'group_id/id', 'operation', 'domain'])
            for row in csv.DictReader(source):
                rights = ''.join(letter for letter, key in zip('crud', ('create', 'read', 'write', 'unlink')) if row[f'perm_{key}'] == '1')
                writer.writerow([row['id'], row['name'], row['name'], row['group_id:id'], rights, ''])
        old.unlink()
    (module / '__manifest__.py').write_text(text)
