# Diario de desarrollo: Práctica 3

### [Subpaso 0.1.1: ficheros de partida]
- **Fecha:** 30 dic. 2026
- **Archivos:** `app/`, `tests/`, `scripts/sprites/`, `.gitattributes`, `.editorconfig`
- **Comandos:** `cp -r` desde la carpeta de la Práctica 2
- **Justificación:** se parte de la misma aplicación. `terraform/`, el Makefile y los scripts de infraestructura no se copian: Kubernetes ocupa su lugar.
- **Pruebas:** `diff -r` entre las dos carpetas, sin diferencias.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); copia de los ficheros a petición del usuario.
- **Commit:** irá en el primero del repositorio (0.1.3)

### [Subpaso 0.1.2: qué no se publica]
- **Fecha:** 30 dic. 2026
- **Archivos:** `.gitignore`
- **Comandos:** `git check-ignore` con nombres de prueba
- **Justificación:** el `.gitignore` de la Práctica 2 nombraba cada fichero (`.env.dev`, `.env.prod`), así que `.env.pro` se habría subido. Ahora se ignora todo `.env.*` salvo las plantillas `.example`, y también los kubeconfig, que dan acceso a los clústeres.
- **Pruebas:** `.env.dev`, `.env.pro`, un kubeconfig y el material de referencia quedan ignorados; `.env.pro.example` no.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escritura del `.gitignore` a petición del usuario.
- **Commit:** irá en el primero del repositorio (0.1.3)

### [Paso 0.1: repositorio]
- **Fecha:** 30 dic. 2026
- **Archivos:** todos los de partida
- **Comandos:** `git init`, `git branch -m main`, `git add`, `git commit`, `git remote add origin`, `git push -u origin main`
- **Justificación:** repositorio público propio para que el historial muestre solo el progreso de esta práctica. `git init` creó la rama `master` (el nombre por defecto de Git); se renombró a `main` antes del primer commit, porque el pipeline se activará con los cambios en `main`.
- **Pruebas:** el repositorio es público y su rama por defecto es `main`; no se han subido secretos ni material de referencia.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); commits y subida a petición del usuario.
- **Commit:** `docs: add Kubernetes roadmap and development diary`

### [Subpaso 0.2.2: kubectl]
- **Fecha:** 30 dic. 2026
- **Archivos:** ninguno
- **Comandos:** `kubectl version --client`, `kubectl config get-contexts`, `kubectl --context k3d-mi-cluster get nodes`
- **Justificación:** se usa el `kubectl` que aporta Docker Desktop dentro de WSL; no hace falta instalar otro.
- **Pruebas:** cliente v1.36.1 contra un clúster v1.35.5 (una versión menor de diferencia, admitida): el nodo del clúster de clase `mi-cluster` responde y está `Ready`.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); comprobación.
- **Commit:** irá en el del paso 0.2

### [Subpaso 0.2.1: Docker y memoria]
- **Fecha:** 30 dic. 2026
- **Archivos:** ninguno
- **Comandos:** `docker ps -a`, `docker stats --no-stream`, `free -h`, `docker stop` de los contenedores de las prácticas 1 y 2
- **Justificación:** los contenedores antiguos (`unless-stopped`) arrancaban con Docker y ocupaban unos 2,3 GB de los 7,6 de WSL, además del puerto 8080 previsto para dev. Se paran sin borrarlos: sus datos siguen en los volúmenes.
- **Pruebas:** solo quedan en marcha los dos contenedores de `mi-cluster`; WSL usa 1,6 GB y tiene 5,8 disponibles. No hace falta ampliar su memoria por ahora.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); medición y explicación.
- **Commit:** irá en el del paso 0.2

