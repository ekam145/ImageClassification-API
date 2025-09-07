#FROM tensorflow/tensorflow:2.6.0
FROM python:3.8-slim
WORKDIR /usr/src/app
#RUN apt-get update && apt-get install -y \
  #libsm6 \
  #libxext6 \
  #libxrender-dev \
  #&& rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir --timeout=1000 -r requirements.txt
COPY . .
CMD ["python","app.py"]
