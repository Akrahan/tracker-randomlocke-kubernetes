# Hoja de ruta: Práctica 3 (Kubernetes y CI/CD)

Un paso por turno: Claude explica, yo escribo, Claude revisa y yo hago el commit (el historial debe mostrar el progreso). Entrega: 14 ene. 2027. Exposición y examen: 15 ene. 2027.

## Decisiones tomadas

- **Proyecto nuevo (30 dic.):** carpeta `Tracker_Randomlocke_P3`. Las prácticas 1 y 2 no se tocan.
- **Aplicación de partida:** la de la Práctica 2.
- **Repositorio (30 dic.):** `tracker-randomlocke-kubernetes`, público, a juego con el de la P2.
- **Entorno (30 dic.):** WSL (Ubuntu), como la P2: ya estaban `make` y k3d, y el Makefile y los scripts son de Bash. `kubectl` es el de Docker Desktop.
- **Helm 4 (30 dic.):** v4.3.3. Alternativa si el chart de monitorización diera problemas: Helm 3.22.
- **Nodos (30 dic.):** dev, 1 server; pro, 1 server + 2 agents. Tres nodos vacíos usan algo más de 1 GB.
- **Desarrollo en local (30 dic.):** Docker Compose, solo para programar y pasar los tests. Los entornos dev y pro son de Kubernetes.
- **Salud (30 dic.):** `/livez` para la liveness (no mira dependencias) y `/status` para la readiness.
- **Código de la web (30 dic.):** `main.py` se reparte en módulos (`config`, `basedatos`, `cache`, `carga_inicial`, `metricas` y `rutas/`), sin cambiar su comportamiento.
- **Lint (30 dic.):** Ruff 0.17.8, solo comprobación, sin formateador.
- **Tests en el pipeline (30 dic.):** con el mismo `compose.yaml` que en local, en lugar de `services:` de GitHub Actions, para no mantener dos configuraciones.
- **Orden (30 dic.):** GitHub tardó unas horas en asignar máquinas al repositorio nuevo, así que se adelantó la fase 2, que es local.
- **Namespaces (30 dic.):** `tracker` y `monitoring` en cada clúster.
- **Secretos (30 dic.):** `Secret` creado desde `.env.dev` / `.env.pro`, fuera de Git. En el 3.4 lo hará `make`.
- **PostgreSQL (30 dic.):** StatefulSet de 1 réplica con PVC y Service normal: con uno *headless*, el DNS devuelve unos segundos la IP del pod borrado.
- **Web (30 dic.):** Deployment con las tres probes; tablas y catálogos con un Job. Hasta tener el registro (1.6), la imagen `tracker-web:0.1.0` se carga con `k3d image import`.
- **MinIO (30 dic.):** imagen de Chainguard fijada por huella, con su propio Secret. Imagen del Job, `tracker-sprites:0.1.0`, cargada con `k3d image import`.
- **Ingress (30 dic.):** `app.dev.localhost`; `/sprites` a MinIO y el resto a la web.
- **Registro (30 dic.):** `ghcr.io`, que no necesita guardar un token.
- **Helm (30 dic.):** chart propio en `chart/`, que sustituye a los YAML de `k8s/` (siguen en el historial). Los Secrets y los namespaces, fuera del chart. Los Jobs son *hooks*.
- **pro (30 dic.):** 4 webs, Redis y PDB. Traefik y CoreDNS en los 3 nodos: con una sola copia, la caída de su nodo tiraba toda la web. PostgreSQL y MinIO, fijados al server. El HPA se queda en teoría.
- **Monitorización (30 dic.):** `kube-prometheus-stack` 96.14.0 recortado, en los dos entornos. Sin Alertmanager ni disco. Grafana, solo por `port-forward`.
- **Memoria del PC (30 dic.):** `.wslconfig` con `memory=8GB` y `autoMemoryReclaim=gradual`. Se enciende solo el entorno que se use; los dos, para las pruebas conjuntas y la demo.
- **Modo de trabajo:** hasta el 2.5, tutor. Desde el 2.6, Claude escribe y prueba por bloques y yo hago los commits; el estudio se hace al final, con las guías.

