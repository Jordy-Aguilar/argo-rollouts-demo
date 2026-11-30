FROM python:3.12-alpine

# La identidad de cada imagen (v1, v2, v2-fallo) se fija en build.
ARG APP_VERSION=v1
ARG APP_COLOR=blue
ARG SIMULATE_FAILURE=false

ENV APP_VERSION=$APP_VERSION \
    APP_COLOR=$APP_COLOR \
    SIMULATE_FAILURE=$SIMULATE_FAILURE \
    PORT=8080

WORKDIR /app
COPY server.py .

EXPOSE 8080
CMD ["python", "-u", "server.py"]
