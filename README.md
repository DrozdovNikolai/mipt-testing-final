# Mutation testing homework

Проект содержит модуль `billing.calculator` с функциями расчета платежей,
налогов, скидок, валют, возвратов и вспомогательных проверок.

## Что было сделано

- Заменены пустые starter-тесты в `tests/test_skeleton.py` на полноценный набор
  unit-тестов.
- Покрыты все публичные функции из `billing.calculator`.
- Для условных веток добавлены граничные значения: нули, отрицательные числа,
  пороги bulk-скидок `9/10/19/20`, границы refund-процента `0/1`, будние и
  выходные даты.
- Добавлены проверки округления `ROUND_HALF_UP`, регистронезависимых кодов
  купонов и валют, точного текста исключений и корректировки последней части
  при разбиении платежа.
- Добавлен `setup.cfg`, чтобы `mutmut run` использовал каталог `billing` без
  дополнительных CLI-аргументов.
- Команда `make htmlcov` обновлена так, чтобы HTML-отчет строился с branch
  coverage: `pytest --cov=billing --cov-branch --cov-report=html`.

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
установленная версия `mutmut 2.5.1` не поддерживает команду
`mutmut results json`. В JSON включены summary, список всех мутантов и diff для
неубитых мутантов.
