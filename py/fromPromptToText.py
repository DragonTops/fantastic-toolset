import os
import re

def split_file_by_tags(input_filename, input_prefixfoldername):

    if not os.path.exists(input_filename):
        print(f"Ошибка: Файл '{input_filename}' не найден")
        return

    with open(input_filename, 'r', encoding='utf-8') as f:
        content = f.read()

    content = fixPythonFile(content)

    pattern = r'---start: (.*?)---(.*?)---end: \1---'
    matches = re.findall(pattern, content, re.DOTALL)

    for filename, file_content in matches:
        filename = filename.strip()

        
        dir_name = os.path.dirname(filename)
        
        if (input_prefixfoldername != ""):

            if (dir_name == ""):
                filename = input_prefixfoldername + "/" + filename
                dir_name = input_prefixfoldername + "/" + dir_name
            else:
                filename = input_prefixfoldername + "/" + dir_name + "/" + filename.replace(dir_name + "/", "")
                dir_name = input_prefixfoldername + "/" + dir_name

        
            
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
            
        
        with open(filename, 'w', encoding='utf-8') as f:
            print("- " + filename)
            f.write(file_content.strip())

    print(f"Создано файлов: {len(matches)}")


import os
import re
import subprocess
import sys

def run_python_files(input_filename):
    """
    Выполняет Python файлы, помеченные тегами ---run: <filename>--- в указанном файле
    """
    if not os.path.exists(input_filename):
        print(f"Ошибка: Файл '{input_filename}' не найден")
        return

    with open(input_filename, 'r', encoding='utf-8') as f:
        content = f.read()

    content = fixPythonFile(content)

    # Ищем все теги ---run: <filename>---
    pattern = r'---run:\s*(.*?)\s*---'
    matches = re.findall(pattern, content)

    if not matches:
        print("Не найдено файлов для выполнения")
        return

    executed_count = 0
    failed_count = 0

    for filename in matches:
        filename = filename.strip()
        
        if not os.path.exists(filename):
            print(f"Файл '{filename}' не найден, пропускаем")
            failed_count += 1
            continue

        if not filename.endswith('.py'):
            print(f"Файл '{filename}' не является Python файлом, пропускаем")
            continue

        print(f"Запускаем файл: {filename}")
        print("-" * 50)

        try:
            # Запускаем Python файл с указанием кодировки
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            
            result = subprocess.run(
                [sys.executable, filename],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=30,
                env=env
            )

            # Выводим результат с обработкой кодировки
            if result.stdout:
                print("Вывод:")
                try:
                    print(result.stdout)
                except UnicodeEncodeError:
                    # Если все же возникает ошибка, заменяем проблемные символы
                    print(result.stdout.encode('utf-8', errors='replace').decode('utf-8'))
            
            if result.stderr:
                print("Ошибки:")
                try:
                    print(result.stderr)
                except UnicodeEncodeError:
                    print(result.stderr.encode('utf-8', errors='replace').decode('utf-8'))
            
            if result.returncode == 0:
                print(f"Файл '{filename}' выполнен успешно")
                executed_count += 1
            else:
                print(f"Файл '{filename}' завершился с кодом ошибки: {result.returncode}")
                failed_count += 1

        except subprocess.TimeoutExpired:
            print(f"Файл '{filename}' превысил время выполнения")
            failed_count += 1
        except Exception as e:
            print(f"Ошибка при выполнении файла '{filename}': {e}")
            failed_count += 1

        print("-" * 50)

    print(f"\nИтог:")
    print(f"Успешно выполнено: {executed_count}")
    print(f"Не удалось выполнить: {failed_count}")
    print(f"Всего найдено файлов: {len(matches)}")



def fixPythonFile(text):
    return text.replace("import .", "import ").replace("from .", "from ")

if __name__ == "__main__":
    if (os.path.isfile("input.txt")):
        input_filename = "input.txt"
    else:
        input_filename = input("Введите имя исходного файла: ")

    input_filename = os.path.abspath(input_filename) 

    input_prefixfoldername = input("Введите имя префикс пути файла: ")

    split_file_by_tags(input_filename, input_prefixfoldername)

    if input_prefixfoldername != "":
        os.chdir("./" + input_prefixfoldername)

    if (os.path.isfile("requirements.txt")):
        os.system('pip install -r requirements.txt')
    
    run_python_files(input_filename)
