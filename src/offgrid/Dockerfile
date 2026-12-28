# Opens suppliers' files and runs the model's sums. It holds no secrets and no project files.
FROM python:3.13-slim
RUN pip install --no-cache-dir pypdf==7.4.2 pillow==13.0.0 \
 && useradd --uid 10001 --no-create-home runner
USER 10001:10001
WORKDIR /tmp
