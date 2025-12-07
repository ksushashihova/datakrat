FROM python:3.12-slim

# Установка переменных окружения
ENV PYTHONBUFFERED=1 \
    POETRY_VERSION=2.1.2 \
    PATH="$POETRY_HOME/bin:$PATH" \
    POETRY_HOME=/usr/local/poetry

# Подготовка системы и установки необходимых зависимостей
RUN apt-get update && \
    apt-get install -y curl build-essential tk libtk8.6 redis systemctl && \
    apt-get clean
    
# Установка Poetry
RUN pip install poetry==$POETRY_VERSION


# Создание рабочей директори
WORKDIR /datakrat_app

# Копируем файлы из нашего проекта в рабочую директорию
COPY pyproject.toml poetry.lock* /datakrat_app/

RUN poetry --version

# Установка зависимостей(БЕЗ СОЗДАНИЯ ВИРТ. ОКР.)
RUN poetry config virtualenvs.create false && \
    poetry install --no-root
    
COPY . /datakrat_app


CMD ["poetry", "run", "python", "main.py"]