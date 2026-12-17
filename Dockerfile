FROM python:3.12-slim
WORKDIR /service
ENV HOME=/tmp STATE=/state OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /state /service/mlruns && chown 1000 /state /service/mlruns
USER 1000
COPY phishing/ ./phishing/
COPY data/ ./data/
COPY demo/index.html demo/inspect.js demo/tldts.js demo/tldts-LICENSE.txt ./demo/
EXPOSE 7860
CMD ["uvicorn","phishing.api:app","--host","0.0.0.0","--port","7860"]