### [Paso 0.2: herramientas]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/`
- **Comandos:** script oficial `get-helm-4` con `--version v4.3.3`; `helm version`, `helm list -A`
- **Justificación:** todo se ejecuta en WSL, como en la Práctica 2. Helm 4 por ser la versión principal actual en un proyecto que empieza de cero; versión fijada para que la instalación sea reproducible.
- **Pruebas:** Docker, `kubectl` v1.36.1, k3d v5.9.0, Helm v4.3.3 y `make` responden en Ubuntu; Helm lee las dos *releases* que k3s instala de serie (`traefik` y `traefik-crd`).
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); guía de instalación y comprobación.
- **Commit:** `docs: record tooling setup and first Kubernetes concepts`

### [Subpaso 0.3.1: ciclo de control y componentes]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/conceptos-para-estudiar.md`
- **Comandos:** `kubectl get pods -w`, `kubectl delete pod`, `kubectl get events`
- **Justificación:** entender quién repone un pod antes de desplegar la aplicación: la alta disponibilidad de la web dependerá de esto.
- **Pruebas:** en `mi-cluster`, al borrar un pod de Nginx el kubelet lo paró (`Killing`) y, un segundo después, `replicaset-controller` creó otro (`SuccessfulCreate`) con nombre e IP nuevos y `RESTARTS` a 0. Los otros dos no cambiaron.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); explicación y lectura de los eventos.
- **Commit:** irá en el del paso 0.3

### [Subpaso 0.3.2: de kubectl apply al pod]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/conceptos-para-estudiar.md`
- **Comandos:** `kubectl run` (dos pods que fallan a propósito), `kubectl get pods -o wide`, `kubectl describe pod`, `kubectl delete pod`
- **Justificación:** saber en qué componente se detiene un pod a partir de su síntoma, antes de desplegar la aplicación.
- **Pruebas:** `sin-nodo` (pide 100 GiB) quedó en `Pending`, sin nodo ni IP, con `FailedScheduling` / `Insufficient memory` del scheduler. `sin-imagen` (etiqueta inexistente) sí tuvo nodo e IP, y pasó de `ErrImagePull` a `ImagePullBackOff`. Borrados los dos.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); diseño del experimento e interpretación.
- **Commit:** irá en el del paso 0.3

### [Paso 0.3: qué es un clúster]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/`
- **Comandos:** los de los subpasos 0.3.1 y 0.3.2
- **Justificación:** base teórica de la práctica y del examen: ciclo de control, componentes, recorrido de un pod y efecto de cada fallo.
- **Pruebas:** las de los subpasos.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); explicación y documentación.
- **Commit:** `docs: explain control loop and pod lifecycle with experiments`

### [Subpaso 0.4.1: clúster de tres nodos]
- **Fecha:** 30 dic. 2026
- **Archivos:** ninguno (clúster de ensayo, se destruye en el 0.4.4)
- **Comandos:** `k3d cluster stop mi-cluster`, `k3d cluster create ensayo --servers 1 --agents 2 -p "127.0.0.1:8080:80@loadbalancer"`, `kubectl get nodes`, `curl -i http://localhost:8080`
- **Justificación:** ensayo de lo que se montará en dev y pro: varios nodos y una sola entrada publicada en el `serverlb`, solo desde el propio PC.
- **Pruebas:** 1 nodo `control-plane` y 2 agentes en `Ready`; solo el `serverlb` publica puertos; sin nada desplegado, `curl` recibe `404 page not found` de Traefik. Detectado: el puerto de la API se publica en `0.0.0.0`; en dev y pro se limitará a `127.0.0.1` con `--api-port`.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); explicación y revisión de las salidas.
- **Commit:** irá en el del paso 0.4

