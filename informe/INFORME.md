# Informe: Despliegue progresivo con Argo Rollouts (Canary y Blue-Green)

**Autor:** Jordy Aguilar  
**Fecha:** 1 de diciembre de 2026  
**Repositorio Git:** Repositorio local creado y con commits; pendiente de publicar en GitHub. El enlace se añadirá cuando se publique.

---

## 1. Objetivo

Implementar un mecanismo de despliegue progresivo en Kubernetes con Argo Rollouts, aplicando las estrategias **Canary** y **Blue-Green** para liberar nuevas versiones de una aplicación sin afectar abruptamente a los usuarios, incluyendo promoción manual y rollback ante un fallo.

## 2. Entorno

| Elemento | Valor |
|---|---|
| Sistema operativo | Windows 11 Pro |
| Clúster | kind `argo-demo` (1 nodo, `argo-demo-control-plane`) |
| Kubernetes | Servidor v1.37.0 (cliente kubectl v1.37.3) |
| Argo Rollouts | v1.10.2 (plugin `kubectl argo rollouts`; controlador instalado desde `install.yaml` de la última release) |
| Imágenes | `demo-app:v1` (azul), `demo-app:v2` (verde), `demo-app:v2-fallo` (rojo, fallo simulado) |

## 3. Cumplimiento de requisitos

| # | Requisito | Implementación | Evidencia |
|---|---|---|---|
| 1 | Recurso `Rollout` en lugar de `Deployment` | `k8s/canary/rollout.yaml`, `k8s/bluegreen/rollout.yaml` (`kind: Rollout`) | Captura 3 |
| 2 | Canary con incrementos de 20 % | `setWeight: 20 / 40 / 60 / 80` con 5 réplicas (1 pod = 20 %) | Capturas 5, 8 |
| 3 | Pausas entre etapas | `pause: {}` tras el 20 % y `pause: {duration: 90s}` tras 40, 60 y 80 % | Capturas 5, 8 |
| 4 | Duración de pausa para validar manualmente | Ventanas de 90 s; la pausa al 20 % no tiene límite y espera validación | Capturas 6, 7, 8 |
| 5 | Imágenes diferenciadas v1 y v2 | `demo-app:v1` (azul) y `demo-app:v2` (verde) | Capturas 4, 6 |
| 6 | Promoción manual | `pause: {}` + `kubectl argo rollouts promote` | Capturas 8, 9, 17 |
| 7 | Rollback | `abort` + `undo` (canary) y `undo` (blue-green) tras fallo simulado | Capturas 10 a 13, 18 |

## 4. Configuración relevante

**Canary** (`k8s/canary/rollout.yaml`):

```yaml
strategy:
  canary:
    canaryService: demo-canary-canary
    stableService: demo-canary-stable
    steps:
      - setWeight: 20
      - pause: {}              # promoción manual
      - setWeight: 40
      - pause: { duration: 90s }
      - setWeight: 60
      - pause: { duration: 90s }
      - setWeight: 80
      - pause: { duration: 90s }
```

**Blue-Green** (`k8s/bluegreen/rollout.yaml`):

```yaml
strategy:
  blueGreen:
    activeService: demo-bluegreen-active
    previewService: demo-bluegreen-preview
    autoPromotionEnabled: false
    scaleDownDelaySeconds: 300
```

## 5. Procedimiento y evidencias

### 5.1 Preparación del clúster

Se creó el clúster kind, se instaló el controlador de Argo Rollouts y se construyeron las tres imágenes.

📸 **Captura 1.** `kubectl get nodes` (nodo `Ready`) y controlador de Argo Rollouts en `Running`.  
![Captura 1](01-nodos-y-controlador.png)

📸 **Captura 2.** Imágenes `demo-app:v1`, `demo-app:v2` y `demo-app:v2-fallo` construidas.  
![Captura 2](02-imagenes-docker.png)

### 5.2 Canary: versión inicial v1

📸 **Captura 3.** `kubectl argo rollouts get rollout demo-canary` en `Healthy` con v1.  
![Captura 3](03-canary-v1-healthy.png)

📸 **Captura 4.** Aplicación en el navegador mostrando **v1** (azul).  
![Captura 4](04-app-v1.png)

### 5.3 Canary: despliegue de v2 al 20 %

📸 **Captura 5.** Rollout en `setWeight 20`, estado `Paused`, 1 pod v2 y 4 pods v1.  
![Captura 5](05-canary-20-paused.png)

📸 **Captura 6.** Validación manual de v2 a través del servicio canary (**v2** verde).  
![Captura 6](06-app-v2-canary.png)

📸 **Captura 7.** Distribución de peticiones con `probar-trafico.ps1 -Peticiones 40`: 35 respuestas v1 y 5 v2 (12,5 % frente al 20 % teórico; ver sección 7).  
![Captura 7](07-reparto-trafico-20.png)

### 5.4 Promoción manual y avance por escalones

📸 **Captura 8.** Tras `promote`: avance a 40 % (step 3/8) con la pausa de 90 s.  
![Captura 8](08-promocion-40.png)

📸 **Captura 9.** Estado final `Healthy` con v2 al 100 % (step 8/8).  
![Captura 9](09-v2-100.png)

### 5.5 Fallo simulado y rollback (canary)

