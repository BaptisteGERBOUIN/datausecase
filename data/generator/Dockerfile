FROM python:3.12-slim

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY events.py generator.py ./

ENTRYPOINT ["python", "generator.py"]
CMD ["--mode", "normal"]
