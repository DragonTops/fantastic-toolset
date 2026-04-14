#!/usr/bin/env python3
"""
Утилита для работы с текстовыми файлами, размеченными тегами:
    ---start: путь/к/файлу---
    (содержимое)
    ---end: путь/к/файлу---
или
    ---end---

Использование:
    split: разделить входной файл на отдельные файлы.
    merge: собрать все файлы из каталога в один файл с тегами.
"""

import os
import sys
import argparse
import re
import fnmatch
from pathlib import Path


# -------------------- Работа с .gitignore --------------------
def load_gitignore_patterns(root_dir: Path) -> list:
    """Читает .gitignore из корня и возвращает список паттернов."""
    gitignore_path = root_dir / ".gitignore"
    patterns = []
    if gitignore_path.is_file():
        with open(gitignore_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    patterns.append(line)
    return patterns


def is_ignored(path: Path, root_dir: Path, patterns: list) -> bool:
    """
    Проверяет, должен ли файл/директория быть проигнорирован.
    Учитывает:
        - всегда игнорируются .git, node_modules
        - паттерны из .gitignore (упрощённая логика)
    """
    rel_path = path.relative_to(root_dir).as_posix()

    # Всегда игнорируем .git и node_modules на любом уровне
    parts = path.parts
    if ".git" in parts or "node_modules" in parts:
        return True

    # Проверяем паттерны .gitignore
    for pat in patterns:
        # Игнорируем пустые строки
        if not pat:
            continue
        # Обработка отрицания (пропускаем для простоты)
        if pat.startswith("!"):
            continue

        # Убираем trailing slash для директорий (fnmatch не понимает)
        if pat.endswith("/"):
            pat = pat[:-1]

        # Если паттерн содержит '/' или начинается с '**/', считаем от корня
        if "/" in pat or pat.startswith("**/"):
            if fnmatch.fnmatch(rel_path, pat) or fnmatch.fnmatch(rel_path, pat + "/*"):
                return True
        else:
            # Простое имя файла или шаблон без слеша – применяется к любой части пути
            if any(fnmatch.fnmatch(part, pat) for part in parts):
                return True
    return False


# -------------------- Режим разделения (split) --------------------
def split_file(input_file: str, base_dir: str = "."):
    """
    Читает input_file, ищет блоки между ---start: ...--- и ---end---,
    сохраняет содержимое в соответствующие файлы относительно base_dir.
    """
    if not os.path.isfile(input_file):
        print(f"Ошибка: файл '{input_file}' не найден.", file=sys.stderr)
        sys.exit(1)

    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        r"---start:\s*(.+?)---\s*\n(.*?)\n---end(?::\s*\1)?---",
        re.DOTALL
    )

    created_files = []
    for match in pattern.finditer(content):
        file_path = match.group(1).strip()
        file_content = match.group(2)

        full_path = Path(base_dir) / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, "w", encoding="utf-8") as f_out:
            f_out.write(file_content)
        created_files.append(str(full_path))
        print(f"Создан: {full_path}")

    if not created_files:
        print("Не найдено ни одного блока с тегами.")
    else:
        print(f"\nГотово. Создано файлов: {len(created_files)}")


# -------------------- Режим сборки (merge) --------------------
def merge_files(root_dir: str, output_file: str):
    """
    Рекурсивно обходит root_dir, собирает содержимое всех текстовых файлов
    (исключая бинарные и игнорируемые по .gitignore) и записывает в output_file.
    """
    root_path = Path(root_dir).resolve()
    output_path = Path(output_file)

    if not root_path.is_dir():
        print(f"Ошибка: директория '{root_path}' не существует.", file=sys.stderr)
        sys.exit(1)

    # Загружаем .gitignore из корня
    gitignore_patterns = load_gitignore_patterns(root_path)

    # Собираем все файлы, кроме игнорируемых
    all_files = []
    for entry in root_path.rglob("*"):
        if not entry.is_file():
            continue

        # Исключаем сам выходной файл, если он внутри сканируемой директории
        if entry.resolve() == output_path.resolve():
            continue

        # Проверяем игнорирование
        if is_ignored(entry, root_path, gitignore_patterns):
            continue

        # Проверяем, текстовый ли файл (пробуем прочитать первый байт как utf-8)
        try:
            with open(entry, "r", encoding="utf-8") as test:
                test.read(1)
        except UnicodeDecodeError:
            print(f"Пропущен бинарный файл: {entry.relative_to(root_path)}")
            continue

        all_files.append(entry)

    all_files.sort()

    with open(output_path, "w", encoding="utf-8") as out_f:
        for file_path in all_files:
            rel_path = file_path.relative_to(root_path).as_posix()

            try:
                with open(file_path, "r", encoding="utf-8") as f_in:
                    file_content = f_in.read()
            except Exception as e:
                print(f"Ошибка чтения {file_path}: {e}", file=sys.stderr)
                continue

            out_f.write(f"---start: {rel_path}---\n")
            out_f.write(file_content)
            if not file_content.endswith("\n"):
                out_f.write("\n")
            out_f.write(f"---end: {rel_path}---\n\n")
            print(f"Добавлен: {rel_path}")

    print(f"\nГотово. Результат сохранён в '{output_path}'")


# -------------------- Точка входа --------------------
def main():
    parser = argparse.ArgumentParser(
        description="Разделение/сборка текстовых файлов с тегами ---start: ...--- и ---end---"
    )
    parser.add_argument(
        "input",
        help="Входной файл (для split) или выходной файл (для merge)"
    )
    parser.add_argument(
        "--merge", "-m",
        action="store_true",
        help="Режим сборки: обойти каталог и создать один файл с тегами"
    )
    parser.add_argument(
        "--base-dir", "-b",
        default=None,
        help="Базовая директория: для split — куда создавать файлы, для merge — откуда собирать. "
             "Если не указана в merge, запрашивается интерактивно."
    )
    args = parser.parse_args()

    if args.merge:
        # Режим сборки
        if args.base_dir:
            root_dir = args.base_dir
        else:
            root_dir = input("Введите путь к корневой директории (префикс): ").strip()
            if not root_dir:
                print("Ошибка: путь не может быть пустым.", file=sys.stderr)
                sys.exit(1)
        merge_files(root_dir, args.input)
    else:
        # Режим разделения
        base = args.base_dir if args.base_dir else "."
        split_file(args.input, base)


if __name__ == "__main__":
    main()
