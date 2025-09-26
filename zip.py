import os
import zipfile

EXCLUDE_DIRS = {'venv', '__pycache__', '.git', '.idea'}
EXCLUDE_EXT = {'.pyc', '.pyo', '.pyd', '.zip', '.tar.gz'}

with zipfile.ZipFile('project_clean.zip', 'w', zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk('.'):
        # Пропускаем нежелательные папки
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]

        for file in files:
            filepath = os.path.join(root, file)
            if (any(filepath.endswith(ext) for ext in EXCLUDE_EXT) or
                any(part in EXCLUDE_DIRS for part in filepath.split(os.sep))):
                continue
            zipf.write(filepath, arcname=os.path.relpath(filepath, '.'))

print("✅ Архив project_clean.zip успешно создан.")
