FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends g++ libosmesa6 libgl1 libegl1 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/config-sim-bench
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir '.[dev]'
ARG BUNDLE=build/lge-demo-padlock-0.1.1
COPY ${BUNDLE} /opt/environments/lge-demo-padlock/0.1.1
ENV SIMBENCH_HOME=/opt/simbench MUJOCO_GL=osmesa
RUN python /opt/environments/lge-demo-padlock/0.1.1/bootstrap/build_native.py /opt/environments/lge-demo-padlock/0.1.1 && simbench register /opt/environments/lge-demo-padlock/0.1.1
ENTRYPOINT ["simbench"]
CMD ["smoke", "lge-demo-padlock", "--images"]
