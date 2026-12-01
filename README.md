# Despliegue progresivo con Argo Rollouts (Canary y Blue-Green)

Laboratorio que despliega dos versiones de una aplicación (v1 azul, v2 verde) en Kubernetes
usando el recurso `Rollout` de Argo Rollouts, con:

- **Canary**: incrementos de 20 %, pausas entre etapas, promoción manual y rollback tras un fallo simulado.
- **Blue-Green**: versión nueva en `preview`, validación manual y promoción/rollback instantáneos.

## Estructura

```
argo-rollouts-demo/
├── app/                      # Aplicación de prueba (Python stdlib) + Dockerfile
│   ├── server.py
│   └── Dockerfile
├── k8s/
│   ├── namespace.yaml
│   ├── canary/               # Rollout canary + servicios (stable, canary, svc)
│   └── bluegreen/            # Rollout blue-green + servicios (active, preview)
├── scripts/
│   ├── 01-preparar-cluster.ps1
│   └── probar-trafico.ps1    # Cuenta qué versión responde
├── informe/                  # Plantilla del informe y carpeta de capturas
├── kind-config.yaml
└── README.md
```

Imágenes (la identidad de cada una se fija al construirla):

| Imagen | Versión | Color | Comportamiento |
|---|---|---|---|
| `demo-app:v1` | v1 | azul | Estable, funciona |
| `demo-app:v2` | v2 | verde | Nueva versión correcta |
| `demo-app:v2-fallo` | v2 | rojo | Simula un problema: `/` y `/version` devuelven HTTP 500 y la readiness falla |

## Requisitos

| Herramienta | Para qué | Cómo |
|---|---|---|
| Docker Desktop | Construir imágenes y ejecutar kind | Instalar y **abrirlo** (con el motor en marcha). Requiere permisos de administrador. |
| kind | Clúster Kubernetes local | Ya instalado con winget |
| kubectl | Gestionar el clúster | Ya instalado con winget |
| kubectl argo rollouts | Ver, promover y hacer rollback | Descargar `kubectl-argo-rollouts-windows-amd64` desde <https://github.com/argoproj/argo-rollouts/releases/latest>, renombrarlo a `kubectl-argo-rollouts.exe` y ponerlo en una carpeta del PATH |

Comprobación:

```powershell
docker version
kind version
kubectl version --client
kubectl argo rollouts version
```

> Todos los comandos se ejecutan desde la raíz del repositorio (`argo-rollouts-demo`).
> Usa **dos terminales** de PowerShell: una para los comandos y otra con `kubectl argo rollouts get rollout ... --watch`.

---

## Paso 1 — Preparar el clúster

```powershell
.\scripts\01-preparar-cluster.ps1
```

Crea el clúster `argo-demo`, instala el controlador de Argo Rollouts, construye las tres imágenes y las carga en kind.

Verificación:

```powershell
kubectl get nodes
kubectl -n argo-rollouts get pods
docker images demo-app
```

📸 **CAPTURA 1** — `kubectl get nodes` + `kubectl -n argo-rollouts get pods` (controlador en `Running`).
📸 **CAPTURA 2** — `docker images demo-app` mostrando `v1`, `v2` y `v2-fallo`.

## Paso 2 — Desplegar la aplicación canary (versión v1)

```powershell
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/canary/
kubectl -n rollouts-demo get rollouts
kubectl argo rollouts get rollout demo-canary -n rollouts-demo --watch
```

Validar v1 directamente (terminal aparte, déjala abierta):

```powershell
kubectl -n rollouts-demo port-forward svc/demo-canary-svc 8080:80
```

Abre <http://localhost:8080> → página **azul v1**.

📸 **CAPTURA 3** — `kubectl argo rollouts get rollout demo-canary` con estado `Healthy` y 5 pods v1.
📸 **CAPTURA 4** — Navegador en `localhost:8080` mostrando **v1** (azul).

## Paso 3 — Lanzar la nueva versión v2 (canary 20 %)

Cierra el `port-forward` del paso anterior (Ctrl+C) y, en la terminal de comandos:

```powershell
kubectl argo rollouts set image demo-canary app=demo-app:v2 -n rollouts-demo
```

Observa el `--watch`: aparece 1 pod `canary` (20 % de 5 réplicas) y el rollout queda **Paused** en el escalón 20 %, esperando promoción manual (`pause: {}`).

📸 **CAPTURA 5** — Vista `get rollout --watch` con **setWeight 20**, estado `Paused`, 1 pod canary v2 + 4 estables v1.

Validar la v2 en la ruta canary de forma aislada (validación manual):

```powershell
kubectl -n rollouts-demo port-forward svc/demo-canary-canary 8081:80
```

Abre <http://localhost:8081> → página **verde v2**.

📸 **CAPTURA 6** — Navegador en `localhost:8081` mostrando **v2** (verde).

Reparto de tráfico (el 20 % de las peticiones debería ir a v2):

```powershell
.\scripts\probar-trafico.ps1 -Peticiones 40
```

📸 **CAPTURA 7** — Salida de `probar-trafico.ps1` con la distribución (aprox. 80 % v1 / 20 % v2).

## Paso 4 — Promoción manual y avance por escalones

Tras validar v2, promociona manualmente:

```powershell
kubectl argo rollouts promote demo-canary -n rollouts-demo
```