## Propuestas (se confirman en su paso)

| Tema | Propuesta | Por qué | Alternativas | Paso |
|---|---|---|---|---|
| Puertos del PC | dev 8080, pro 8081 | Dos clústeres no pueden abrir el mismo; los de la P2 eran 8100 y 8200 | 80 en uno solo | 0.4 |
| PostgreSQL y MinIO | `StatefulSet` de 1 réplica + PVC | Identidad y disco estables | `Deployment` + PVC | 2.3 |
| Redis | `Deployment` de 1 réplica, solo en pro, sin disco | Es una caché: si se pierde, la web lee de PostgreSQL | `StatefulSet` | 3.3 |
| Tablas y dibujos | `Job` | Tarea que termina, una vez, no una por réplica | `initContainer` en la web | 2.4 / 2.5 |
| Dibujos | Ingress `/sprites` → Service de MinIO | La ruta coincide con «bucket/clave»: no hay que reescribirla | Que los sirva la web | 2.5 |
| Ingress controller | Traefik, el que trae k3s | Ya está instalado | Ingress-NGINX | 2.6 |
| Manifiestos | Primero YAML a mano; después, chart propio de Helm | Entender lo que genera la plantilla antes de usarla | Kustomize; solo YAML | 3.1 |
| Monitorización | `kube-prometheus-stack` recortado | Lo recomienda el enunciado; trae Prometheus, Grafana y alertas | Montarla a mano, como en la P2 | 4.1 |
| Registro de imágenes | Docker Hub | Es el ejemplo del enunciado | GHCR (`ghcr.io`) | 1.6 |

**Fuera del alcance:** Terraform (el enunciado no lo pide), ArgoCD (se estudia para el examen; el deploy pedido es simulado) y logs centralizados (la P3 solo pide métricas, dashboard y alerta).

## Riesgos

| Riesgo | Qué haremos |
|---|---|
| **Memoria:** el PC tiene 16 GB y WSL ve unos 7 GB, para dos clústeres con monitorización | Medir en el 0.4 y tras cada fase. Si no cabe: ampliar WSL (`.wslconfig`), recortar la monitorización de dev o reducir nodos. Contenedores de la P2 parados |
| **Nombres `*.localhost`:** Windows y WSL tienen cada uno su fichero `hosts` | Añadir las líneas en los dos y probar con navegador y `curl` |
| **Dudas sobre el enunciado** | Preguntar al profesor o revisar las grabaciones de clase (paso 0.1) |

## Requisitos del enunciado y dónde se cumplen

| Requisito | Paso |
|---|---|
| Un clúster k3d para dev y otro para pro, los dos a la vez | 0.4, 3.3 |
| Namespaces propios, sin usar `default` | 2.1 |
| Web y base de datos en ambos; Redis solo en pro | 2.3, 2.4, 3.3 |
| MinIO para los estáticos | 2.5 |
| Secretos con `Secret` | 2.2 |
| Endpoint de salud y probes | 1.2, 2.4 |
| Tests de salud, base de datos y Redis; en local y en el pipeline | 1.4, 1.5, 5.1 |
| 2 réplicas en dev y 4 o más en pro | 2.4, 3.3 |
| Puerto del LoadBalancer expuesto, un Ingress por entorno y `/etc/hosts` | 0.4, 2.6, 3.3 |
| Métricas, dashboard y alerta | 1.3, 4.1 – 4.3 |
| Pipeline: lint, tests, build y push, deploy simulado | 1.5, 1.6, 3.4 |
| README, diagrama, Makefile, historial de commits | 5.1, 5.2 y durante toda la práctica |

## Pasos

### Fase 0 · Preparación (30 dic. – 1 ene.)