### [Paso 0.4: clúster de prueba]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/`
- **Comandos:** `docker stats --no-stream`, `k3d cluster delete ensayo`, `k3d cluster list`
- **Justificación:** el ensayo se acorta: Service, PDB y vaciado de nodos se practicarán con la aplicación real (2.7, 3.3 y 3.5). Se conserva la medida de memoria, necesaria para decidir los nodos: 1 en dev y 3 en pro.
- **Pruebas:** sin aplicación, el clúster de 3 nodos usaba unos 1,06 GB (616 MB el server, 237 y 194 MB los agents, 10 MB el `serverlb`). Tras borrarlo quedan 6,6 GB disponibles en WSL. No se ha medido con la aplicación ni con la monitorización.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); medida, borrado del clúster (a petición mía) y documentación.
- **Commit:** `docs: close cluster rehearsal with memory figures and phase summary`

### [Subpaso 1.1.1: PostgreSQL y Redis en local]
- **Fecha:** 30 dic. 2026
- **Archivos:** `compose.yaml`, `.env.example` (y `.env`, fuera de Git)
- **Comandos:** `openssl rand -hex 16`, `docker compose config --quiet`, `docker compose up -d`, `docker compose ps`
- **Justificación:** dependencias de la web para programar sin instalar nada. Sin puertos publicados, porque solo las usará la web por la red interna; contraseñas fuera de Git y obligatorias (`:?`).
- **Pruebas:** `db` en estado `healthy` y consulta `select 1` correcta con contraseña por la red; Redis rechaza la conexión sin contraseña (`NOAUTH`) y responde `PONG` con ella.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); código explicado, revisión y comprobaciones.
- **Commit:** irá en el del paso 1.1

### [Subpaso 1.1.2: web en local]
- **Fecha:** 30 dic. 2026
- **Archivos:** `compose.yaml`
- **Comandos:** `docker compose up -d --build`, `curl -i http://localhost:8000/status`
- **Justificación:** el código se monta en el contenedor y Uvicorn se recarga al guardar, para no reconstruir la imagen en cada cambio. Solo la web publica puerto, y solo en `127.0.0.1`.
- **Pruebas:** `/status` responde 200 con `db` y `cache` en `ok`; la portada carga (200) y `/species?q=pika` devuelve `Pikachu`, leído de la base de datos.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); código explicado, revisión y comprobaciones.
- **Commit:** irá en el del paso 1.1

### [Subpaso 1.1.3: tests en local]
- **Fecha:** 30 dic. 2026
- **Archivos:** `compose.yaml`
- **Comandos:** `docker compose run --rm tests`
- **Justificación:** los tests van en un contenedor aparte, para que `pytest` no acabe en la imagen de la web. `BASE_URL` permitirá usarlos también contra dev y pro.
- **Pruebas:** 51 tests superados.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); código explicado y comprobación.
- **Commit:** irá en el del paso 1.1

### [Paso 1.1: aplicación en local]
- **Fecha:** 30 dic. 2026
- **Archivos:** `compose.yaml`, `.env.example`, `docs/`
- **Comandos:** los de los subpasos 1.1.1 a 1.1.3
- **Justificación:** entorno para programar salud, métricas y tests antes de desplegar en Kubernetes. Compose es solo para desarrollo.
- **Pruebas:** las de los subpasos.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); explicación, revisión y documentación.
- **Commit:** `feat: add local development environment with Docker Compose`

### [Paso 1.2: endpoints de salud]
- **Fecha:** 30 dic. 2026
- **Archivos:** `app/main.py`, `docs/`
- **Comandos:** `docker compose stop db`, `curl -i http://localhost:8000/livez`, `curl -i http://localhost:8000/status`, `docker compose start db`
- **Justificación:** separar «vivo» de «listo»: una caída de PostgreSQL debe sacar a la web del reparto, no reiniciarla. `/livez` es `async` para no depender de los hilos que pueden estar esperando a la base de datos.
- **Pruebas:** con PostgreSQL parado, `/livez` responde 200 y `/status`, 503. Al volver a arrancarlo, `/status` recupera el 200 sin reiniciar la web.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); explicación, código propuesto y revisión.
- **Commit:** `feat: add liveness endpoint independent from the database`

