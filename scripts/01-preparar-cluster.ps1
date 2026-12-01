# Crea el clúster kind, instala Argo Rollouts y construye/carga las 3 imágenes.
# Requisitos: Docker Desktop en ejecución, kind, kubectl, Helm (opcional).
# Ejecutar desde la raíz del repositorio:  .\scripts\01-preparar-cluster.ps1

Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "== 1. Crear clúster kind" -ForegroundColor Cyan
kind create cluster --config kind-config.yaml

Write-Host "== 2. Instalar Argo Rollouts controller" -ForegroundColor Cyan
kubectl create namespace argo-rollouts
# --server-side es necesario: los CRD de Argo superan el límite de anotaciones de apply normal
kubectl apply --server-side --force-conflicts -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
kubectl -n argo-rollouts rollout status deployment/argo-rollouts --timeout=180s

Write-Host "== 3. Construir imágenes v1, v2 y v2-fallo (versión defectuosa simulada)" -ForegroundColor Cyan
docker build --build-arg APP_VERSION=v1 --build-arg APP_COLOR=blue -t demo-app:v1 app
docker build --build-arg APP_VERSION=v2 --build-arg APP_COLOR=green -t demo-app:v2 app
docker build --build-arg APP_VERSION=v2 --build-arg APP_COLOR=red --build-arg SIMULATE_FAILURE=true -t demo-app:v2-fallo app

Write-Host "== 4. Cargar imágenes en el clúster kind (no hace falta registry)" -ForegroundColor Cyan
kind load docker-image demo-app:v1 demo-app:v2 demo-app:v2-fallo --name argo-demo

Write-Host "Listo. Siguiente paso: kubectl apply -f k8s/namespace.yaml" -ForegroundColor Green
