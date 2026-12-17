FROM python:3.12-slim
WORKDIR /service
ENV HOME=/tmp STATE=/state OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /state && chown 1000 /state
USER 1000
COPY train.py engine.py app.py urls.csv.gz audit.csv.gz ./
COPY demo/index.html demo/inspect.js demo/tldts.js demo/tldts-LICENSE.txt ./demo/
EXPOSE 7860
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","7860"]