📸 **Captura 10.** Rollout en `Degraded` (`ProgressDeadlineExceeded`) y pod canary `0/1 Ready`.  
![Captura 10](10-fallo-degraded.png)

📸 **Captura 11.** Peticiones durante el fallo: 20 de 20 respuestas v2, sin errores.  
![Captura 11](11-trafico-durante-fallo.png)

📸 **Captura 12.** Tras `abort` + `undo`: rollout `Healthy` con `demo-app:v2` (última versión buena) y el ReplicaSet defectuoso escalado a 0.  
![Captura 12](12-rollback-canary.png)

📸 **Captura 13.** Comandos de `abort` y `undo`, imagen `demo-app:v2` y tráfico posterior 20 de 20 v2.  
![Captura 13](13-historial-revisiones.png)

### 5.6 Blue-Green

📸 **Captura 14.** `demo-bluegreen` `Healthy` con v1 activa (3 pods).  
![Captura 14](14-bluegreen-v1.png)

📸 **Captura 15.** Rollout `Paused` con ReplicaSet activo (v1) y preview (v2), 3 pods cada uno.  
![Captura 15](15-bluegreen-preview.png)

📸 **Captura 16.** Activa (v1, azul) en `localhost:8083` antes de promover; la preview (v2, verde) se comprobó en `localhost:8082`.  
![Captura 16](16-preview-vs-activa.png)

📸 **Captura 17.** Tras `promote`: `demo-app:v2 (stable, active)` y v1 pasa a ventana de retención (`delay`).  
![Captura 17](17-bluegreen-promovido.png)

📸 **Captura 18.** Tras `undo` (dentro de la ventana de 300 s): `demo-app:v1 (stable, active)` y `localhost:8083` en azul.  
![Captura 18](18-bluegreen-rollback.png)

## 6. Resultados y validación

- [x] Canary avanza por escalones con las pausas configuradas. Se observó el escalón del 20 % (`Paused`, step 1/8), el del 40 % (step 3/8), el del 60 % (step 5/8) y la finalización en 100 % (`Healthy`, step 8/8).
- [x] La promoción del escalón 20 % solo ocurre de forma manual. El rollout permaneció en `Paused` hasta ejecutar `kubectl argo rollouts promote`.
- [x] La versión defectuosa (`v2-fallo`) no recibe tráfico de usuarios y el rollout queda `Degraded`. Durante el fallo, las 20 peticiones de prueba respondieron v2 y ninguna dio error. El pod defectuoso nunca estuvo `1/1`.
- [x] El rollback restablece v2 (última versión buena) como versión activa. Tras `abort` y `undo`, la imagen del rollout es `demo-app:v2`, el tráfico es 100 % v2 y el ReplicaSet `v2-fallo` queda en `ScaledDown`.
- [x] Blue-green: la preview (v2) se validó en paralelo con la activa (v1) antes de promover. Tras `promote`, v2 pasó a activa. Tras `undo`, v1 volvió a activa dentro de la ventana de 300 s.

## 7. Conclusiones

**Ventajas observadas.** Con `Rollout` el despliegue deja de ser un cambio de golpe. El canary expuso la nueva versión a una fracción de los pods, y la pausa al 20 % permitió validar v2 en `localhost:8081` antes de dar más tráfico. Blue-green permitió comprobar v2 completa en paralelo con v1 y cambiar de versión con una sola promoción, con vuelta atrás inmediata mientras la versión anterior seguía viva.

**Protección ante fallos.** La readiness probe evitó que el pod `v2-fallo` recibiera tráfico. El rollout se detuvo en `Degraded` sin que los usuarios vieran errores: todas las peticiones durante el fallo fueron a v2. El rollback con `abort` y `undo` devolvió el sistema a v2 sin intervención sobre los pods estables.

**Limitaciones.**
- Sin un *traffic router* (Ingress, Istio u otro), el canary reparte tráfico según el número de pods. Con 5 réplicas, cada 20 % equivale a 1 pod. En la prueba de 40 peticiones se obtuvo 35 v1 / 5 v2 (12,5 %), frente al 20 % teórico. Con una muestra tan pequeña es una variación estadística normal, pero los porcentajes exactos requieren un *traffic router*.
- `undo` vuelve a la revisión anterior en la especificación, que era v2. El historial no es lineal: tras el rollback las revisiones aparecen como 1, 3 y 4, porque `undo` crea una revisión nueva en lugar de reutilizar la anterior.
- El *port-forward* a un servicio queda ligado al pod que tenía al iniciarse. Tras una promoción blue-green hay que cerrarlo y volver a abrirlo para ver la versión nueva.

**Lecciones aprendidas.**
- Los CRD de Argo superan el límite de anotaciones de `kubectl apply` normal; hace falta `--server-side --force-conflicts`.
- La readiness probe es la pieza que hace segura la estrategia canary frente a errores de arranque o de respuesta. Sin ella, el pod defectuoso sí recibiría tráfico.
- Blue-green con `scaleDownDelaySeconds` da una ventana de rollback rápida; conviene elegir un valor que dé tiempo suficiente para verificar, como los 300 s usados aquí.
- Conviene verificar el resultado de cada comando (por ejemplo, `kubectl argo rollouts version`) antes de documentarlo, porque en Windows un comando sin salida puede pasar desapercibido.
