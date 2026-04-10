FROM python:3.14

ENV APP_HOME /app

WORKDIR $APP_HOME

RUN pip install poetry

COPY pyproject.toml poetry.lock* ./

RUN poetry config virtualenvs.create false && poetry install --only main --no-interaction --no-ansi

COPY . .

EXPOSE 3000

CMD ["python", "main.py"]