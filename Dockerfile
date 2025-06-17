FROM python:3.12-slim

# OSパッケージのインストール（GDALなどGeoPandas依存）
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    g++ \
    gcc \
    gdal-bin \
    libgdal-dev \
    python3-dev \
    build-essential \
    libspatialindex-dev \
    libgeos-dev \
    libproj-dev \
    && rm -rf /var/lib/apt/lists/*

# GDALの環境変数設定（geopandasがこれを使用）
ENV CPLUS_INCLUDE_PATH=/usr/include/gdal
ENV C_INCLUDE_PATH=/usr/include/gdal

# 作業ディレクトリの設定
WORKDIR /app

# 必要ファイルをコピー
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# スクリプトをコピー
COPY script.py .

# デフォルトのコマンド
CMD ["python", "script.py"]
