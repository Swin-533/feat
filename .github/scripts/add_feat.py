"""Добавляет черту из обращения (Issue) в feats.json.

Запускается из GitHub Action, когда вы ставите на обращение метку approved.
Текст обращения приходит через переменную окружения ISSUE_BODY.
"""
import html
import json
import os
import re
import sys
from pathlib import Path

FEATS_FILE = Path('feats.json')
FEATS_DIR = Path('feats-data')
MANIFEST_FILE = Path('feats-manifest.json')
ALLOWED_CATEGORIES = {'none', 'stat', 'skill', 'magic', 'armor_weapon'}
HEADINGS = {
    'Название на русском': 'ru',
    'Название на английском': 'en',
    'Предварительное условие': 'req',
    'Категория': 'req_cat',
    'Описание': 'desc',
}


def fail(message):
    print(f'Ошибка: {message}', file=sys.stderr)
    sys.exit(1)


def parse_body(body):
    """Разбирает обращение вида «### Заголовок / значение»."""
    body = body.replace('\r\n', '\n')
    first = {}
    for match in re.finditer(r'^### (.+?)\s*$', body, re.M):
        key = HEADINGS.get(match.group(1).strip())
        if key and key not in first:
            first[key] = match

    ordered = sorted(first.items(), key=lambda item: item[1].start())
    result = {}
    for i, (key, match) in enumerate(ordered):
        end = ordered[i + 1][1].start() if i + 1 < len(ordered) else len(body)
        result[key] = body[match.end():end].strip()
    return result


def to_html(text):
    """Обычный текст -> безопасный HTML: абзацы и списки."""
    bullet = re.compile(r'^\s*[-•*]\s+')
    parts = []
    for paragraph in re.split(r'\n\s*\n', text.strip()):
        lines = [line.rstrip() for line in paragraph.split('\n') if line.strip()]
        if not lines:
            continue
        if all(bullet.match(line) for line in lines):
            items = ''.join(
                '<li>' + html.escape(bullet.sub('', line)) + '</li>' for line in lines
            )
            parts.append('<ul>' + items + '</ul>')
        else:
            parts.append('<p>' + '<br>'.join(html.escape(line) for line in lines) + '</p>')
    return ''.join(parts)


def slug(value):
    value = re.sub(r'[^\w]+', '-', value.lower(), flags=re.UNICODE).strip('-')
    return value or 'feat'


def sync_split_files(feats):
    FEATS_DIR.mkdir(exist_ok=True)
    for path in FEATS_DIR.glob('*.json'):
        path.unlink()
    files = []
    for feat in feats:
        path = FEATS_DIR / f"{slug(feat['ru'])}.json"
        path.write_text(json.dumps(feat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        files.append(path.as_posix())
    MANIFEST_FILE.write_text(json.dumps(sorted(files), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    body = os.environ.get('ISSUE_BODY', '')
    data = parse_body(body)

    ru = data.get('ru', '').strip()
    en = data.get('en', '').strip()
    req = data.get('req', '').strip() or 'нет'
    req_cat = data.get('req_cat', '').strip()
    desc = data.get('desc', '').strip()

    if en == '-':
        en = ''
    if req_cat not in ALLOWED_CATEGORIES:
        req_cat = 'none'

    if not ru or not desc:
        fail('в обращении не найдены название или описание черты.')
    if len(ru) > 120 or len(en) > 120 or len(req) > 300 or len(desc) > 20000:
        fail('слишком длинное название, условие или описание.')

    feats = json.loads(FEATS_FILE.read_text(encoding='utf-8'))
    if any(f['ru'].strip().lower() == ru.lower() for f in feats):
        fail(f'черта «{ru}» уже есть в feats.json.')

    feats.append({
        'ru': ru,
        'en': en,
        'req': req,
        'req_cat': req_cat,
        'desc': to_html(desc),
    })

    FEATS_FILE.write_text(
        json.dumps(feats, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    sync_split_files(feats)
    print(f'Добавлена черта: {ru}')


if __name__ == '__main__':
    main()
