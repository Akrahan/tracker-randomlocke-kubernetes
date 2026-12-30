# Guía de estudio: Kubernetes explicado con mi proyecto

Cuenta de principio a fin lo que hay montado, por qué, y qué hace cada línea. Para repasar un concepto suelto está `conceptos-para-estudiar.md`; esta guía es para entender cómo encaja todo.

**Cómo estudiarla:** lee un apartado, abre el fichero que nombra y ejecuta los comandos. Llega hasta la fase 4 (dev y pro a la vez, con monitorización).

1. [La idea en un minuto](#1-la-idea-en-un-minuto)
2. [Qué problema resuelve Kubernetes](#2-qué-problema-resuelve-kubernetes)
3. [Quién hace cada cosa dentro del clúster](#3-quién-hace-cada-cosa-dentro-del-clúster)
4. [Mapa de lo que hay montado](#4-mapa-de-lo-que-hay-montado)
5. [Cómo se lee un fichero de Kubernetes](#5-cómo-se-lee-un-fichero-de-kubernetes)
6. [El código, fichero a fichero](#6-el-código-fichero-a-fichero)
7. [La aplicación: qué partes usa Kubernetes](#7-la-aplicación-qué-partes-usa-kubernetes)
8. [El viaje de una petición](#8-el-viaje-de-una-petición)
9. [Qué pasa cuando algo falla](#9-qué-pasa-cuando-algo-falla)
10. [Cómo investigar un problema](#10-cómo-investigar-un-problema)
11. [Confusiones frecuentes](#11-confusiones-frecuentes)
12. [Comandos para practicar](#12-comandos-para-practicar)
13. [Preguntas para comprobar que lo entiendo](#13-preguntas-para-comprobar-que-lo-entiendo)

---

## 1. La idea en un minuto

A Kubernetes no se le dan órdenes («arranca esto»). Se le describe **cómo debe estar todo** («quiero 2 webs») y él trabaja sin parar para que la realidad coincida.

> **Estado deseado** (lo que escribo) → **comparar** → **estado real** (lo que hay) → **corregir la diferencia** → volver a comparar

Si pido 2 webs y borro una, hay 1. La diferencia es 1, así que crea otra. Nadie le avisa: lo ve al comparar. Esto se llama **ciclo de control**, y explica casi todo lo demás.

## 2. Qué problema resuelve Kubernetes

| Necesidad | Con Docker Compose | Con Kubernetes |
|---|---|---|
| Un contenedor se cae | `restart` lo reinicia, en la misma máquina | Lo reinicia, y si se pierde el pod crea otro |
| La máquina se apaga | Se cae todo | Los pods se crean en otro nodo |
| Repartir entre varias copias | Hay que montar un balanceador (en la P2, Nginx) | Lo hace el Service |
| No enviar tráfico a quien no está listo | Hay que configurarlo aparte | Lo hace la readiness |
| Actualizar sin cortes | A mano | Lo hace el Deployment |

En la Práctica 2, Terraform creaba los contenedores **cuando yo lo ejecutaba**. Si después se borraba uno, seguía borrado hasta el siguiente `apply`. Kubernetes vigila siempre.

## 3. Quién hace cada cosa dentro del clúster

| Componente | Su trabajo | Comparación |
|---|---|---|
| **API server** | Única puerta de entrada. Todos hablan con él | La recepción |
| **etcd** (en k3s, SQLite) | Guarda el estado deseado y el real | El archivo |
| **controller-manager** | Compara y corrige: crea los pods que faltan | El encargado |
| **scheduler** | Elige en qué nodo va cada pod nuevo | Quien asigna mesa |
| **kubelet** (uno por nodo) | Arranca los contenedores y ejecuta las probes | El operario |
| **kube-proxy** (uno por nodo) | Hace que la IP de un Service lleve a un pod | El cartel que desvía |

**Lo que pasa con `helm upgrade tracker chart -n tracker -f chart/values-dev.yaml`:**

1. `kubectl` envía el fichero al **API server**, que lo valida y lo guarda.
2. El **controller-manager** ve un Deployment nuevo y crea un ReplicaSet; después ve que faltan 2 pods y los crea. Aún no tienen nodo.
3. El **scheduler** les asigna un nodo con sitio.
4. El **kubelet** de ese nodo arranca los contenedores y empieza a comprobar su salud.
5. Cuando la readiness da bien, la IP del pod entra en la lista del Service y empieza a recibir tráfico.

Saber en qué punto se ha parado dice dónde está el fallo: `Pending` es el paso 3; `ImagePullBackOff`, el 4; `Running` pero `0/1`, el 5.

## 4. Mapa de lo que hay montado

```mermaid
flowchart TB
  PC["Navegador: app.dev.localhost:8080"] --> LB["serverlb<br/>(contenedor de k3d, fuera de Kubernetes)"]
  subgraph dev["Clúster dev: 1 nodo"]
    LB --> TR["Traefik<br/>(kube-system)"]
    TR -- "/" --> SW
    TR -- "/sprites" --> MI
    subgraph tracker["namespace tracker"]
      SW["Service web :80"] --> W1["pod web 1 :8000"]
      SW --> W2["pod web 2 :8000"]
      W1 --> SD["Service db :5432"]
      W2 --> SD
      SD --> DB["pod db-0"]
      DB --- PVC[("PVC datos-db-0")]
      JOB["Job preparar-db<br/>(una vez)"] --> SD
      MI["pod minio-0 :9000<br/>(Service minio)"] --- PM[("PVC datos-minio-0")]
      JS["Job subir-sprites<br/>(una vez)"] --> MI
      SM["Secret credenciales-minio"] -.-> MI & JS
      CM["ConfigMap web-config"] -.-> W1 & W2 & JOB & DB
      SEC["Secret credenciales-db"] -.-> W1 & W2 & JOB & DB
    end
  end
```

Traefik decide a dónde va cada petición leyendo el **Ingress**. Con `localhost:8080` responde `404`, porque ninguna regla usa ese dominio.

**Orden de creación, y por qué:** clúster → namespaces → ConfigMap y Secret → PostgreSQL → Job → web. MinIO y su Job van aparte: la web no los necesita para arrancar. Cada pieza necesita la anterior. Si se aplicara todo a la vez, Kubernetes no fallaría del todo: reintentaría hasta que las piezas estuvieran.

## 5. Cómo se lee un fichero de Kubernetes

Todos tienen las mismas cuatro partes:

```yaml
apiVersion: apps/v1     # versión de la API que define este tipo de recurso
kind: Deployment        # qué es
metadata:               # cómo se llama y en qué namespace está
  name: web
  namespace: tracker
spec:                   # qué quiero (estado deseado)
  replicas: 2
```

El `status` (lo que hay de verdad) lo escribe Kubernetes, no yo. ConfigMap y Secret llevan `data` en vez de `spec`.

### Las etiquetas: el pegamento

Los recursos **no se conocen por su nombre**, sino por etiquetas (*labels*). En `chart/templates/web.yaml`, `app: web` aparece tres veces:

| Dónde | Qué dice |
|---|---|
| Deployment → `spec.selector.matchLabels` | «Mis pods son los que llevan `app: web`» |
| Deployment → `spec.template.metadata.labels` | «A cada pod que cree le pongo `app: web`» |
| Service → `spec.selector` | «Envío el tráfico a los pods con `app: web`» |

- Si las dos primeras no coinciden, la API rechaza el Deployment.
- Si la tercera no coincide, **nadie avisa**: los pods van bien, pero el Service no tiene a quién enviar. Es uno de los fallos más típicos.

## 6. El código, fichero a fichero

### 6.1 `clusters/dev.yaml`: el clúster

Lo lee **k3d**, no Kubernetes: no se usa con `kubectl apply`.

| Línea | Qué hace |
|---|---|
| `servers: 1`, `agents: 0` | Un solo nodo, que manda y también ejecuta pods |
| `image: rancher/k3s:v1.35.5-k3s1` | Versión de Kubernetes, fijada |
| `kubeAPI` → `hostIP: "127.0.0.1"`, `hostPort: "6550"` | Por aquí entra `kubectl`, solo desde mi PC |
| `127.0.0.1:8080:80` con `loadbalancer` | El 8080 del PC llega al 80 del clúster, donde escucha Traefik |

### 6.2 `k8s/namespaces.yaml`: las divisiones

Crea `tracker` y `monitoring`. Un namespace separa nombres, permisos y borrado. **No aísla la red**: un pod de `monitoring` puede hablar con `web.tracker`. Hará falta para que Prometheus lea las métricas.

### 6.3 `chart/templates/configmap.yaml`: la configuración visible

```yaml
data:
  DB_HOST: db                 # el nombre del Service de PostgreSQL
  POSTGRES_DB: tracker
  CACHE_ENABLED: "false"      # dev no lleva Redis
  INICIALIZAR_DB: "false"     # las tablas las crea el Job, no cada web
```

- `DB_HOST: db` funciona porque el DNS del clúster (CoreDNS) traduce el nombre de un Service a su IP.
- Las comillas de `"false"` son obligatorias: un ConfigMap solo guarda texto, y sin ellas YAML entiende un booleano.

### 6.4 El Secret `credenciales-db`

No tiene YAML en el repositorio. Se crea con:

```bash
kubectl -n tracker create secret generic credenciales-db --from-env-file=.env.dev
```

- `.env.dev` no se sube a Git; se sube la plantilla `.env.dev.example`.
- **Un Secret no está cifrado.** Va en base64, que se deshace con un comando. Lo que aporta es tener las contraseñas separadas y poder limitar quién las lee.

### 6.5 `chart/templates/postgres.yaml`: la base de datos

**StatefulSet y no Deployment** porque el pod tiene que recuperar siempre el mismo nombre (`db-0`) y el mismo disco.

| Línea | Qué hace |
|---|---|
| `envFrom` → `secretRef` | Carga como variables todo lo que hay en el Secret |
| `env` → `configMapKeyRef` | Coge una sola clave del ConfigMap |
| `volumeClaimTemplates` | Pide un disco de 1 GiB para cada pod |
| `volumeMounts` | Lo coloca en la carpeta donde PostgreSQL guarda los datos |
| `readinessProbe` → `exec` | Ejecuta `pg_isready` dentro del contenedor cada 5 s |

**Las tres piezas del disco:** el **PVC** es la petición («quiero 1 GiB»), el **PV** es el disco concreto y la **StorageClass** (`local-path`) es quien lo crea.

**Límite conocido:** hay una sola réplica, así que PostgreSQL es un **punto único de fallo**. Subir a 3 no lo arregla: serían tres bases de datos independientes, porque el StatefulSet no copia los datos entre ellas.

### 6.6 `chart/templates/job-db.yaml`: preparar la base de datos

Un **Job** ejecuta una tarea **que termina**. Un Deployment la volvería a arrancar una y otra vez, porque espera que sus pods sigan en marcha.

| Línea | Qué hace |
|---|---|
| `command: ["python", "preparar_db.py"]` | Misma imagen que la web, con otro comando |
| `restartPolicy: OnFailure` | Si falla, reinicia el contenedor; si termina bien, no |
| `backoffLimit: 4` | Tras 4 reintentos se da por fallido |

- **Por qué no lo hace cada web al arrancar:** con 2 réplicas lo harían las dos a la vez, y también cada vez que se repusiera un pod.
- El pod queda en `Completed`, `0/1`. **Es lo correcto**, no un error.
- El contenido de un Job no se puede modificar. Para repetirlo: `kubectl -n tracker delete job preparar-db` y otro `apply`. Es seguro: si los datos ya existen, los actualiza.

### 6.7 `chart/templates/web.yaml`: la web

**El Service:**

```yaml
spec:
  selector:
    app: web
  ports:
    - port: 80            # en el que escucha el Service
      targetPort: http    # el puerto del pod llamado «http» (8000)
```

Da una IP y un nombre (`web`) que no cambian, aunque los pods sí cambien. El Service **no es un programa ni un pod**: son reglas de red en cada nodo.

**El Deployment**, por partes:

- `replicas: 2`: lo que pide el enunciado para dev. En pro serán 4.
- `image: tracker-web:0.1.0`: con etiqueta de versión, no `latest`. Así se sabe qué hay desplegado y se puede volver atrás. La imagen se construye en el PC y se carga con `k3d image import`, porque el clúster no ve las imágenes de mi Docker.
- `envFrom`: el ConfigMap y el Secret llegan como variables, que lee `app/config.py`. **Se leen al arrancar**: si cambian, hay que reiniciar los pods con `kubectl rollout restart`.

**Las tres probes:**

| Probe | Pregunta | Ruta | Si falla |
|---|---|---|---|
| `startupProbe` | ¿Ha arrancado ya? | `/livez` | Tras 30 intentos (60 s), reinicia. Hasta que pasa, las otras dos esperan |
| `livenessProbe` | ¿Sigue vivo? | `/livez` | Tras 3 fallos, **reinicia** el contenedor |
| `readinessProbe` | ¿Puede atender? | `/status` | Tras 3 fallos, **deja de recibir tráfico**, sin reiniciarse |

`/livez` no mira PostgreSQL a propósito. Si lo hiciera, una caída de la base de datos reiniciaría todas las webs sin arreglar nada.

**Los recursos:**

| | Qué es | Quién lo usa | Si se supera |
|---|---|---|---|
| `requests` | Lo reservado | El scheduler, para elegir nodo | No pasa nada |
| `limits` (memoria) | El máximo | El sistema, mientras funciona | Mata el contenedor: `OOMKilled` |
| `limits` (CPU) | El máximo | El sistema | Lo frena, no lo mata. Aquí no se ha puesto |

La web usa unos 50 MiB; tiene 128 reservados y un máximo de 256.

**La seguridad:** `runAsNonRoot` y `runAsUser: 10001` hacen que no se ejecute como administrador. `allowPrivilegeEscalation: false` impide que consiga más permisos después.

**Deployment → ReplicaSet → pod.** El nombre `web-97c44d678-5tddj` lo cuenta: `web` es el Deployment, `97c44d678` el ReplicaSet y `5tddj` el pod. El ReplicaSet mantiene el número; el Deployment crea un ReplicaSet nuevo en cada versión, y así puede volver al anterior.

### 6.8 `chart/templates/minio.yaml` y `chart/templates/job-sprites.yaml`: los dibujos

MinIO guarda ficheros y los sirve por HTTP, con la misma API que Amazon S3. Contiene los 2050 dibujos, para que no vayan dentro de la imagen de la web.

Es la misma estructura que PostgreSQL (Service, StatefulSet y PVC). Lo distinto:

| Línea | Qué hace |
|---|---|
| `image: ...@sha256:...` | Fija la imagen por su **huella**: siempre es exactamente la misma. Una etiqueta puede cambiar de contenido |
| `args: ["server", "/datos"]` | Argumentos del programa de la imagen. `args` cambia los argumentos; `command`, el programa |
| `MINIO_BROWSER: "off"` | Sin consola web: menos cosas expuestas |
| `fsGroup: 65532` | Da al grupo de MinIO acceso al disco, porque no se ejecuta como administrador |
| Probes con `httpGet` | MinIO trae sus rutas de salud: `/minio/health/live` y `/minio/health/ready` |

**El Job** crea el bucket `sprites`, permite leerlo sin contraseña y sube los dibujos. Mira cuáles hay ya y solo sube los que faltan: es **idempotente**, y por eso se puede repetir o reiniciar sin problema.

**`secretKeyRef`:** el Secret llama a la clave `MINIO_ROOT_USER` y el script espera `MINIO_USUARIO`. Con `envFrom` los nombres no se pueden cambiar uno a uno; con `env` y `secretKeyRef`, sí.

**Dos Secrets:** la web recibe el de PostgreSQL y no el de MinIO, porque no lo necesita (**mínimo privilegio**).

**Comprobado, sin contraseña:** ver un dibujo, `200`; uno que no existe, `404`; listar o borrar, `403`. Tras borrar `minio-0`, los dibujos siguen ahí. Como PostgreSQL, tiene una sola réplica: es otro punto único de fallo, aunque sin él la web funciona, solo que sin dibujos.

### 6.9 `chart/templates/ingress.yaml`: la puerta de entrada

```yaml
spec:
  ingressClassName: traefik       # quién cumple esta regla
  rules:
    - host: app.dev.localhost     # el dominio
      http:
        paths:
          - path: /sprites        # los dibujos, a MinIO
            pathType: Prefix
          - path: /               # todo lo demás, a la web
            pathType: Prefix
```

- **`pathType: Prefix`** coincide con esa ruta y las que cuelgan de ella. Si coinciden dos, gana la más larga.
- **`/sprites/25.png` es «bucket/clave» en MinIO**, así que la ruta no hay que reescribirla.
- **El Ingress va en el mismo namespace que sus Services**: no puede apuntar a otro.

### 6.10 El chart de Helm: `chart/`

Los ficheros anteriores son **plantillas**. Lo que cambia entre entornos está entre llaves dobles y sale de otro fichero:

```yaml
# chart/templates/web.yaml            # chart/values-dev.yaml
replicas: {{ .Values.web.replicas }}  web:
                                        replicas: 2
```

| Fichero | Qué contiene |
|---|---|
| `chart/Chart.yaml` | Nombre y versión del chart |
| `chart/values.yaml` | Valores comunes: imágenes, discos y recursos |
| `chart/values-dev.yaml` | Solo lo propio de dev: dominio, réplicas y sin Redis. Pisa a los comunes |
| `chart/templates/` | Las plantillas |

**Qué hace `helm upgrade --install`:** une las plantillas con los valores, envía el resultado a la API y guarda una **revisión** numerada. `rollback` vuelve a una anterior. Para ver el YAML final sin desplegar nada: `helm template tracker chart -f chart/values-dev.yaml`.

**Lo que se añadió al pasar a Helm:**

| Línea | Para qué |
|---|---|
| `maxUnavailable: 0`, `maxSurge: 1` | Al actualizar, crea un pod nuevo y no quita uno viejo hasta que el nuevo está listo |
| `preStop` → `sleep: 5` | El pod que se va sigue atendiendo 5 s, mientras dejan de enviarle peticiones |
| `checksum/config` | Si cambia el ConfigMap, cambia la plantilla del pod y las webs se renuevan solas. **No cubre el Secret**, que se crea fuera del chart |
| `helm.sh/hook` en los Jobs | Los ejecuta en su momento: la base de datos, tras instalar y **antes** de actualizar; los dibujos, después |
| `hook-delete-policy: before-hook-creation` | Borra el Job anterior, porque un Job no se puede modificar |

**Los Secrets y los namespaces no están en el chart.** Las contraseñas quedarían guardadas en los valores de cada revisión.

**Comprobado con peticiones sin parar:**

| Acción | Peticiones | Fallos |
|---|---|---|
| Actualizar a otra versión | 2762 | 0 |
| Desplegar una imagen que no existe | 1449 | 0: falla el Job previo y la web ni se toca |
| Lo mismo, saltándose el Job (`--no-hooks`) | 1655 | 0: el pod nuevo queda en `ErrImagePull` y los 2 viejos siguen |
| `helm rollback` | 226 | 0 |

`helm uninstall` borró la aplicación, pero **no los PVC**: al reinstalar, los datos seguían ahí.

### 6.11 El entorno pro

El mismo chart con otros valores:

| | dev | pro |
|---|---|---|
| Nodos | 1 | 3 (1 server y 2 agents) |
| Webs | 2 | 4 |
| Redis | No | Sí |
| Dirección | `app.dev.localhost:8080` | `app.pro.localhost:8081` |

| Fichero | Qué añade |
|---|---|
| `clusters/pro.yaml` | 2 agents, otros puertos y `node-monitor-grace-period=20s`: da un nodo por perdido a los 20 s en vez de 50 |
| `chart/values-pro.yaml` | Dominio, 4 réplicas y `redis.enabled: true` |
| `chart/templates/redis.yaml` | Todo dentro de `{{- if .Values.redis.enabled }}`: en dev no se crea |
| `chart/templates/pdb.yaml` | Como mucho, una web retirada a la vez en operaciones voluntarias |
| `k8s/traefik-pro.yaml` | Un Traefik en cada nodo |

**Redis es un Deployment sin disco**, no un StatefulSet: es una caché. Si se pierde, la web lee de PostgreSQL.

**En `web.yaml`, para sobrevivir a la caída de un nodo:**

| Línea | Para qué |
|---|---|
| `topologySpreadConstraints` | Reparte las webs entre nodos. Con `ScheduleAnyway` es una preferencia, no una obligación |
| `tolerations` de 30 s | Kubernetes espera 5 minutos antes de sustituir los pods de un nodo perdido; aquí, 30 s |
| `dnsConfig` | Si un DNS no contesta, prueba otro al segundo |

**`nodeSelector` en PostgreSQL y MinIO:** su disco está dentro de un nodo concreto (`local-path`), así que no pueden irse a otro. Se fijan al server para que los agents se puedan perder sin afectar a los datos.

### 6.12 La monitorización

**Prometheus** pregunta a cada web cómo está, cada 15 s, y guarda los números. **Grafana** los dibuja. Son dos programas distintos: Grafana no guarda métricas.

El camino de un dato:

1. La web cuenta sus peticiones y las publica en `/metrics` (`app/metricas.py`).
2. El **ServiceMonitor** le dice a Prometheus qué Service leer.
3. Prometheus lee **cada pod por separado**, no a través del Service: si no, cada vez contestaría una web distinta.
4. Grafana hace consultas a Prometheus y pinta el panel.

| Fichero | Qué contiene |
|---|---|
| `monitoring/values.yaml` | Valores para `kube-prometheus-stack`, un chart público: qué se apaga y cuánta memoria usa cada pieza |
| `chart/templates/monitorizacion.yaml` | ServiceMonitor (qué se mide), PrometheusRule (cuándo se avisa) y el ConfigMap del panel |
| `chart/dashboards/tracker.json` | El panel, como código: si Grafana se borra, vuelve igual |

**De dónde sale cada dato:**

| Dato | Quién lo da |
|---|---|
| Peticiones, errores y tiempos | La aplicación, en `/metrics` |
| CPU y memoria de los pods | El **kubelet** de cada nodo |
| Réplicas pedidas y listas | **kube-state-metrics**, que lee la API de Kubernetes |

**Operator y CRD:** `ServiceMonitor` y `PrometheusRule` no existen en Kubernetes de serie. Los añade el chart como **CRD** (tipos de recurso nuevos), y el **operator** los lee y configura Prometheus. Por eso la monitorización se instala **antes** que la aplicación.

**Las alertas:**

| Alerta | Condición | Espera (`for`) |
|---|---|---|
| `FaltanReplicas` | Hay menos réplicas listas que pedidas | 1 min |
| `WebCaida` | Ninguna web disponible | 30 s |

El `for` evita avisar por algo pasajero, como una actualización. Mientras espera, la alerta está en `pending`; después, en `firing`.

**Comprobado:** al apagar PostgreSQL en dev, las dos aparecieron en `pending` a los 57 s; `WebCaida` se vio en `firing` a los 85 s y `FaltanReplicas` a los 127. Al volver PostgreSQL, desaparecieron en menos de 48 s.

**Cómo entrar:** `kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80` y abrir `localhost:3000`. No se expone por el Ingress: es una herramienta interna. El usuario y la contraseña están en `.env.dev` o `.env.pro`.

**Límites conocidos:** no hay Alertmanager, así que las alertas se ven pero no se envían a nadie. Prometheus no tiene disco propio: si se borra su pod, se pierde el histórico.

## 7. La aplicación: qué partes usa Kubernetes

| Fichero en `app/` | Lo usa |
|---|---|
| `config.py` | ConfigMap y Secret: lee las variables de entorno |
| `rutas/salud.py` | Las probes: `/livez` y `/status` |
| `preparar_db.py` y `carga_inicial.py` | El Job |
| `metricas.py` | Prometheus, en la fase 4 |
| `cache.py` | Redis, solo en pro |
| `main.py` | Crea la aplicación y une las piezas |
| `Dockerfile` | Construye la imagen que ejecutan el Deployment y el Job |

**Por qué la web puede tener varias copias:** no guarda nada en su memoria ni en su disco que otra necesite. Todo está en PostgreSQL. Eso es una aplicación **sin estado** (*stateless*), y es lo que permite escalarla y borrar cualquier pod.

**En local y en el pipeline**, `compose.yaml` arranca lo mismo sin Kubernetes, para programar y pasar los tests. GitHub Actions ejecuta el lint y los tests en cada `push`. No despliega: sus máquinas no pueden entrar en el clúster de mi PC.

## 8. El viaje de una petición

El navegador pide `http://app.dev.localhost:8080/runs`:

1. **Fichero `hosts`:** traduce `app.dev.localhost` a `127.0.0.1`, mi propio PC.
2. **`serverlb`:** el contenedor de k3d que escucha en el 8080. Pasa la conexión al nodo, sin mirar qué lleva.
3. **Traefik:** lee el dominio y la ruta y busca la regla del Ingress. `/runs` va a la web; `/sprites/...`, a MinIO.
4. **Un pod de la web:** el Ingress nombra el Service, y Traefik envía la petición a uno de sus pods listos.
5. **PostgreSQL:** la web se conecta a `db`. CoreDNS traduce el nombre a la IP del Service, y este lleva a `db-0`.
6. La respuesta vuelve por el mismo camino.

**Reparto comprobado:** de 20 peticiones, 10 fueron a cada web. No siempre sale tan exacto (en otra tanda, 7 y 13), porque el Service elige al azar, no por turnos.

## 9. Qué pasa cuando algo falla

Todo esto se ha provocado en mi clúster de dev.

### Borro una web

| | Resultado |
|---|---|
| 20 peticiones justo después | Las 20 respondidas por la otra web |
| 6 segundos después | Otra vez 2 pods; el nuevo tiene otro nombre |

**Quién lo arregla:** el ReplicaSet, al ver 1 pod cuando quiere 2. Con una sola réplica habría habido un corte.

### Borro PostgreSQL (`db-0`)

Vuelve con el **mismo nombre**, otra IP y **los mismos datos**, porque el disco es del PVC y no del pod. Durante unos segundos no hay base de datos: es el punto único de fallo.

### Apago PostgreSQL del todo (`replicas: 0`)

| | Con PostgreSQL | Sin PostgreSQL (a los 16 s) | Al volver (4 s) |
|---|---|---|---|
| Webs | `1/1 Running` | `0/1 Running` | `1/1 Running` |
| Reinicios | 0 | **0** | **0** |
| `/livez`, directo al pod | 200 | 200 | 200 |
| `/status`, directo al pod | 200 | 503 | 200 |
| A través del Service | Funciona | Conexión rechazada | Funciona |

**Lo importante:** las webs salen del reparto, pero **no se reinician**, y se recuperan solas. Si la liveness usara `/status`, se habrían reiniciado sin arreglar nada.

**El precio:** sin PostgreSQL no queda ninguna web en el Service, así que tampoco se ve la portada. Se acepta porque sin base de datos la aplicación no sirve de nada.

### Rompo el selector del Service

Se cambia `app: web` por `app: otra`:

| | Resultado |
|---|---|
| Pods | `1/1 Running`: están perfectamente |
| EndpointSlice | `<unset>`: vacío |
| Petición a `http://web` | Conexión rechazada |

No hay ningún error en los pods ni en sus registros. **La pista está en la lista de destinos del Service.** Se arregla devolviendo al selector su valor. Helm lo haría con `helm upgrade ... --force-conflicts`: sin esa opción, avisa de que alguien ha cambiado el campo por fuera y no lo pisa.

### Quito Redis (pro)

`/status` pasa a `degraded`, pero responde `200`: las 4 webs siguen listas, con 0 reinicios. De 2573 peticiones, ningún fallo. Al volver Redis, `ok` otra vez. Por eso Redis **no** hace fallar la readiness: es prescindible, y PostgreSQL no.

### Vacío un nodo para mantenimiento (`kubectl drain`)

El nodo tenía 2 webs. Expulsó una y, con la segunda, respondió: `Cannot evict pod as it would violate the pod's disruption budget`. Esperó a que la primera tuviera sustituta y siguió. De 1567 peticiones, ningún fallo. **Eso es el PDB trabajando.**

### Apago un nodo de golpe

El PDB aquí no sirve: solo protege de operaciones voluntarias. Es la prueba que más enseñó:

| | Peticiones | Fallos |
|---|---|---|
| Primer intento | 17110 | 17018: **caída total** |
| Con Traefik y CoreDNS en todos los nodos, y reintentos | 6344 | 53 (0,8 %) |
| Además, detección a los 20 s y DNS más rápido | 6368 | 24 (0,4 %) |

**Por qué cayó todo la primera vez:** había 4 webs, pero **un solo Traefik y un solo CoreDNS**, los dos en el nodo apagado. Sin Traefik no hay entrada; sin DNS, las webs sanas no encontraban `db` y fallaban la readiness. **La alta disponibilidad es la de la pieza más débil del camino.**

**Cronología del último intento:** a los 19 s, nodo en `NotReady` y sus webs fuera del reparto; hacia los 50 s, se crean las sustitutas; a los 59 s, otra vez 4 webs. Los fallos son del primer momento, antes de que Kubernetes se entere.

**Al volver el nodo, se queda sin webs.** Kubernetes no mueve pods que ya funcionan; se reparten en el siguiente `kubectl rollout restart`.

**Lo que sigue siendo un punto único de fallo:** el nodo server, con el plano de control, PostgreSQL y MinIO. En un sistema real habría 3 servers, PostgreSQL replicado y discos en red.

## 10. Cómo investigar un problema

De fuera hacia dentro, siempre en este orden:

1. `kubectl -n tracker get pods`: ¿están `Running` y `1/1`?
2. `kubectl -n tracker describe pod <pod>`: los **eventos** del final dicen por qué no.
3. `kubectl -n tracker logs <pod>` (con `--previous` si se ha reiniciado): qué dice la aplicación.
4. `kubectl -n tracker get endpointslices`: ¿tiene destinos el Service?
5. Ingress y Traefik.

| Lo que se ve | Causa más probable |
|---|---|
| `Pending` | No cabe en ningún nodo, o el PVC no tiene disco |
| `ErrImagePull` / `ImagePullBackOff` | La imagen no existe o no se puede descargar. En k3d, falta `k3d image import` |
| `CreateContainerConfigError` | Falta el ConfigMap o el Secret, o una clave |
| `CrashLoopBackOff` | El proceso arranca y se cae: mirar `logs --previous` |
| `OOMKilled` | Ha superado el límite de memoria |
| `Running` pero `0/1` | Falla la readiness |
| Pods bien, pero no responde | Selector o `targetPort` del Service |
| `Completed` en un Job | Todo bien |

## 11. Confusiones frecuentes

| Se confunde | La diferencia |
|---|---|
| **Reiniciar** y **reponer** | Reiniciar: el kubelet, mismo pod, sube `RESTARTS`. Reponer: el ReplicaSet, pod nuevo con otro nombre |
| **Liveness** y **readiness** | La primera reinicia; la segunda quita del reparto |
| **`requests`** y **`limits`** | Lo reservado para elegir nodo; el máximo mientras funciona |
| **`port`** y **`targetPort`** | El del Service; el del contenedor |
| **Service** e **Ingress** | El Service reparte entre pods; el Ingress lleva dominios y rutas HTTP hacia Services |
| **Ingress** y **Traefik** | La regla; el programa que la cumple |
| **ConfigMap** y **Secret** | Visible; sensible, aunque sin cifrar |
| **Deployment** y **StatefulSet** | Pods intercambiables; pods con nombre y disco propios |
| **Deployment** y **Job** | Debe seguir en marcha; debe terminar |
| **PVC** y **copia de seguridad** | El PVC sobrevive al pod, pero no a su propio borrado |
| **`helm rollback`** y **restaurar datos** | Vuelve a los manifiestos anteriores; la base de datos no retrocede |
| **Namespace** y **clúster** | Una división lógica; una separación completa |

## 12. Comandos para practicar

```bash
kubectl config current-context                       # ¿a qué clúster hablo?
kubectl -n tracker get all                           # todo lo desplegado
kubectl -n tracker get pods -w                       # ver los cambios en directo
kubectl -n tracker describe deploy web               # réplicas, probes, recursos y eventos
kubectl -n tracker logs deploy/web                   # registros de una de las webs
kubectl -n tracker port-forward svc/web 8090:80      # abrir la web en http://localhost:8090
kubectl -n tracker delete pod <nombre>               # borrar una web y ver cómo vuelve
kubectl -n tracker scale deploy web --replicas=3     # escalar a mano
helm upgrade tracker chart -n tracker -f chart/values-dev.yaml                        # volver a lo escrito en el fichero
kubectl explain deployment.spec.replicas             # la documentación, en la terminal
```

`port-forward` es un túnel para probar: va siempre al mismo pod y se corta al cerrar la terminal. No sustituye al Ingress.

**No ejecutar sin pensarlo:** `delete pvc`, `delete namespace` y `k3d cluster delete` borran los datos.

## 13. Preguntas para comprobar que lo entiendo

Responder en voz alta, sin mirar. Entre paréntesis, dónde está la respuesta.

1. ¿Quién crea el pod nuevo cuando borro uno? ¿Y quién lo arranca? (3, 9)
2. ¿Por qué `/livez` no comprueba PostgreSQL? (6.7, 9)
3. Los pods están `1/1 Running` y la web no responde. ¿Qué miro primero? (9, 10)
4. Cambio la contraseña del Secret y la web usa la antigua. ¿Por qué? (6.7)
5. ¿Qué conseguiría con 3 réplicas de PostgreSQL? (6.5)
6. ¿Por qué el Job sale `0/1` y no es un error? (6.6)
7. ¿Puede un pod de `monitoring` hablar con la web? (6.2)
8. ¿Qué se pierde al borrar el pod de PostgreSQL? ¿Y al borrar su PVC? (6.5, 9)
9. ¿Por qué la web puede tener varias copias y PostgreSQL no? (6.5, 7)
10. ¿Qué diferencia hay entre `restart` de Compose y el ReplicaSet? (2, 11)
