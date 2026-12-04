# Конфигурационное управление — ПР №2

Вариант №11. Визуализация графа зависимостей npm.

## Этап 1. Минимальный прототип с конфигурацией

CLI принимает параметры, проверяет их и выводит в формате ключ-значение.
На данном этапе программа не выполняет сетевые запросы и не строит граф.

## Настройки

| Опция | Назначение | Значение по умолчанию |
| --- | --- | --- |
| `--package` | Имя пакета | Обязательная опция |
| `--repository` | URL npm или путь к тестовому файлу | https://registry.npmjs.org |
| `--test-mode` | Тестовый режим | Выключен |
| `--output` | Имя SVG-файла | `graph.svg` |
| `--ascii` | Вывод ASCII-дерева | Выключен |
| `--filter` | Подстрока для исключения пакетов | Пустая строка |

В тестовом режиме используются имена пакетов A–Z и локальный JSON-файл.
На первом этапе проверяется наличие файла, без анализа его содержимого.

## Функции

- `create_parser` — создаёт парсер командной строки.
- `validate_package` — проверяет имя пакета.
- `validate_repository` — проверяет URL или наличие тестового файла.
- `validate_output` — проверяет имя SVG-файла и каталог назначения.
- `parse_config` — разбирает и проверяет параметры.
- `main` — выводит настройки в формате ключ-значение.

## Сборка и запуск

Требуется Python 3. Сторонние библиотеки и отдельная сборка не нужны.
Команды выполняются из корневого каталога проекта в PowerShell.

```powershell
.\run.bat --help
.\run.bat --package express
.\run.bat --package express --output express.svg --ascii --filter debug
.\run.bat --package A --test-mode --repository examples/repository.json
```

Примеры ошибок (ожидается сообщение `error`):

```powershell
.\run.bat
.\run.bat --package "bad name"
.\run.bat --package express --repository invalid
.\run.bat --package express --output graph.png
.\run.bat --package express --ascii false
.\run.bat --package express --filter " "
.\run.bat --package A --test-mode false
```

## Тестирование

```powershell
python -m unittest discover -s tests -v
```

Тесты проверяют параметры, тестовый режим, ошибки и вывод конфигурации.
