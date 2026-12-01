# Informe: Despliegue progresivo con Argo Rollouts (Canary y Blue-Green)

**Autor:** [nombre]  
**Fecha:** [fecha]  
**Repositorio Git:** [enlace al repositorio]

---

## 1. Objetivo

Implementar un mecanismo de despliegue progresivo en Kubernetes con Argo Rollouts, aplicando las estrategias **Canary** y **Blue-Green** para liberar nuevas versiones de una aplicación sin afectar abruptamente a los usuarios, incluyendo promoción manual y rollback ante un fallo.

## 2. Entorno

| Elemento | Valor |
|---|---|
| Sistema operativo | Windows 11 Pro |
| Clúster | kind `argo-demo` (1 nodo) |
| Kubernetes | [versión de `kubectl version`] |
| Argo Rollouts | [versión de `kubectl argo rollouts version`] |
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

📸 **Captura 1.** `kubectl get nodes` y controlador de Argo Rollouts en `Running`.  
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

📸 **Captura 7.** Distribución de peticiones con `probar-trafico.ps1` (aprox. 80 % v1 / 20 % v2).  
![Captura 7](07-reparto-trafico-20.png)

### 5.4 Promoción manual y avance por escalones

📸 **Captura 8.** Tras `promote`: avance a 40 % con la pausa de 90 s.  
![Captura 8](08-promocion-40.png)

📸 **Captura 9.** Estado final `Healthy` con v2 al 100 %.  
![Captura 9](09-v2-100.png)

### 5.5 Fallo simulado y rollback (canary)

📸 **Captura 10.** Rollout en `Degraded` (`ProgressDeadlineExceeded`) y pod canary `0/1 Ready`.  
![Captura 10](10-fallo-degraded.png)

📸 **Captura 11.** Peticiones durante el fallo: el servicio estable sigue respondiendo v2.  
![Captura 11](11-trafico-durante-fallo.png)

📸 **Captura 12.** Tras `abort` + `undo`: rollout `Healthy` con `demo-app:v2` (última versión buena).  
![Captura 12](12-rollback-canary.png)

📸 **Captura 13.** Historial de revisiones y tráfico 100 % v2 tras el rollback.  
![Captura 13](13-historial-revisiones.png)

### 5.6 Blue-Green

📸 **Captura 14.** `demo-bluegreen` `Healthy` con v1 activa.  
![Captura 14](14-bluegreen-v1.png)

📸 **Captura 15.** Rollout `Paused` con ReplicaSet activo (v1) y preview (v2).  
![Captura 15](15-bluegreen-preview.png)

📸 **Captura 16.** Preview (v2, verde) y activa (v1, azul) validadas a la vez.  
![Captura 16](16-preview-vs-activa.png)

📸 **Captura 17.** Tras `promote`: activa = v2.  
![Captura 17](17-bluegreen-promovido.png)

📸 **Captura 18.** `undo` en blue-green: vuelve a v1 activa.  
![Captura 18](18-bluegreen-rollback.png)

## 6. Resultados y validación

- [ ] Canary avanza 20 → 40 → 60 → 80 → 100 % con las pausas configuradas.
- [ ] La promoción del escalón 20 % solo ocurre de forma manual.
- [ ] La versión defectuosa (`v2-fallo`) no recibe tráfico de usuarios y el rollout queda `Degraded`.
- [ ] El rollback restablece v2 (última versión buena) como versión activa, y v2-fallo deja de existir en el rollout.
- [ ] Blue-green: preview validada antes de promover; rollback instantáneo.

Completar con las observaciones reales de la ejecución.

## 7. Conclusiones

[Completar: ventajas del despliegue progresivo, limitaciones observadas (por ejemplo, reparto de tráfico por número de pods sin traffic router) y lecciones aprendidas.]
