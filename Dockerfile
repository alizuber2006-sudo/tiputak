FROM python:3.12-slim

# System libraries needed by the screenshot reader (OpenCV).
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY .streamlit .streamlit
COPY models/baseline.joblib models/baseline.joblib
COPY tiputak tiputak
COPY app.py api.py ./

RUN useradd --create-home appuser
USER appuser

# The website is the default. For the API, run the image with:
#   uvicorn api:app --host 0.0.0.0 --port 8000
EXPOSE 8501 8000
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
