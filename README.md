## Что было сделано

- Заменены пустые starter-тесты в `tests/test_skeleton.py` на полноценный набор
  unit-тестов
- Покрыты все публичные функции из `billing.calculator`.
- Для условных веток добавлены граничные значения: нули, отрицательные числа,
  пороги bulk-скидок `9/10/19/20`, границы refund-процента `0/1`, будние и
  выходные даты
- Добавлены проверки округления `ROUND_HALF_UP`, регистронезависимых кодов
  купонов и валют, точного текста исключений и корректировки последней части
  при разбиении платежа
- Добавлен `setup.cfg`, чтобы `mutmut run` использовал каталог `billing` без
  дополнительных CLI-аргументов
- Команда `make htmlcov` обновлена так, чтобы HTML-отчет строился с branch
  coverage: `pytest --cov=billing --cov-branch --cov-report=html`

## Итоговые метрики

Команда проверки покрытия:

```bash
python3 -m pytest --cov=billing --cov-branch --cov-report=html --cov-report=term-missing -q
```

Результат:

- Tests: `83 passed`
- Branch coverage: `100%`
- Statement coverage: `100%`

Команда mutation testing:

```bash
python3 -m mutmut run
python3 -m mutmut results
```

Результат из `.mutmut-cache`:

- Всего мутантов: `107`
- Убито: `103`
- Выжило: `3`
- Suspicious: `1`
- Mutation Score: `96.26%`

Оставшиеся surviving-мутанты являются эквивалентными по наблюдаемому поведению:

- `apply_coupon(..., None)`: замена fallback-ключа `""` на `"XXXX"` не меняет
  результат, потому что оба ключа отсутствуют в `COUPON_CODES` и дают `0.0`.
- `round_money`: изменения знака или коэффициента quantize-шаблона
  `Decimal((0, (1,), -decimals))` не меняют используемую точность округления,
  так как для `quantize` важен exponent.

Файл `mut.json` сформирован из SQLite-кэша `.mutmut-cache`, потому что
доступные версии `mutmut 2.4.x/2.5.1` не поддерживают команду
`mutmut results json`. В JSON включены summary, список всех мутантов и diff для
неубитых мутантов

Команда, которой был сгенерирован расширенный `mut.json`:

```bash
python3 - <<'PY' > mut.json
import json
import sqlite3
import subprocess
import sys

con = sqlite3.connect(".mutmut-cache")
rows = con.execute(
    """
    select m.id, sf.filename, l.line_number, l.line, m."index", m.status
    from Mutant m
    join Line l on l.id = m.line
    join SourceFile sf on sf.id = l.sourcefile
    order by m.id
    """
).fetchall()

status_counts = {}
for *_, status in rows:
    status_counts[status] = status_counts.get(status, 0) + 1

total = len(rows)
killed = status_counts.get("ok_killed", 0)
non_killed_statuses = {"bad_survived", "ok_suspicious", "bad_timeout", "bad_suspicious"}

payload = {
    "tool": "mutmut",
    "version": "2.5.1",
    "summary": {
        "total": total,
        "killed": killed,
        "survived": status_counts.get("bad_survived", 0),
        "suspicious": status_counts.get("ok_suspicious", 0)
        + status_counts.get("bad_suspicious", 0),
        "timeout": status_counts.get("bad_timeout", 0)
        + status_counts.get("ok_timeout", 0),
        "status_counts": status_counts,
        "mutation_score": round(killed / total * 100, 2) if total else 0.0,
    },
    "mutants": [
        {
            "id": mutant_id,
            "file": filename,
            "line_number": line_number,
            "line": line,
            "index": index,
            "status": status,
        }
        for mutant_id, filename, line_number, line, index, status in rows
    ],
    "non_killed_mutants": [],
}

for mutant_id, filename, line_number, line, index, status in rows:
    if status not in non_killed_statuses:
        continue
    diff = subprocess.run(
        [sys.executable, "-m", "mutmut", "show", str(mutant_id)],
        check=True,
        text=True,
        capture_output=True,
    ).stdout
    payload["non_killed_mutants"].append(
        {
            "id": mutant_id,
            "file": filename,
            "line_number": line_number,
            "line": line,
            "index": index,
            "status": status,
            "diff": diff,
        }
    )

print(json.dumps(payload, indent=2, ensure_ascii=False))
PY
```
