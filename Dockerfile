FROM python:3.12-slim

WORKDIR /flask2

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app.py .

CMD ["python", "-u", "app.py"]