### [Paso 1.3: métricas y reparto del código]
- **Fecha:** 30 dic. 2026
- **Archivos:** `app/main.py`, `app/config.py`, `app/basedatos.py`, `app/cache.py`, `app/carga_inicial.py`, `app/metricas.py`, `app/rutas/`, `app/preparar_db.py`, `app/requirements.txt`
- **Comandos:** `docker compose up -d --build web`, `docker compose run --rm tests`, `curl -s http://localhost:8000/metrics`
- **Justificación:** `/metrics` dará los datos del dashboard y la alerta. `main.py` pasa de unas 1.500 líneas a 54: configuración, salud, caché y métricas quedan en ficheros propios, que son los que se relacionan con Kubernetes.
- **Pruebas:** 51 tests superados. Versión anterior y nueva en paralelo: mismas respuestas en los tests y en 82 direcciones más, misma documentación de la API (26 rutas) y mismas etiquetas de métricas. También iguales sin caché, con Redis caído y con PostgreSQL caído. `preparar_db.py` funciona.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el reparto en módulos y `metricas.py` a petición mía, y lo comparó con la versión anterior.
- **Commit:** `refactor: split web app into modules and add Prometheus metrics`

### [Paso 1.4: tests de salud, base de datos y Redis]
- **Fecha:** 30 dic. 2026
- **Archivos:** `tests/test_servicios.py`
- **Comandos:** `docker compose run --rm tests`
- **Justificación:** comprobar los servicios de los que depende la web, en local, en el pipeline y contra dev y pro. `CON_REDIS` indica si el entorno lleva caché: si en pro faltara Redis por error, el test falla en vez de saltarse.
- **Pruebas:** 55 tests superados (51 de la API y 4 nuevos). Contra una web sin Redis: con `CON_REDIS=false`, 3 superados y 1 omitido; esperando Redis, fallan 2, como debe ser.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los tests a petición mía y los probó con y sin Redis.
- **Commit:** `test: cover health, database and Redis cache`

### [Subpaso 1.5.1: lint]
- **Fecha:** 30 dic. 2026
- **Archivos:** `ruff.toml`, `compose.yaml`, `app/carga_inicial.py`, `app/rutas/importacion.py`
- **Comandos:** `docker compose run --rm lint`, `docker compose run --rm tests`
- **Justificación:** detectar descuidos sin arrancar la web, con el mismo comando en local y en el pipeline. Versión de Ruff fijada para que el resultado no cambie solo.
- **Pruebas:** el lint encontró 2 avisos (orden de un `import` y una variable sin usar). Corregidos: `All checks passed!` y 55 tests superados.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); configuró Ruff y corrigió los avisos a petición mía.
- **Commit:** `chore: add Ruff linter and fix its findings`

### [Paso 2.1: clúster de dev y namespaces]
- **Fecha:** 30 dic. 2026
- **Archivos:** `clusters/dev.yaml`, `k8s/namespaces.yaml`
- **Comandos:** `k3d cluster create --config clusters/dev.yaml`, `kubectl --context k3d-dev apply -f k8s/namespaces.yaml`, `kubectl --context k3d-dev get nodes,namespaces`
- **Justificación:** clúster descrito en un fichero, con versión de Kubernetes fijada, para que sea reproducible. Un nodo en dev por memoria. API y entrada web solo en `127.0.0.1`.
- **Pruebas:** nodo `Ready` (v1.35.5); `tracker` y `monitoring` en `Active`; `http://localhost:8080` responde el 404 de Traefik, como corresponde sin ningún Ingress. Los dos puertos publicados solo en `127.0.0.1`.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los ficheros y creó el clúster a petición mía.
- **Commit:** `feat: add dev cluster definition and namespaces`