- [x] **0.1 Repositorio.** Copiar lo necesario de la P2, `.gitignore`, `git init`, repositorio público y primer commit. Copiar los PDF a `docs/referencia/`. Opcional: transcribir las dos grabaciones de la carpeta `Kubernetes`.
- [x] **0.2 Herramientas.** Docker Desktop, `kubectl`, k3d y Helm en WSL; versiones y memoria disponible.
- [x] **0.3 Teoría: qué es un clúster.** Estado deseado y ciclo de control; API server, etcd, scheduler, controller-manager, kubelet y kube-proxy. Qué pasa desde `kubectl apply` hasta que arranca el pod.
- [x] **0.4 Clúster de prueba.** Crear uno con k3d, exponer su puerto, medir la memoria y destruirlo. Los ejercicios de Service, PDB y vaciado de nodos se hacen con la aplicación real (2.7, 3.3 y 3.5).

### Fase 1 · Aplicación y pipeline (2 y 3 ene.)

- [x] **1.1 Aplicación en local.** Ponerla en marcha con sus dependencias para poder desarrollar.
- [x] **1.2 Salud.** Separar `/livez` y `/status`.
- [x] **1.3 Métricas.** `/metrics` con peticiones, errores y tiempos. Reparto de `main.py` en módulos.
- [x] **1.4 Tests.** Salud, conexión a la base de datos y uso de Redis, además de los 51 de la P2.
- [x] **1.5 Pipeline (1/2).** Teoría de GitHub Actions; lint y tests con PostgreSQL y Redis. Comprobar que falla si un test falla.
- [x] **1.6 Pipeline (2/2).** Build y push de la imagen, etiquetada con el commit y no solo con `latest`.

### Fase 2 · dev con YAML a mano (4 – 6 ene.)

- [x] **2.1 Clúster de dev y namespaces.** Contextos de `kubectl`, etiquetas y selectores.
- [x] **2.2 ConfigMap y Secret.** Qué protege un Secret y qué no.
- [x] **2.3 PostgreSQL.** StatefulSet, Service, PV, PVC y StorageClass. Borrar el pod y comprobar los datos.
- [x] **2.4 Web.** Job de la base de datos, Deployment con 2 réplicas, las tres probes, `requests` y `limits`, y Service.
- [x] **2.5 MinIO.** StatefulSet, Service y Job de los dibujos.
- [x] **2.6 Ingress.** `app.dev.localhost`, `/etc/hosts` y el camino completo de una petición.
- [ ] **2.7 Romper cosas a propósito.** `ImagePullBackOff`, `CrashLoopBackOff`, `Pending`, `OOMKilled`, selector equivocado y readiness fallida: síntoma, comando y causa.

### Fase 3 · Helm y pro (7 y 8 ene.)

- [x] **3.1 Chart propio.** Pasar los manifiestos a plantillas con `values-dev.yaml`; comparar el resultado con el YAML a mano.
- [x] **3.2 Actualizar y volver atrás.** RollingUpdate, `maxSurge`, `maxUnavailable`, `helm upgrade` y `rollback` sin cortes.
- [x] **3.3 Clúster de pro.** `values-pro.yaml`: 4 réplicas, Redis, reparto entre nodos y PDB. dev y pro a la vez.
- [ ] **3.4 Makefile y deploy simulado.** Un comando por operación; el pipeline imprime las instrucciones con la etiqueta de la imagen.
- [x] **3.5 Alta disponibilidad.** Caída de un pod, de un nodo y de Redis con peticiones en marcha. HPA: teoría y, si da tiempo, práctica.

### Fase 4 · Monitorización (9 y 10 ene.)

- [x] **4.1 Prometheus y Grafana con Helm.** Operator y CRD; recortar lo que no haga falta.
- [x] **4.2 Métricas de la app y dashboard.** `ServiceMonitor`; CPU, memoria, peticiones y errores, con el dashboard guardado como código.
- [x] **4.3 Alerta.** Réplicas listas por debajo de lo esperado. Provocarla y ver cómo se resuelve.

