"""Удаляет черту из feats.json по обращению (Issue).

Запускается из GitHub Action, когда вы ставите на обращение метку remove.
Текст обращения приходит через переменную окружения ISSUE_BODY.
"""
import json
import os
import re
import sys
from pathlib import Path

FEATS_FILE = Path('feats.json')


def fail(message):
    print(f'Ошибка: {message}', file=sys.stderr)
    sys.exit(1)


def get_target_name(body):
    """Достаёт название из блока «### Черта для удаления»."""
    body = body.replace('\r\n', '\n')
    match = re.search(r'^### Черта для удаления\s*\n(.+?)\s*(?:\n\s*\n|\n### |\Z)', body, re.M | re.S)
    return match.group(1).strip() if match else ''


def main():
    name = get_target_name(os.environ.get('ISSUE_BODY', ''))
    if not name:
        fail('в обращении не найдено название черты для удаления.')

    feats = json.loads(FEATS_FILE.read_text(encoding='utf-8'))
    kept = [f for f in feats if f['ru'].strip().lower() != name.lower()]

    if len(kept) == len(feats):
        fail(f'черта «{name}» не найдена в feats.json.')

    FEATS_FILE.write_text(
        json.dumps(kept, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    print(f'Удалена черта: {name}')


if __name__ == '__main__':
    main()