### [Paso 2.2: ConfigMap y Secret]
- **Fecha:** 30 dic. 2026
- **Archivos:** `k8s/configmap.yaml`, `.env.dev.example` (y `.env.dev`, fuera de Git)
- **Comandos:** `kubectl --context k3d-dev apply -f k8s/configmap.yaml`, `kubectl --context k3d-dev -n tracker create secret generic credenciales-db --from-env-file=.env.dev`, `kubectl describe`
- **Justificación:** la configuración va fuera de la imagen, para usar la misma en dev y en pro. Lo visible, en un ConfigMap; las credenciales, en un Secret que no pasa por Git.
- **Pruebas:** los dos recursos existen en `tracker`. `describe` muestra los valores del ConfigMap y solo el tamaño de los del Secret. Git ignora `.env.dev`.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los ficheros y los aplicó a petición mía, sin mostrar la contraseña.
- **Commit:** `feat: add web ConfigMap and database Secret template`

### [Paso 2.3: PostgreSQL con almacenamiento persistente]
- **Fecha:** 30 dic. 2026
- **Archivos:** `k8s/postgres.yaml`
- **Comandos:** `kubectl --context k3d-dev apply -f k8s/postgres.yaml`, `kubectl -n tracker rollout status sts/db`, `kubectl -n tracker delete pod db-0`
- **Justificación:** StatefulSet para que el pod conserve nombre y disco. Una réplica, porque no hay replicación de datos: es un punto único de fallo asumido. Solo accesible dentro del clúster.
- **Pruebas:** `db-0` listo y PVC `datos-db-0` en `Bound`. Se guardó un dato en una tabla de prueba y se borró el pod: volvió con el mismo nombre, otra IP (10.42.0.18 → 10.42.0.19) y el dato intacto. Tabla de prueba eliminada.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el manifiesto, lo desplegó y lo probó a petición mía.
- **Commit:** `feat: add PostgreSQL StatefulSet with persistent storage`

### [Paso 2.4: web en dev]
- **Fecha:** 30 dic. 2026
- **Archivos:** `k8s/job-db.yaml`, `k8s/web.yaml`, `docs/guia-kubernetes.md`
- **Comandos:** `docker build -t tracker-web:0.1.0 app`, `k3d image import tracker-web:0.1.0 -c dev`, `kubectl apply -f k8s/job-db.yaml`, `kubectl wait --for=condition=complete job/preparar-db`, `kubectl apply -f k8s/web.yaml`, `kubectl rollout status deploy/web`
- **Justificación:** 2 réplicas, como pide el enunciado para dev. La base de datos la prepara un Job una sola vez. `/livez` decide los reinicios y `/status`, el tráfico.
- **Pruebas:** Job completado en 5 s. Desde un pod temporal del clúster: 54 tests superados y 1 omitido (Redis, que dev no lleva); 20 peticiones repartidas 10 y 10. Al borrar una web, 20 de 20 peticiones respondidas y pod repuesto. Sin PostgreSQL, las dos webs en `0/1` a los 16 s, con 0 reinicios, y recuperadas 4 s después de que volviera. Con el selector del Service cambiado, pods sanos y conexión rechazada.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los manifiestos y la guía de estudio, desplegó y probó, a petición mía.
- **Commit:** `feat: deploy web with two replicas, health probes and database job`

### [Paso 2.5: MinIO y dibujos]
- **Fecha:** 30 dic. 2026
- **Archivos:** `k8s/minio.yaml`, `k8s/job-sprites.yaml`, `.env.dev.example`
- **Comandos:** `docker build -t tracker-sprites:0.1.0 scripts/sprites`, `k3d image import tracker-sprites:0.1.0 -c dev`, `kubectl create secret generic credenciales-minio --from-env-file=<(grep ^MINIO_ .env.dev)`, `kubectl apply -f k8s/minio.yaml`, `kubectl apply -f k8s/job-sprites.yaml`
- **Justificación:** los ficheros estáticos van a un almacén de objetos, como pide el enunciado, y no a la imagen de la web. Secret propio, que la web no recibe.
- **Pruebas:** 2050 dibujos subidos en 93 s, sin errores. Sin contraseña: leer `200`, inexistente `404`, listar y borrar `403`. Se borró `minio-0` y, con el pod nuevo, los resultados fueron los mismos. Memoria: 204 MiB tras la subida, con un máximo de 512.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los manifiestos, desplegó y probó, a petición mía.
- **Commit:** `feat: add MinIO object storage with sprite upload job`

