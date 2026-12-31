# Linux x86-64 environment for the acoustic tools (Grus C-model libraries are x86-64 Linux only).
# On a Mac: docker build --platform linux/amd64 -t g2-work workspace
FROM --platform=linux/amd64 python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ git ffmpeg ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/NationalChip/gxDNN.git /tmp/g2gxhost \
 && git -C /tmp/g2gxhost checkout 0637b47c8fa0031f8f5651a903cd7d14716382fd \
 && git clone https://github.com/NationalChip/lvp_kws.git /tmp/lvp_kws \
 && git -C /tmp/lvp_kws checkout 8bf9ee5cb6eeb226011e61c15fa4981b83b93bd5
COPY requirements-acoustic.txt /tmp/requirements-acoustic.txt
RUN pip install --no-cache-dir -r /tmp/requirements-acoustic.txt
ENV G2_WORK=/work G2_RECORDINGS=/recordings PYTHONPATH=/repo:/repo/tests OPENBLAS_NUM_THREADS=1
WORKDIR /work/cc