Ahora el rollout avanza 40 % → (pausa 90 s) → 60 % → (pausa 90 s) → 80 % → (pausa 90 s) → 100 %. Durante cada pausa puedes validar la versión con `probar-trafico.ps1` o con el `port-forward`.

📸 **CAPTURA 8** — `get rollout --watch` tras la promoción, mostrando el avance a **40 %** y la cuenta atrás de la pausa.
📸 **CAPTURA 9** — Estado final `Healthy` con **v2 al 100 %** (`kubectl -n rollouts-demo get pods`).

## Paso 5 — Simular un fallo y hacer rollback

Ahora desplegamos una versión defectuosa (`v2-fallo`):

```powershell
kubectl argo rollouts set image demo-canary app=demo-app:v2-fallo -n rollouts-demo
```

El pod canary no supera la readiness probe. El rollout se queda atascado en el escalón inicial, y tras 120 s (`progressDeadlineSeconds`) pasa a `Degraded`. Mientras tanto, **el servicio estable sigue sirviendo v2** (la última versión promocionada):

```powershell
kubectl argo rollouts get rollout demo-canary -n rollouts-demo
kubectl -n rollouts-demo get pods -o wide
.\scripts\probar-trafico.ps1 -Peticiones 20
```

📸 **CAPTURA 10** — `get rollout` con el rollout en `Degraded` / `ProgressDeadlineExceeded` y pod canary en `0/1 Ready` (fallo detectado).
📸 **CAPTURA 11** — Salida de `probar-trafico.ps1` mostrando que los usuarios siguen recibiendo v2 (ERROR no debería aparecer en los pods estables).

Ejecutar el rollback:

```powershell
kubectl argo rollouts abort demo-canary -n rollouts-demo
kubectl argo rollouts undo demo-canary -n rollouts-demo
```

- `abort`: detiene el despliegue y devuelve todo el tráfico a la versión estable.
- `undo`: vuelve a la revisión anterior en la especificación del rollout. La revisión anterior al fallo es **v2** (promocionada en el paso 4), así que el rollback deja v2 como versión activa.

Verificación:

```powershell
kubectl argo rollouts get rollout demo-canary -n rollouts-demo
kubectl -n rollouts-demo get rollout demo-canary -o jsonpath="{.spec.template.spec.containers[0].image}"
.\scripts\probar-trafico.ps1 -Peticiones 20
```

📸 **CAPTURA 12** — `get rollout` tras el rollback: `Healthy`, imagen `demo-app:v2`, sin pods `v2-fallo`.
📸 **CAPTURA 13** — Historial de revisiones (`kubectl argo rollouts status` / `get rollout` con ReplicaSets) y `probar-trafico.ps1` con 100 % v2.

## Paso 6 — Estrategia Blue-Green

```powershell
kubectl apply -f k8s/bluegreen/
kubectl argo rollouts get rollout demo-bluegreen -n rollouts-demo --watch
```

📸 **CAPTURA 14** — `demo-bluegreen` `Healthy` con v1 activa (3 pods).

Desplegar v2 (se crea completa en `preview`, sin tráfico real):

```powershell
kubectl argo rollouts set image demo-bluegreen app=demo-app:v2 -n rollouts-demo
```

Validar `preview` (v2) y `active` (v1) a la vez:

```powershell
kubectl -n rollouts-demo port-forward svc/demo-bluegreen-preview 8082:80   # terminal aparte
kubectl -n rollouts-demo port-forward svc/demo-bluegreen-active 8083:80    # otra terminal
```

<http://localhost:8082> → **verde v2** (preview) · <http://localhost:8083> → **azul v1** (activa).

📸 **CAPTURA 15** — `get rollout demo-bluegreen --watch` en estado `Paused` con dos ReplicaSets (activa v1 / preview v2).
📸 **CAPTURA 16** — Dos navegadores o pestañas: `8082` (v2 preview) y `8083` (v1 activa).

Promoción manual:

```powershell
kubectl argo rollouts promote demo-bluegreen -n rollouts-demo
```

📸 **CAPTURA 17** — Tras promover: `active` apunta a v2 y `localhost:8083` muestra **verde v2**.

Rollback instantáneo blue-green (dentro de `scaleDownDelaySeconds: 300`, la versión anterior sigue disponible):

```powershell
kubectl argo rollouts undo demo-bluegreen -n rollouts-demo
```

📸 **CAPTURA 18** — `undo` y estado final con v1 de nuevo activa (azul).

## Paso 7 — Limpieza

```powershell
kind delete cluster --name argo-demo
```

---

## Notas técnicas

- **Reparto de tráfico canary**: sin un proveedor de tráfico (Ingress/Istio/SMI) el reparto se hace por número de pods. Con 5 réplicas, cada 20 % equivale a 1 pod. Para porcentajes exactos independientes del nº de pods hace falta un *traffic router*.
- **Por qué fallo sin afectar usuarios**: el pod v2-fallo no pasa la readiness probe, por lo que Kubernetes no lo añade a los endpoints del servicio. Argo además no avanza el rollout mientras el canary no esté disponible.
- Si `kubectl argo rollouts` no está instalado, los comandos `promote`, `abort`, `undo` y `get --watch` no funcionan; el resto (`apply`, `get pods`, `port-forward`) sí.