### [Paso 2.6: Ingress de dev]
- **Fecha:** 30 dic. 2026
- **Archivos:** `k8s/ingress.yaml`
- **Comandos:** `kubectl --context k3d-dev apply -f k8s/ingress.yaml`, `kubectl -n tracker get ingress`
- **Justificación:** una sola entrada por entorno, como pide el enunciado. La web y los dibujos comparten dominio y cada ruta va a su Service.
- **Pruebas:** web, salud y dibujos, `200`; `localhost:8080` sin dominio, `404`; listar el bucket, `403`. Tests desde fuera del clúster: 54 superados y 1 omitido (Redis). En el navegador, una partida de prueba con dos capturas mostró sus dibujos; después se borró.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el manifiesto, lo aplicó y lo probó, a petición mía.
- **Commit:** `feat: expose web and sprites through Traefik ingress`

### [Pasos 3.1 y 3.2: chart de Helm, actualizar y volver atrás]
- **Fecha:** 30 dic. 2026
- **Archivos:** `chart/` (nuevo); se retiran los YAML de `k8s/`, salvo `namespaces.yaml`
- **Comandos:** `helm lint chart -f chart/values-dev.yaml`, `helm template ... | kubectl diff -f -`, `helm upgrade --install tracker chart -n tracker -f chart/values-dev.yaml --wait`, `helm rollback tracker 2 --wait`, `helm uninstall tracker`
- **Justificación:** una sola plantilla para dev y pro, con las diferencias en ficheros de valores. Actualización sin quitar ninguna web hasta que la nueva esté lista.
- **Pruebas:** el chart genera lo mismo que los YAML, salvo las mejoras añadidas (estrategia, `preStop` y resumen del ConfigMap). Con peticiones continuas: actualizar, 2762 respondidas; imagen inexistente, 1449 y 1655; `rollback`, 226. Ningún fallo. Tras desinstalar y reinstalar, los datos y los dibujos seguían.
- **Tropiezo:** los recursos creados antes con `kubectl` daban conflictos de propiedad con Helm 4. Se resolvió desinstalando y volviendo a instalar solo con Helm; los PVC se conservaron.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el chart, lo desplegó y lo probó, a petición mía.
- **Commit:** `feat: add Helm chart with dev values` y `refactor: replace raw manifests with the Helm chart`

### [Pasos 3.3 y 3.5: entorno pro y alta disponibilidad]
- **Fecha:** 30 dic. 2026
- **Archivos:** `clusters/pro.yaml`, `chart/values-pro.yaml`, `chart/templates/redis.yaml`, `chart/templates/pdb.yaml`, `chart/templates/web.yaml`, `chart/templates/ingress.yaml`, `k8s/traefik-pro.yaml`, `.env.pro.example`
- **Comandos:** `k3d cluster create -c clusters/pro.yaml`, `kubectl apply -f k8s/traefik-pro.yaml`, `kubectl -n kube-system scale deploy coredns --replicas=3`, `helm upgrade --install tracker chart -n tracker -f chart/values-pro.yaml --wait`, `kubectl drain k3d-pro-agent-0`, `docker kill k3d-pro-agent-0`
- **Justificación:** mismo chart que dev, con 4 webs repartidas en 3 nodos y Redis. La entrada y el DNS también se replican, porque sin ellos las réplicas de la web no sirven.
- **Pruebas:** dev y pro a la vez, 54 y 55 tests superados (en dev se omite el de Redis). 40 peticiones, 10 a cada web. Sin Redis: `degraded`, 2573 peticiones sin fallos. `drain`: 1567 sin fallos, con el PDB haciendo esperar. Nodo apagado de golpe: 24 fallos de 6368 y 4 webs otra vez a los 59 s.
- **Tropiezo:** en el primer apagón cayó todo, porque Traefik y CoreDNS tenían una sola copia y estaban en ese nodo.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los ficheros, desplegó, provocó los fallos y corrigió la configuración, a petición mía.
- **Commit:** `feat: add pro cluster with three nodes`, `feat: add pro values with Redis, four replicas and disruption budget` y `feat: run Traefik on every pro node to survive node failures`