### Fase 5 · Entrega y defensa (11 – 14 ene.)

- [ ] **5.1 Pruebas completas.** Tests contra los dos entornos con un comando, guardando las salidas.
- [ ] **5.2 README y diagrama.** Probarlo desde cero, siguiendo solo sus pasos.
- [ ] **5.3 Repaso de teoría.** Lo que no aparece en la práctica: DaemonSet, CronJob, VPA, RBAC, NetworkPolicy, GKE/EKS/AKS, Rancher, kubeadm, GitOps, ArgoCD y FluxCD.
- [ ] **5.4 Demo, guía de defensa y simulacro de examen.**
- [ ] **5.5 Entrega.** Revisar que no haya secretos, comprimir y subir al campus.

## Hábitos de trabajo

- **Predecir antes de ejecutar:** antes de cada `apply`, `upgrade` o borrado, digo qué espero que pase y después lo comparo. En la defensa de la P2 lo pedían con `terraform plan`.
- **Commits pequeños:** uno por recurso o cambio coherente.
- **Comprobar el contexto:** antes de cambiar nada, `kubectl config current-context`.

## Mapa de límites para la exposición

Se completa en cada fase.

| Qué se limita o separa | Dónde (fichero → buscar) | Cómo se demuestra |
|---|---|---|
| Entradas al clúster, solo desde el propio PC | `clusters/dev.yaml` → `hostIP` y `127.0.0.1:8080` | `docker ps`: los dos puertos salen en `127.0.0.1` |
| Aplicación y monitorización, separadas | `k8s/namespaces.yaml` | `kubectl get namespaces`; nada en `default` |
| Contraseñas, fuera del repositorio | `.gitignore` → `.env.*`; solo se sube `.env.dev.example` | `kubectl describe secret`: se ve el tamaño, no el valor |
| Memoria de PostgreSQL | `chart/templates/postgres.yaml` → `limits` | `kubectl describe pod db-0` |
| PostgreSQL, solo accesible dentro del clúster | `chart/templates/postgres.yaml` → Service sin puerto publicado | `kubectl get svc`: tipo `ClusterIP`, sin IP externa |
| Memoria de la web, y sin permisos de administrador | `chart/templates/web.yaml` → `limits` y `securityContext` | `kubectl describe deploy web`; `kubectl exec deploy/web -- id` |
| Tráfico solo a webs listas | `chart/templates/web.yaml` → `readinessProbe` | Parar PostgreSQL: `0/1`, sin reinicios |
| Memoria de MinIO | `chart/templates/minio.yaml` → `limits` | `kubectl top pod minio-0` |
| Dibujos de solo lectura sin contraseña | `scripts/sprites/subir_sprites.py` → `POLITICA` | Listar o borrar sin credenciales: `403` |
| Solo entra lo que tiene regla | `chart/templates/ingress.yaml` → `host` y `path` | `localhost:8080` y `/minio/...`: `404` |
| Webs retiradas a la vez en un mantenimiento | `chart/templates/pdb.yaml` → `maxUnavailable` | `kubectl drain` de un agent: espera a la sustituta |
| Tiempo hasta dar un nodo por perdido y sustituir sus webs | `clusters/pro.yaml` → `grace-period`; `web.yaml` → `tolerationSeconds` | `docker kill k3d-pro-agent-0`: en 1 minuto, 4 webs otra vez |
| Redis, solo en pro | `chart/values-pro.yaml` → `redis.enabled` | `kubectl get pods` en los dos entornos |
| Memoria de Prometheus y Grafana | `monitoring/values.yaml` → `limits` | `kubectl -n monitoring top pod` |
| Grafana, solo desde el propio PC y con contraseña | `monitoring/values.yaml` → `existingSecret`; sin Ingress | Sin contraseña: `401` |