### [Pasos 4.1 a 4.3: monitorización, panel y alertas]
- **Fecha:** 30 dic. 2026
- **Archivos:** `monitoring/values.yaml`, `chart/templates/monitorizacion.yaml`, `chart/dashboards/tracker.json`, `chart/templates/web.yaml` (nombre del puerto y etiqueta del Service)
- **Comandos:** `helm repo add prometheus-community https://prometheus-community.github.io/helm-charts`, `helm upgrade --install monitoring prometheus-community/kube-prometheus-stack --version 96.14.0 -n monitoring -f monitoring/values.yaml --wait`
- **Justificación:** el chart que recomienda el enunciado, recortado por la memoria del PC. El panel y las alertas son código y se despliegan con la aplicación.
- **Pruebas:** las 10 gráficas del panel devuelven datos en dev y en pro; todos los objetivos, en `up`. Al apagar PostgreSQL en dev, `WebCaida` en `firing` a los 85 s y `FaltanReplicas` a los 127; al volver, ninguna en menos de 48 s. Grafana sin contraseña, `401`.
- **Tropiezo:** con 384 MiB, Grafana se reiniciaba sin parar y cargaba todo el equipo. Se subió a 768 MiB y se quitaron los complementos de serie.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió los valores, el panel y las alertas, los desplegó y los probó, a petición mía.
- **Commit:** `feat: add Prometheus and Grafana with trimmed values`, `feat: add application dashboard and replica alerts` y `docs: document monitoring and memory limits`

### [Paso 1.5: pipeline con lint y tests, en verde]
- **Fecha:** 30 dic. 2026
- **Archivos:** `.github/workflows/ci.yaml`
- **Comandos:** `git push`; localmente, `docker compose run --rm tests`
- **Justificación:** cada `push` pasa el lint y, si va bien, los tests con PostgreSQL y Redis. Un fallo corta el resto.
- **Pruebas:** nueve ejecuciones en verde en GitHub. Con un test que no se cumple, el comando termina con un código distinto de 0, que es lo que hace fallar el paso.
- **Tropiezo:** las ejecuciones estuvieron horas en cola y arrancaron solas; no se conoce la causa.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el workflow y revisó los resultados, a petición mía.
- **Commit:** ya incluido en los anteriores.

### [Paso 1.6: publicar las imágenes y deploy simulado]
- **Fecha:** 30 dic. 2026
- **Archivos:** `.github/workflows/ci.yaml`
- **Comandos:** `git push` (lanza el workflow)
- **Justificación:** cada versión de `main` que pasa los tests se publica en `ghcr.io` con la etiqueta de su commit. El deploy muestra las instrucciones, porque GitHub no puede entrar en los clústeres del PC.
- **Pruebas:** el paso de publicación funciona en local contra un registro temporal. En GitHub, `lint`, `tests`, `build` y `deploy` en verde, y las dos imágenes publicadas con las etiquetas `8713fd6` y `latest`.
- **Tropiezo:** la primera subida terminó en `denied` con todas las capas ya subidas. Es un comportamiento descrito por otros usuarios al estrenar una imagen, que GitHub no documenta. Se añadió un segundo intento.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escribió el workflow y buscó la causa del fallo, a petición mía.
- **Commit:** `ci: retry the image push when the registry rejects a new package`
