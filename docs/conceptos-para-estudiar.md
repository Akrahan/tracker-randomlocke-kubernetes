# Conceptos para estudiar: Práctica 3

Cada concepto por separado. Para ver cómo encajan con el código del proyecto, empezar por [guia-kubernetes.md](guia-kubernetes.md).

## Índice

- **Arquitectura de Kubernetes**
  - [Las herramientas: Docker, k3d, kubectl y Helm](#las-herramientas-docker-k3d-kubectl-y-helm)
  - [Kubeconfig y contextos](#kubeconfig-y-contextos)
  - [Diferencia de versiones entre kubectl y el clúster](#diferencia-de-versiones-entre-kubectl-y-el-clúster)
  - [Estado deseado y ciclo de control](#estado-deseado-y-ciclo-de-control)
  - [Componentes de un clúster](#componentes-de-un-clúster)
  - [Recursos de Kubernetes: para qué sirve cada uno](#recursos-de-kubernetes-para-qué-sirve-cada-uno)
  - [De `kubectl apply` al pod en marcha](#de-kubectl-apply-al-pod-en-marcha)
  - [Leer `kubectl describe pod`](#leer-kubectl-describe-pod)
  - [Namespaces](#namespaces)
  - [Deployment y ReplicaSet](#deployment-y-replicaset)
  - [Job](#job)
  - [Requests y limits](#requests-y-limits)
  - [Helm: chart, valores y releases](#helm-chart-valores-y-releases)
  - [RollingUpdate y rollback](#rollingupdate-y-rollback)
- **Alta disponibilidad**
  - [Vivo y listo: liveness y readiness](#vivo-y-listo-liveness-y-readiness)
  - [PodDisruptionBudget (PDB)](#poddisruptionbudget-pdb)
  - [Caída de un nodo](#caída-de-un-nodo)
- **Red**
  - [Nodos y puertos en k3d](#nodos-y-puertos-en-k3d)
  - [Traefik (Ingress controller)](#traefik-ingress-controller)
  - [Service](#service)
  - [Ingress y fichero hosts](#ingress-y-fichero-hosts)
- **Almacenamiento**
  - [StatefulSet](#statefulset)
  - [Volúmenes: PVC, PV y StorageClass](#volúmenes-pvc-pv-y-storageclass)
  - [MinIO: almacenamiento de objetos](#minio-almacenamiento-de-objetos)
- **Monitorización**
  - [Métricas de la aplicación](#métricas-de-la-aplicación)
  - [Prometheus, Grafana y el operator](#prometheus-grafana-y-el-operator)
  - [Alertas](#alertas)
  - [Alertmanager](#alertmanager)
- **Seguridad y configuración**
  - [ConfigMap y Secret](#configmap-y-secret)
- **Desarrollo y automatización**
  - [Docker Compose para desarrollar](#docker-compose-para-desarrollar)
  - [Estructura de la aplicación](#estructura-de-la-aplicación)
  - [Lint](#lint)
  - [GitHub Actions](#github-actions)

---

## Arquitectura de Kubernetes

### Las herramientas: Docker, k3d, kubectl y Helm
- **Qué es:** cuatro programas con trabajos distintos.
  - **Docker** ejecuta contenedores en una máquina. Aquí, cada *nodo* del clúster es un contenedor.
  - **k3d** crea y borra clústeres: arranca contenedores de Docker con **k3s** dentro. k3s es una distribución ligera de Kubernetes.
  - **kubectl** es el cliente: envía peticiones a la API del clúster («quiero 4 réplicas», «enséñame los pods»).
  - **Helm** genera manifiestos a partir de plantillas y valores, los envía a la misma API y guarda el historial de cada instalación (*release*).
- **Para qué se usa:** tener Kubernetes de verdad en un portátil y manejarlo igual que uno en la nube.
- **Qué no hace / con qué se confunde:**
  - `kubectl` no ejecuta nada: si se desinstala, los pods siguen funcionando. Quien los mantiene es el clúster.
  - k3d no es Kubernetes: es la herramienta que levanta los nodos. En la nube, su lugar lo ocupa EKS, GKE o AKS, y `kubectl` y Helm se usan igual.
  - Los pods **no** aparecen en `docker ps`. Ahí solo se ven los nodos; los pods los ejecuta *containerd* dentro de cada nodo. Por eso una imagen construida con Docker no está en el clúster hasta que se importa (`k3d image import`) o se descarga de un registro.
- **Dónde y cómo se usa en mi proyecto:** en WSL (Ubuntu). Docker y `kubectl` los aporta Docker Desktop, y solo están disponibles mientras está abierto.
- **Por qué así:** el enunciado pide k3d. WSL porque el Makefile y los scripts son de Bash. Descartados minikube y kind, que también crean clústeres locales.
- **Pregunta de defensa:** si se borra el ejecutable de `kubectl` del portátil, ¿qué les pasa a los pods?
- **Dudas resueltas:**
  - *¿Qué es `serverlb` y por qué se publica ahí el puerto (`-p "8080:80@loadbalancer"`)?* Es un contenedor con Nginx que k3d pone delante de los nodos: recibe la petición y la pasa a uno que responda. Si el puerto se publica en un solo nodo y ese nodo cae, no se entra aunque los demás estén sanos. No da alta disponibilidad completa: si cae el propio `serverlb`, tampoco se entra, y con un solo nodo no aporta nada en ese sentido. No es el Service de tipo `LoadBalancer`, que es un recurso de Kubernetes.
  - *¿Trabajo en PowerShell o entro en WSL?* En WSL: con `wsl` desde la carpeta del proyecto se abre Ubuntu en esa misma carpeta (`/mnt/c/...`). `wsl -d Ubuntu <comando>` hace lo mismo para una sola orden, pero PowerShell interpreta antes las comillas y los `$`, y eso rompe comandos largos. Además, Helm, k3d y `make` solo están instalados en Ubuntu, y el README y el Makefile usan Bash.

### Kubeconfig y contextos
- **Qué es:** el fichero `~/.kube/config`, donde `kubectl` y Helm leen a qué clúster conectarse y con qué credenciales. Un **contexto** es una combinación de clúster + usuario (y, opcionalmente, namespace). k3d añade uno por clúster, llamado `k3d-<nombre>`.
- **Para qué se usa:** manejar varios clústeres con el mismo programa.
- **Qué no hace / con qué se confunde:** cambiar de contexto no cambia nada en los clústeres, solo a cuál se dirige la siguiente orden. Un contexto no es un namespace.
- **Dónde y cómo se usa en mi proyecto:** habrá un contexto para dev y otro para pro. Los comandos llevarán `--context` para no aplicar en pro algo pensado para dev.
- **Por qué así:** depender del contexto activo es una fuente típica de errores. El fichero contiene credenciales de administrador, así que nunca va a Git (`kubeconfig*` está en `.gitignore`).
- **Pregunta de defensa:** ejecutas `kubectl apply` y el recurso no aparece en dev. ¿Qué compruebas primero?

### Diferencia de versiones entre kubectl y el clúster
- **Qué es:** `kubectl` y el API server son programas distintos, cada uno con su versión. Kubernetes admite que `kubectl` sea **una versión menor** más nueva o más antigua que el API server.
- **Para qué se usa:** poder actualizar el cliente y el clúster por separado.
- **Qué no hace / con qué se confunde:** no es la versión de k3d (v5.9.0), que solo decide qué imagen de k3s arranca por defecto.
- **Dónde y cómo se usa en mi proyecto:** `kubectl` v1.36 contra k3s v1.35: una de diferencia, dentro de lo admitido.
- **Por qué así:** se usa el que trae Docker Desktop. Si se actualizara dos versiones por delante, habría que instalar otro `kubectl` o subir la versión de k3s.
- **Pregunta de defensa:** ¿funcionaría `kubectl` v1.36 con un clúster v1.33? ¿Está soportado?

### Estado deseado y ciclo de control
- **Qué es:** en Kubernetes no se dan órdenes («arranca un contenedor»), se declara un resultado («quiero 3 réplicas»). Un **controlador** repite sin parar: observar lo que hay, compararlo con lo que se pidió y corregir la diferencia. A eso se le llama *reconciliar*.
- **Para qué se usa:** que el sistema se recupere solo cuando algo cambia sin que nadie lo pida: cae un pod, se borra o se pierde un nodo.
- **Qué no hace / con qué se confunde:**
  - No arregla la causa: si la imagen está rota, repondrá pods rotos una y otra vez.
  - No «repara» un pod: crea otro, con otro nombre y otra IP.
  - Terraform también compara estado deseado y real, pero **solo cuando alguien lo ejecuta**; Kubernetes lo hace continuamente.
  - Borrar un pod no reduce las réplicas: el número deseado sigue igual. Para reducirlas se cambia `replicas`.
- **Dónde y cómo se usa en mi proyecto:** cada objeto tiene `spec` (lo pedido, lo escribo yo) y `status` (lo observado, lo escribe el clúster). En `mi-cluster`, el Deployment de Nginx tiene `spec.replicas: 3` y `status.readyReplicas: 3`. Cadena de dueños: Deployment → ReplicaSet → Pod (`metadata.ownerReferences`).
- **Por qué así:** cada controlador mira solo su parte. El del Deployment crea ReplicaSets; el del ReplicaSet mantiene el número de pods. Al cambiar la imagen, el Deployment crea otro ReplicaSet y deja el antiguo a 0, y por eso puede volver atrás.
- **Pregunta de defensa:** borro un ReplicaSet que pertenece a un Deployment. ¿Qué pasa y quién lo hace?
- **Dudas resueltas:**
  - *¿Qué se elimina exactamente con `kubectl delete pod`, y quién gestiona cuántos tiene que haber?* Se elimina el pod: su ficha en la API y el contenedor que llevaba dentro. No se tocan la imagen, el Deployment, el ReplicaSet ni el nodo. El número lo escribo yo en el Deployment (`replicas`), el Deployment se lo pasa a su ReplicaSet y el controlador del ReplicaSet lo hace cumplir.
  - *Borro un pod y `kubectl get pods -w` enseña varias líneas de pods terminados. ¿Se han borrado varios?* No. `-w` no es una lista: añade **una línea por cada cambio de estado**, así que el mismo pod sale varias veces (`Terminating`, `Completed`...). Hay que mirar la columna `NAME`. `Completed` significa que el proceso terminó con código 0. Para ver cuántos hay de verdad, `kubectl get pods` sin `-w`.
  - *¿Qué significa que el Deployment «manda» sobre el ReplicaSet y este sobre los pods?* Que cada uno **crea y vigila** al siguiente. Yo solo escribo el Deployment; su controlador crea un ReplicaSet por cada versión de la plantilla, y el controlador del ReplicaSet crea los pods y mantiene la cantidad. Consecuencias: si borro un pod, lo repone el ReplicaSet; si borro el Deployment, se borra todo lo que cuelga de él; y si cambio a mano las réplicas del ReplicaSet, el Deployment las devuelve a su valor. Por eso los cambios se hacen siempre arriba, en el Deployment.

### Componentes de un clúster
- **Qué es:** un clúster tiene un **plano de control**, que decide, y **nodos**, que ejecutan.

| Componente | Dónde | Qué hace | Qué no hace |
|---|---|---|---|
| **kube-apiserver** | Control | Única puerta: valida, autoriza y guarda. Todos hablan a través de él | No crea pods ni decide nada |
| **etcd** | Control | Base de datos con el estado de los objetos | No guarda los datos de las aplicaciones |
| **kube-scheduler** | Control | Elige nodo para los pods que aún no tienen | No arranca el pod ni lo mueve después |
| **kube-controller-manager** | Control | Ejecuta los controladores (Deployment, ReplicaSet, Job, Node...) | No ejecuta contenedores |
| **kubelet** | Cada nodo | Hace que los pods asignados a su nodo estén en marcha; lanza las probes y reinicia contenedores | No crea pods nuevos si se borran |
| **kube-proxy** | Cada nodo | Programa las reglas de red que llevan de la IP de un Service a sus pods | No es un balanceador HTTP ni resuelve nombres (eso es CoreDNS) |
| **containerd** | Cada nodo | Descarga imágenes y ejecuta los contenedores | No sabe nada de Deployments |

- **Para qué se usa:** separar decisión y ejecución. Si el plano de control se cae, las aplicaciones siguen funcionando, pero nada nuevo se decide.
- **Qué no hace / con qué se confunde:**
  - La diapositiva 3 dice que el scheduler busca «máquinas recién creadas sin nodo asignado»: son **pods**.
  - *Reiniciar un contenedor* (kubelet, mismo pod, sube `RESTARTS`) no es lo mismo que *reponer un pod* (ReplicaSet, pod nuevo).
- **Dónde y cómo se usa en mi proyecto:** k3s mete el plano de control, el kubelet y kube-proxy en **un solo proceso** (`k3s server`), y por eso no se ven como pods en `kube-system`. Con un solo servidor usa SQLite (`state.db`) en lugar de etcd. El nodo de control también ejecuta aplicaciones, cosa que un clúster creado con kubeadm no permite por defecto.
- **Por qué así:** k3s reduce memoria a cambio de juntar piezas. La API es la misma, así que los manifiestos valen igual en un clúster grande.
- **Pregunta de defensa:** ¿qué componente deja de actuar si un pod se queda en `Pending` sin nodo, y cuál si tiene nodo pero no arranca?
- **Dudas resueltas:**
  - *¿En qué se diferencian los «componentes» de los «recursos» de las diapositivas?* El **clúster** es el conjunto de **nodos** (máquinas). Los **componentes** (diapositivas 3 y 4: API server, etcd, scheduler, kubelet...) son los programas que lo hacen funcionar: vienen instalados. Los **recursos** (diapositiva 5: Pod, Deployment, Service, ConfigMap...) son lo que se le pide, en YAML. La diapositiva 6 se titula «Componentes de kubernetes», pero casi todo lo que lista son **más recursos**, agrupados por tema (*workload*, *config*, *network*, *security*); las excepciones son Helm, que es una herramienta aparte, y *port forwarding*, que es una función de `kubectl`.
  - *¿Lo único que consume memoria son los pods y el resto es lógico?* Casi. Los **objetos** (Deployment, ReplicaSet, Service, Secret...) sí son lógicos: fichas guardadas en la base de datos. Pero los **componentes** (API server, scheduler, kubelet...) son programas en marcha y también gastan CPU y memoria, igual que los pods de sistema (Traefik, CoreDNS). Un clúster sin ninguna aplicación ya consume.
  - *¿El Deployment es la cabeza de Kubernetes?* No. La cabeza es el **plano de control** (API server, etcd, scheduler y controller-manager), que son programas. El Deployment es un **objeto**: una ficha con lo que pido para una aplicación. Solo está por encima de sus ReplicaSets y sus pods, y puede haber muchos o ninguno (PostgreSQL usará un StatefulSet).

### De `kubectl apply` al pod en marcha
- **Qué es:** el recorrido de un Deployment nuevo. Ningún componente llama a otro: cada uno **vigila** (*watch*) el API server y actúa cuando ve algo que le toca.
  1. `kubectl` envía el YAML al **API server**, que comprueba quién eres, si tienes permiso y si el objeto es válido, y lo guarda en **etcd**. Aquí `kubectl` ya ha terminado: `created` significa «guardado», no «funcionando».
  2. El **controlador de Deployments** ve el objeto y crea un ReplicaSet.
  3. El **controlador de ReplicaSets** ve que faltan pods y crea los objetos Pod, todavía sin nodo (`Pending`).
  4. El **scheduler** ve pods sin nodo, descarta los nodos que no cumplen (memoria pedida, *taints*...), puntúa el resto y anota el elegido.
  5. El **kubelet** de ese nodo ve un pod suyo y pide a **containerd** que descargue la imagen y arranque los contenedores.
  6. El kubelet lanza las probes e informa. Cuando el pod está *Ready*, se añade a los endpoints de su Service y **kube-proxy** actualiza las reglas de red.
- **Para qué se usa:** diagnosticar. El punto donde se detiene la cadena indica quién no puede seguir.
- **Qué no hace / con qué se confunde:** `apply` no espera al resultado. Para esperar: `kubectl rollout status` o `kubectl wait`.

| Lo que se ve | Dónde se ha parado | Causa habitual |
|---|---|---|
| Error en la terminal al hacer `apply` | API server | YAML no válido, sin permisos o contexto equivocado |
| `Pending`, sin nodo | Scheduler | Ningún nodo tiene la memoria o CPU pedidas, o un *taint* |
| `ImagePullBackOff`, con nodo | containerd / kubelet | Nombre o etiqueta mal escritos, imagen no importada, registro privado |
| `CrashLoopBackOff` | La aplicación | El proceso arranca y termina; mirar `kubectl logs --previous` |
| `Running` pero `0/1` | Readiness | El proceso vive, pero no está listo; no recibe tráfico |

- **Qué pasa si falla cada componente** (en un clúster con las piezas separadas):

| Falla | Lo que ya funciona | Lo que deja de ocurrir |
|---|---|---|
| API server o etcd | Los pods siguen y se atienden peticiones | `kubectl` no responde y no se decide nada nuevo |
| Scheduler | Todo sigue | Los pods nuevos se quedan en `Pending` |
| Controller-manager | Todo sigue | Un pod borrado no se repone; cambiar `replicas` no tiene efecto |
| kube-proxy de un nodo | Las reglas ya escritas siguen | No se enteran de los pods nuevos o borrados |
| Un nodo entero | Los pods de otros nodos | Tarda: unos 40 s en marcarse `NotReady` y unos 5 min más en reponer sus pods en otro nodo |

- **Dónde y cómo se usa en mi proyecto:** en `mi-cluster`, `kubectl get events` muestra quién hizo cada cosa (`replicaset-controller`, `kubelet`...). En k3s, el plano de control es un solo proceso: si cae, caen todas sus piezas a la vez.
- **Por qué así:** al no depender unos de otros, si uno se reinicia lee el estado guardado y continúa donde estaba.
- **Pregunta de defensa:** `kubectl apply` ha dicho `created` y la web no responde. ¿En qué orden lo investigas?

### Leer `kubectl describe pod`
- **Qué es:** el resumen de un pod: lo pedido, su estado y, al final, los **eventos** (quién hizo qué y por qué falló).
- **Para qué se usa:** es el primer comando cuando un pod no arranca. Se lee de abajo arriba: primero *Events*.
- **Qué no hace / con qué se confunde:**
  - No enseña lo que escribe la aplicación: eso es `kubectl logs`. Si el contenedor no llegó a arrancar, no hay logs.
  - Los eventos caducan (una hora por defecto): no son un historial.
  - `ErrImagePull` es el intento que falla; `ImagePullBackOff`, la espera, cada vez más larga, antes del siguiente. La causa es la misma.
- **Dónde y cómo se usa en mi proyecto:** en el experimento con `sin-nodo`:
  - `Node: <none>` y `PodScheduled: False`: el scheduler no encontró sitio.
  - `0/1 nodes are available: 1 Insufficient memory`: de 1 nodo, ninguno sirve, y el motivo.
  - `Preemption is not helpful`: ni siquiera echando a pods menos prioritarios cabría.
  - `QoS Class: Burstable`: pide recursos, pero sin fijar peticiones y límites iguales de CPU y memoria. Si falta memoria en el nodo, se expulsa antes que a uno `Guaranteed`.
  - `Tolerations ... for 300s`: los 5 minutos que un pod aguanta en un nodo caído antes de que se reponga en otro. Kubernetes lo añade por defecto.
- **Por qué así:** el scheduler compara lo **pedido** (`requests`) con lo que queda por reservar en el nodo, no con la memoria que se usa de verdad. Un nodo casi ocioso puede rechazar un pod si ya está todo reservado.
- **Pregunta de defensa:** un nodo usa el 20 % de su memoria y un pod nuevo queda en `Pending` por `Insufficient memory`. ¿Cómo es posible?

### Recursos de Kubernetes: para qué sirve cada uno
- **Qué es:** los tipos de objeto que se crean a través de la API, normalmente con YAML. Es la vista general; cada uno tendrá su propia entrada cuando se use.

| Recurso | Para qué sirve |
|---|---|
| **Pod** | Ejecutar uno o varios contenedores que comparten IP y volúmenes |
| **ReplicaSet** | Mantener un número fijo de pods iguales. Lo crea el Deployment |
| **Deployment** | Gestionar aplicaciones sin estado: réplicas, actualización gradual y vuelta atrás |
| **StatefulSet** | Pods con nombre fijo y disco propio (bases de datos) |
| **DaemonSet** | Un pod en cada nodo (agentes de logs o métricas) |
| **Job / CronJob** | Una tarea que termina / la misma, según un horario |
| **Service** | IP y nombre DNS estables para un grupo de pods, con reparto entre ellos |
| **Ingress** | Reglas HTTP por dominio y ruta hacia Services. Necesita un *Ingress controller* (Traefik) |
| **ConfigMap / Secret** | Configuración no sensible / datos sensibles (en base64, que no es cifrado) |
| **PersistentVolumeClaim** | Pedir almacenamiento que sobrevive al pod |
| **HPA / VPA** | Ajustar el número de réplicas / la CPU y memoria de cada pod |
| **PDB** | Mínimo de pods disponibles durante interrupciones voluntarias (vaciar un nodo) |
| **Namespace** | Agrupar recursos y separar nombres, permisos y cuotas |
| **ServiceAccount, Role, RoleBinding** | Identidad de un pod, permisos y asignación de esos permisos |
| **CRD** | Añadir tipos de recurso nuevos a la API |

- **Pregunta de defensa:** creo un Ingress en un clúster sin Ingress controller. ¿Qué pasa?

### Namespaces
- **Qué es:** divisiones con nombre dentro de un clúster. Dos recursos pueden llamarse igual si están en namespaces distintos.
- **Para qué se usa:** separar aplicaciones, y poder dar permisos, poner cuotas o borrar por grupos.
- **Qué no hace / con qué se confunde:**
  - **No aísla la red:** un pod puede hablar con los de otro namespace, salvo que una NetworkPolicy lo impida.
  - No es otro clúster ni reserva nodos o memoria por sí solo.
  - Algunos recursos no pertenecen a ninguno: nodos, PersistentVolumes y los propios namespaces.
  - Borrar un namespace borra **todo** lo que contiene.
- **Dónde y cómo se usa en mi proyecto:** `tracker` para la aplicación y `monitoring` para Prometheus y Grafana, en los dos clústeres. Otro Service se alcanza con `<service>.<namespace>`, por ejemplo `web.tracker`.
- **Por qué así:** el enunciado pide no usar `default`. dev y pro se separan con dos **clústeres**, no con namespaces: así un fallo o una prueba en dev no afecta a pro.
- **Pregunta de defensa:** ¿qué diferencia hay entre separar dev y pro con namespaces o con clústeres?

### Deployment y ReplicaSet
- **Qué es:** el Deployment gestiona versiones de una aplicación sin estado; el ReplicaSet que crea mantiene el número de pods.
- **Para qué se usa:** tener varias copias iguales, reponerlas y actualizarlas sin corte.
- **Qué no hace / con qué se confunde:** no reparte tráfico (lo hace el Service) ni reinicia contenedores (lo hace el kubelet). No conserva nombre ni disco de cada pod: para eso está el StatefulSet.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/web.yaml`, 2 réplicas en dev. En `web-97c44d678-5tddj`: Deployment, ReplicaSet y pod.
- **Por qué así:** la web guarda todo en PostgreSQL, así que cualquier copia sirve.
- **Pregunta de defensa:** borro el ReplicaSet de la web. ¿Qué pasa?

### Job
- **Qué es:** un controlador para tareas que terminan. Reintenta hasta que acaban bien o se llega a `backoffLimit`.
- **Para qué se usa:** migraciones, cargas de datos, copias. Con horario, CronJob.
- **Qué no hace / con qué se confunde:** no se puede modificar una vez creado: hay que borrarlo y volver a crearlo. No obliga a nadie a esperar: la web puede arrancar antes de que termine. Su pod acaba en `Completed` y `0/1`, que es lo correcto.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/job-db.yaml` crea las tablas y carga los catálogos, con la misma imagen que la web y otro comando.
- **Por qué así:** se hace una vez, no una por réplica. Alternativa: un `initContainer`, que se ejecutaría en cada pod.
- **Pregunta de defensa:** ¿por qué no sirve un Deployment para una tarea que termina?

### Requests y limits
- **Qué es:** lo que se reserva para un contenedor (`requests`) y lo máximo que puede usar (`limits`).
- **Para qué se usa:** que el scheduler sepa si un pod cabe y que ninguno deje sin memoria a los demás.
- **Qué no hace / con qué se confunde:** el scheduler mira lo **reservado**, no lo que se usa: un nodo casi parado puede estar «lleno». Pasarse de memoria mata el contenedor (`OOMKilled`); pasarse de CPU solo lo frena.
- **Dónde y cómo se usa en mi proyecto:** la web usa unos 50 MiB, con 128 reservados y 256 de máximo; PostgreSQL, unos 20 MiB sin carga, con los mismos valores.
- **Por qué así:** sin límite de CPU, para que pueda usar la que sobra; con límite de memoria, para que una fuga no afecte al resto.
- **Pregunta de defensa:** un pod está en `Pending` por falta de memoria, pero el nodo usa solo el 30 %. ¿Cómo es posible?
- **Dudas resueltas:**
  - *El PC se queda sin memoria con los dos clústeres. ¿Cómo se arregla?* Lo que más ahorra es parar el entorno que no se usa: `k3d cluster stop pro` libera su memoria y conserva los datos; `k3d cluster start pro` lo recupera. Además, Linux guarda en memoria los ficheros que lee y WSL no la devuelve a Windows por sí solo: con `autoMemoryReclaim=gradual` en `.wslconfig`, sí. Bajar mucho los `limits` no es la solución: a Grafana, con 384 MiB, no le cabía lo que necesitaba y se reiniciaba sin parar.

### Helm: chart, valores y releases
- **Qué es:** un **chart** es un paquete de plantillas; los **valores** las rellenan; una **release** es una instalación con nombre, y cada cambio crea una **revisión**.
- **Para qué se usa:** desplegar dev y pro con las mismas plantillas, y actualizar o volver atrás con un comando.
- **Qué no hace / con qué se confunde:** no vigila el clúster ni repone pods: solo actúa cuando se ejecuta, como Terraform. No borra los PVC de un StatefulSet al desinstalar. Si alguien cambia un campo con `kubectl`, Helm 4 avisa del conflicto en vez de pisarlo.
- **Dónde y cómo se usa en mi proyecto:** `chart/`, con `values.yaml` (común) y uno por entorno.
- **Por qué así:** alternativas: YAML duplicado por entorno (se desincroniza) o **Kustomize**, que aplica parches sin plantillas, pero no guarda revisiones.
- **Pregunta de defensa:** ¿qué gana cuando un valor está en `values.yaml`, en `values-dev.yaml` y en `--set`?

### RollingUpdate y rollback
- **Qué es:** la forma en que un Deployment cambia de versión: poco a poco. `maxSurge` es cuántos pods de más puede haber; `maxUnavailable`, cuántos de menos.
- **Para qué se usa:** actualizar sin cortes. La otra estrategia, `Recreate`, para todo antes de arrancar lo nuevo.
- **Qué no hace / con qué se confunde:** depende de la readiness: sin ella, un pod roto contaría como listo. Durante la actualización conviven las dos versiones, así que la base de datos debe servir para ambas. No vuelve atrás solo: si la versión nueva no arranca, se queda a medias hasta un `rollback`.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/web.yaml`, con `maxUnavailable: 0` y `maxSurge: 1`.
- **Por qué así:** nunca hay menos webs de las pedidas, a cambio de hueco para un pod más.
- **Pregunta de defensa:** la versión nueva no arranca y tengo `maxUnavailable: 0`. ¿Cuántas webs atienden?

## Alta disponibilidad

### Vivo y listo: liveness y readiness
- **Qué es:** dos preguntas distintas que el kubelet hace a cada contenedor.

| Probe | Pregunta | Si falla |
|---|---|---|
| **Liveness** | ¿El proceso está bloqueado? | El kubelet **reinicia** el contenedor |
| **Readiness** | ¿Puede atender peticiones ahora? | El pod **deja de recibir tráfico**, sin reiniciarse |

Hay una tercera, la **startup**: mientras no pasa, las otras dos no empiezan. Da tiempo a arrancar a las aplicaciones lentas.

- **Para qué se usa:** reiniciar solo lo que se arregla reiniciando, y no enviar peticiones a quien no puede atenderlas.
- **Qué no hace / con qué se confunde:** la readiness no repara nada: espera a que el pod se recupere. La liveness no debe comprobar dependencias externas (base de datos, Redis).
- **Dónde y cómo se usa en mi proyecto:** `/livez` para la liveness y `/status` para la readiness. `/status` da 503 si cae PostgreSQL y 200 con `degraded` si solo cae Redis.
- **Por qué así:** con un único endpoint, una caída de PostgreSQL reiniciaría todas las webs sin arreglar nada.
- **Pregunta de defensa:** ¿por qué la caída de Redis no saca a la web del reparto y la de PostgreSQL sí?
- **Dudas resueltas:**
  - *Si PostgreSQL cae un minuto y la liveness usa `/status`, ¿qué pasa?* El kubelet reinicia todas las webs, aunque están sanas. Al arrancar siguen sin base de datos, así que se repite y acaban en `CrashLoopBackOff`. Como la espera entre reinicios crece, pueden seguir caídas un rato después de que PostgreSQL vuelva.
  - *¿Las probes se hacen con `/livez` y `/status`, o las gestiona Kubernetes?* Las dos cosas. La aplicación ofrece las rutas y el Deployment indica qué ruta usa cada probe (`livenessProbe`, `readinessProbe`), cada cuánto y cuántos fallos se permiten. A partir de ahí es automático: el kubelet hace las peticiones y actúa. Un código entre 200 y 399 es un acierto; cualquier otro, o no contestar a tiempo, es un fallo. Kubernetes no lee el JSON de la respuesta ni conoce las rutas por su nombre.
  - *¿Y si no se configura ninguna probe?* Kubernetes solo reinicia el contenedor si su proceso termina, y lo considera listo en cuanto arranca. Un proceso bloqueado seguiría en marcha y recibiendo peticiones.

### PodDisruptionBudget (PDB)
- **Qué es:** un límite de cuántos pods se pueden retirar a la vez en operaciones **voluntarias**: vaciar un nodo o actualizar el clúster.
- **Para qué se usa:** que el mantenimiento no deje la aplicación sin copias.
- **Qué no hace / con qué se confunde:** no protege de que un nodo se rompa, ni de `kubectl delete pod`, que no pregunta al PDB. No crea pods: solo hace esperar. No controla el RollingUpdate, que tiene su propio `maxUnavailable`.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/pdb.yaml`, con `maxUnavailable: 1`.
- **Por qué así:** con `minAvailable` habría que cambiar el número en cada entorno.
- **Pregunta de defensa:** ¿qué pasa si el PDB exige tantos pods como réplicas y vacío un nodo?

### Caída de un nodo
- **Qué es:** lo que hace Kubernetes cuando un nodo deja de dar señales: lo marca `NotReady`, quita sus pods de los Services y, pasado un plazo, crea sustitutos en otros nodos.
- **Para qué se usa:** seguir dando servicio sin que nadie intervenga.
- **Qué no hace / con qué se confunde:** no es inmediato: hay unos segundos en que se envían peticiones a pods que ya no existen. Los pods perdidos salen como `Terminating` hasta que el nodo vuelve. No sirve para un StatefulSet con disco local. Tampoco si la entrada (Traefik) o el DNS (CoreDNS) tienen una sola copia.
- **Dónde y cómo se usa en mi proyecto:** `clusters/pro.yaml` (20 s para detectarlo), `chart/templates/web.yaml` (30 s para sustituir) y `k8s/traefik-pro.yaml` (un Traefik por nodo, con un **DaemonSet**: un pod en cada nodo).
- **Por qué así:** con los plazos por defecto son unos 6 minutos. Plazos demasiado cortos moverían pods por un simple corte de red.
- **Pregunta de defensa:** tengo 4 webs en 3 nodos, se cae uno y la web deja de responder. ¿Qué revisarías?

## Red

### Nodos y puertos en k3d
- **Qué es:** cada nodo es un contenedor de Docker. `server` lleva el plano de control; `agent` solo ejecuta pods. Delante, k3d añade `serverlb`, un Nginx que recibe el tráfico y lo reparte entre los nodos.
- **Para qué se usa:** tener varios nodos en un portátil y una única entrada.
- **Qué no hace / con qué se confunde:**
  - `serverlb` está **fuera** de Kubernetes. Un Service de tipo `LoadBalancer` es un objeto **de** Kubernetes: en la nube, el proveedor le crea un balanceador; en k3s lo atiende Klipper (los pods `svclb`).
  - En `-p "127.0.0.1:8080:80@loadbalancer"`, el 8080 es del PC y el 80, del clúster (donde escucha Traefik).
  - Los puertos se fijan al crear el clúster; que un Service cambie de puerto no publica nada en el PC.
- **Qué indica cada respuesta de `curl`:**

| Respuesta | Hasta dónde llegó | Qué revisar |
|---|---|---|
| Conexión rechazada | A ninguna parte | ¿Está el clúster en marcha? ¿Es ese el puerto? |
| `404 page not found` de Traefik | Al Ingress controller | Ninguna regla coincide: dominio, ruta o Ingress sin crear |
| `503` | Hay regla, pero sin pods que atiendan | Selector del Service, pods *Ready* |
| `502` | Se eligió un pod, pero la conexión falló | `targetPort`, proceso caído |
| `500` o un `404` con formato propio | A la aplicación | `kubectl logs` |

- **Dónde y cómo se usa en mi proyecto:** dev publicará el 8080 y pro, el 8081.
- **Por qué así:** se publica en `serverlb` y no en un nodo para que la entrada no dependa de uno solo. `127.0.0.1` evita que se entre desde otro equipo de la red.
- **Pregunta de defensa:** el navegador muestra `404 page not found` en texto plano. ¿El problema está en la aplicación?

### Traefik (Ingress controller)
- **Qué es:** un proxy inverso HTTP que funciona como *Ingress controller*: el programa que lee los recursos Ingress y los cumple.
- **Para qué se usa:** tener una sola entrada HTTP al clúster y enviar cada petición a la aplicación que toca según el dominio y la ruta.
- **Qué no hace / con qué se confunde:** el **Ingress** es la regla (un recurso); **Traefik** es el programa que la aplica. Sin controlador, el Ingress se crea pero no hace nada. No es `serverlb`, que está fuera de los nodos y no mira dominios ni rutas. No es un componente del plano de control: es un pod más.
- **Dónde y cómo se usa en mi proyecto:** k3s lo instala de serie con Helm, como pod en el namespace `kube-system`. Recorrido: PC → `serverlb` → nodo → Traefik → pod de la web. Hará el papel que tenía Nginx en la Práctica 2.
- **Por qué así:** ya viene instalado. Alternativa: otro controlador, desactivando Traefik al crear el clúster.
- **Pregunta de defensa:** el pod de Traefik está caído, pero los de la web están sanos. ¿Qué ve el usuario? ¿Funcionaría un `port-forward`?

### Service
- **Qué es:** una IP y un nombre fijos para un grupo de pods, elegidos por etiqueta.
- **Para qué se usa:** los pods cambian de IP al reponerse; quien los llama usa siempre el mismo nombre.

| Tipo | Accesible desde |
|---|---|
| **ClusterIP** (por defecto) | Dentro del clúster |
| **NodePort** | Un puerto alto en cada nodo |
| **LoadBalancer** | Fuera, con un balanceador externo |

- **Qué no hace / con qué se confunde:** no es un proceso ni un pod: son reglas de red que mantiene kube-proxy. No mira dominios ni rutas (eso es el Ingress). No comprueba la salud: usa el resultado de la readiness. Si el selector no coincide con ningún pod, no da error: se queda sin destinos.
- **Dónde y cómo se usa en mi proyecto:** `web` (80 → 8000) y `db` (5432), los dos ClusterIP.
- **Por qué así:** nada se expone directamente; al exterior solo se llega por el Ingress.
- **Pregunta de defensa:** los pods están listos y el Service no responde. ¿Qué dos campos revisarías?

### Ingress y fichero hosts
- **Qué es:** un recurso con reglas HTTP: «este dominio y esta ruta van a este Service». El fichero `hosts` es la lista local de nombres e IP que el sistema consulta antes que el DNS.
- **Para qué se usa:** una sola entrada para varias aplicaciones, y poder escribir `app.dev.localhost` sin comprar un dominio.
- **Qué no hace / con qué se confunde:** `hosts` solo traduce el nombre a `127.0.0.1`; no sabe de puertos ni de rutas. Quien elige el Service es Traefik, leyendo el dominio que el navegador envía en la cabecera `Host`. Por eso `localhost:8080` da `404` aunque la IP y el puerto sean los mismos. El Ingress solo entiende HTTP: PostgreSQL no podría ir por él.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/ingress.yaml`. `/sprites` va a MinIO y todo lo demás a la web. Gana la ruta más larga que coincide, no la primera escrita.
- **Por qué así:** la web y los dibujos comparten dominio, así que el navegador no necesita permisos entre dominios (CORS). De MinIO solo se expone el bucket de dibujos.
- **Límite conocido:** `/metrics` también se ve desde fuera. No contiene datos privados y el puerto solo escucha en el propio PC; en un servidor real se bloquearía.
- **Pregunta de defensa:** el Ingress existe, pero Traefik responde `404`. ¿Qué comprobarías? ¿Y si responde `503`?
- **Dudas resueltas:**
  - *¿Qué hace el comando `Add-Content ...\etc\hosts`?* Añade dos líneas al final del fichero `hosts` de Windows, sin borrar lo que había. Cada una dice «este nombre es mi propio PC» (`127.0.0.1`). En PowerShell, `` `n `` es un salto de línea. Pide administrador porque el fichero es del sistema: un programa malicioso podría usarlo para desviar una web a otra dirección.

## Almacenamiento

### StatefulSet
- **Qué es:** un controlador de pods con identidad estable: nombre fijo (`db-0`, `db-1`...) y un disco propio para cada uno.
- **Para qué se usa:** aplicaciones que guardan datos, como PostgreSQL o MinIO.

| | Deployment | StatefulSet |
|---|---|---|
| Nombre del pod | Aleatorio, cambia al reponerlo | Fijo: `db-0` vuelve a ser `db-0` |
| Disco | Compartido o ninguno | Uno por pod, con `volumeClaimTemplates` |
| Arranque y parada | A la vez | En orden (0, 1, 2...) |

- **Qué no hace / con qué se confunde:**
  - **No replica los datos.** Con `replicas: 2` habría dos PostgreSQL independientes y con datos distintos. La replicación la hace la propia base de datos o un *operator*.
  - No conserva la IP: el pod repuesto tiene otra. Lo estable es el nombre.
  - No es una copia de seguridad.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/postgres.yaml`, StatefulSet `db` de 1 réplica.
- **Por qué así:** 1 réplica porque no hay replicación configurada: PostgreSQL es un punto único de fallo, asumido. La web se conecta a través de un Service normal (ClusterIP), cuya IP no cambia. Con uno *headless* (`clusterIP: None`), el DNS da directamente la IP del pod y, al reponerlo, se sigue recibiendo la antigua unos segundos.
- **Cuándo hace falta un Service *headless*:** cuando hay que hablar con una réplica concreta (`db-0.db`), por ejemplo la principal de una base de datos replicada.
- **Pregunta de defensa:** ¿qué pasaría si subo PostgreSQL a 3 réplicas?

### Volúmenes: PVC, PV y StorageClass
- **Qué es:** el almacenamiento que sobrevive al pod.

| Pieza | Papel |
|---|---|
| **PVC** (PersistentVolumeClaim) | La petición: «quiero 1 GiB» |
| **PV** (PersistentVolume) | El disco concreto que la cumple |
| **StorageClass** | Quién crea el disco y cómo. En k3s, `local-path` |

- **Para qué se usa:** lo que se escribe en el contenedor se pierde al borrar el pod; lo que está en un PVC, no.
- **Qué no hace / con qué se confunde:**
  - `ReadWriteOnce` limita a un **nodo**, no a un pod.
  - `local-path` guarda los datos en el disco de un nodo: si se pierde el nodo, se pierden. En la nube sería un disco de red.
  - `local-path` no hace cumplir el tamaño pedido.
- **Qué se conserva y qué no:**

| Acción | ¿Y los datos? |
|---|---|
| Borrar el pod | Se conservan |
| Borrar el StatefulSet | Se conservan: el PVC no se borra con él |
| Borrar el PVC | **Se pierden** (`reclaimPolicy: Delete`) |
| Borrar el namespace o el clúster | **Se pierden** |

- **Dónde y cómo se usa en mi proyecto:** `volumeClaimTemplates` de `chart/templates/postgres.yaml` crea el PVC `datos-db-0`.
- **Por qué así:** el disco se crea solo al pedirlo (aprovisionamiento dinámico), sin definir PV a mano.
- **Pregunta de defensa:** un PVC se queda en `Pending`. ¿Qué mirarías?

### MinIO: almacenamiento de objetos
- **Qué es:** un servidor que guarda ficheros (*objetos*) en *buckets* y los sirve por HTTP con la misma API que Amazon S3.
- **Para qué se usa:** los ficheros estáticos no pasan por la web ni van dentro de su imagen.

| | Volumen (PVC) | Objetos (MinIO) |
|---|---|---|
| Se accede | Como una carpeta, montado en el pod | Por HTTP, desde cualquier sitio |
| Lo comparten varios pods | Con `ReadWriteOnce`, solo en un nodo | Sí, sin límite |

- **Qué no hace / con qué se confunde:** MinIO **no sustituye** al PVC: guarda sus objetos en uno. No es una base de datos ni una caché.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/minio.yaml` y `chart/templates/job-sprites.yaml`. El Job crea el bucket `sprites` y sube 2050 dibujos. La ruta `/sprites/25.png` es «bucket/clave», así que el Ingress la podrá enviar a MinIO sin cambiarla.
- **Por qué así:** el bucket permite **leer** un dibujo sin contraseña, pero no listar, subir ni borrar. Las credenciales van en su propio Secret, que la web no recibe porque no lo necesita (mínimo privilegio). La imagen es la de Chainguard, fijada por huella (`@sha256:`), que siempre es exactamente la misma.
- **Pregunta de defensa:** ¿por qué los dibujos no van dentro de la imagen de la web?

## Monitorización

### Métricas de la aplicación
- **Qué es:** números que la web publica en `/metrics` como texto. Prometheus los recoge cada cierto tiempo (*pull*) y guarda su evolución.

| Tipo | Qué mide | Ejemplo |
|---|---|---|
| **Counter** | Algo que solo sube | Peticiones atendidas |
| **Gauge** | Un valor que sube y baja | Memoria en uso |
| **Histogram** | Cuántos valores caen en cada tramo | Tiempo de respuesta |

- **Para qué se usa:** saber cuántas peticiones hay, cuántas fallan y cuánto tardan.
- **Qué no hace / con qué se confunde:** `/metrics` no guarda historial (lo hace Prometheus) ni explica un fallo concreto (eso son los logs). Un contador vuelve a 0 si se reinicia el pod: por eso se consulta con `rate()`, que lo tiene en cuenta, y no por su valor.
- **Dónde y cómo se usa en mi proyecto:** `http_peticiones_total` (método, ruta y código) y `http_duracion_segundos` (método y ruta), en `app/metricas.py`. Cada réplica cuenta solo lo suyo; Prometheus lee cada pod y se suma en la consulta.
- **Por qué así:** la etiqueta es la plantilla (`/runs/{run_id}`) y no la dirección real (`/runs/57`): cada combinación de etiquetas es una serie nueva, y con una por partida crecerían sin límite (*cardinalidad*). `/livez`, `/status` y `/metrics` no se cuentan, porque las comprobaciones automáticas taparían el tráfico real. Alternativa: `prometheus-fastapi-instrumentator`, más corta pero menos fácil de explicar.
- **Pregunta de defensa:** ¿por qué no se pone el identificador de la partida como etiqueta?
- **Dudas resueltas:**
  - *¿Tiene que estar todo en `main.py`?* No. Está repartido por temas (ver «Estructura de la aplicación»). Las métricas van en `app/metricas.py` y `main.py` solo las activa con `metricas.activar(app)`.

### Prometheus, Grafana y el operator
- **Qué es:** Prometheus recoge y guarda métricas; Grafana las muestra. El **operator** es un programa que configura Prometheus a partir de recursos de Kubernetes propios (**CRD**), como `ServiceMonitor`.
- **Para qué se usa:** saber cómo se comporta la aplicación sin entrar en cada pod.
- **Qué no hace / con qué se confunde:** Prometheus **va a buscar** las métricas (*pull*); las webs no se las envían. No guarda registros de texto (*logs*): para eso está Loki. `metrics-server` es otra cosa: solo da el consumo actual a `kubectl top` y al HPA, sin histórico.
- **Dónde y cómo se usa en mi proyecto:** `monitoring/values.yaml` y `chart/templates/monitorizacion.yaml`, en el namespace `monitoring` de cada clúster.
- **Por qué así:** el enunciado recomienda Helm, y este chart trae todo integrado. Se apaga lo que no se usa por la memoria del PC.
- **Pregunta de defensa:** añado una web nueva y Prometheus no la ve. ¿Qué dos sitios revisarías?
- **Dudas resueltas:**
  - *¿Cómo pruebo Prometheus?* Se abre un túnel con `kubectl --context k3d-dev -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090` y se entra en `localhost:9090`. En **Status → Target health** se ve a quién lee (`UP` o `DOWN`); en **Query** se hacen consultas, como `sum by (pod) (rate(http_peticiones_total[1m]))`; en **Alerts**, el estado de cada alerta.

### Alertas
- **Qué es:** una consulta que Prometheus repite cada 15 s; si se cumple durante el tiempo de `for`, la alerta se activa.
- **Para qué se usa:** enterarse de un problema sin mirar el panel.
- **Qué no hace / con qué se confunde:** Prometheus decide **cuándo** hay alerta; **Alertmanager** la envía (correo, chat) y agrupa las repetidas. Una alerta no arregla nada. Y no sustituye a las probes: ellas actúan solas, la alerta avisa a una persona.
- **Dónde y cómo se usa en mi proyecto:** `FaltanReplicas` y `WebCaida`, en `chart/templates/monitorizacion.yaml`.
- **Por qué así:** se compara con las réplicas **pedidas**, no con un número fijo, y sirve igual para dev y pro.
- **Pregunta de defensa:** escalo la web a 0 a propósito. ¿Qué alerta salta y cuál no?
- **Dudas resueltas:**
  - *¿Cómo puede haber alertas si no se envían a nadie?* Son dos trabajos de dos programas. Prometheus evalúa la regla y cambia el estado de la alerta (`inactive`, `pending`, `firing`); ese estado se ve en su web (`/alerts`) y en el panel de Grafana, que cuenta las que están en `firing`. Enviarla es trabajo de Alertmanager, que aquí está apagado (`alertmanager.enabled: false` en `monitoring/values.yaml`). Si nadie mira, nadie se entera.
  - *¿Qué haría falta para recibirlas?* Activar Alertmanager y configurarle un destino (*receiver*: correo, Telegram...) y una ruta (qué alertas van a cada destino), con el token en un Secret. Las reglas de alerta no cambian.

### Alertmanager
- **Qué es:** un programa aparte de Prometheus que recibe las alertas activas (`firing`) y las envía a personas.
- **Para qué se usa:** agrupar varias alertas en un solo mensaje, no repetirlo continuamente, elegir a quién va cada una, silenciarlas durante un mantenimiento y avisar cuando se resuelven.
- **Qué no hace / con qué se confunde:** no decide si hay un problema (eso lo hace Prometheus con las reglas) ni arregla nada.
- **Cómo se configura:** en `monitoring/values.yaml`, bajo `alertmanager.config`. Tiene dos partes: `receivers` (los destinos: correo, Telegram...) y `route` (qué alertas van a cada destino y cada cuánto se repiten). El token va en un Secret, no en el fichero.
- **Dónde y cómo se usa en mi proyecto:** no se usa: `alertmanager.enabled: false`. Las alertas se ven en Prometheus y Grafana.
- **Por qué así:** el enunciado pide definir una alerta, no enviarla, y hay dos clústeres en un PC. El ahorro de memoria es pequeño; también se evita gestionar otra credencial. En producción real sí haría falta.
- **Pregunta de defensa:** si Alertmanager se cae, ¿deja Prometheus de detectar problemas?
- **Dudas resueltas:**
  - *¿Pide el enunciado que la alerta llegue a Telegram?* No. Pide «definir al menos una alerta relacionada con el correcto funcionamiento del sistema». Enviarla sería una mejora voluntaria.
  - *¿Cómo se prueba una alerta?* Provocando el fallo: con `kubectl -n tracker scale statefulset db --replicas=0`, `/status` da 503, las webs dejan de estar listas y saltan `WebCaida` y `FaltanReplicas`. Con `--replicas=1` vuelve la base de datos y se resuelven. Los datos no se pierden, porque están en el volumen y no en el pod.

## Seguridad y configuración

### ConfigMap y Secret
- **Qué es:** dos recursos que guardan pares clave-valor fuera de la imagen. El ConfigMap, configuración visible; el Secret, datos sensibles.
- **Para qué se usa:** la misma imagen sirve para dev y pro: solo cambia la configuración que recibe.
- **Qué no hace / con qué se confunde:**
  - **Un Secret no está cifrado:** sus valores van en base64, que se deshace con un comando. Protege porque se le pueden poner permisos propios (RBAC) y no aparece en los manifiestos ni en `kubectl describe`.
  - En etcd se guarda sin cifrar, salvo que se active el cifrado en reposo.
  - Cambiarlos **no reinicia los pods**: las variables de entorno se leen al arrancar el contenedor. Hace falta `kubectl rollout restart`.
  - Solo los pueden usar los pods de su mismo namespace.
- **Dónde y cómo se usa en mi proyecto:** `chart/templates/configmap.yaml` (`web-config`) y el Secret `credenciales-db`, creado desde `.env.dev`, que no se sube a Git. En Git va la plantilla `.env.dev.example`.
- **Por qué así:** es sencillo y no deja contraseñas en el repositorio. Alternativas: Sealed Secrets (se sube cifrado) o External Secrets (se leen de un gestor externo), más propias de un equipo o de la nube. Subir el Secret en YAML no vale: base64 equivale a publicarlo.
- **Detalle de YAML:** los valores de un ConfigMap son texto. `"false"` necesita comillas; sin ellas es un booleano y la API lo rechaza.
- **Pregunta de defensa:** cambio la contraseña en el Secret y la web sigue usando la antigua. ¿Por qué?

## Desarrollo y automatización

### Docker Compose para desarrollar
- **Qué es:** una herramienta que arranca varios contenedores en **una** máquina a partir de un fichero YAML.
- **Para qué se usa:** programar la aplicación con PostgreSQL y Redis al lado, sin instalar nada y sin construir una imagen en cada cambio.
- **Qué no hace / con qué se confunde:** no es un orquestador de clúster. No reparte contenedores entre máquinas ni repone los que se borran. `depends_on` solo ordena el arranque: no vigila después. Kubernetes no lee este fichero.
- **Dónde y cómo se usa en mi proyecto:** `compose.yaml`, solo en local (`127.0.0.1:8000`). Los entornos dev y pro se despliegan en Kubernetes.
- **Por qué así:** el código se monta en el contenedor y Uvicorn se recarga al guardar. Alternativas: desarrollar dentro de k3d (cada cambio obliga a construir e importar la imagen) o instalar todo en el equipo.

| En Compose | En Kubernetes |
|---|---|
| Servicio (`web`) | Deployment (qué se ejecuta) + Service (nombre y dirección) |
| `environment` y `.env` | ConfigMap y Secret |
| `volumes` con nombre | PersistentVolumeClaim |
| `healthcheck` | Probes |
| `ports` | Service e Ingress |

- **Pregunta de defensa:** si ya funciona con Compose, ¿qué aporta Kubernetes?
- **Dudas resueltas:**
  - *¿Qué aporta Kubernetes frente a Compose?* Compose arranca contenedores en una máquina. Kubernetes mantiene el estado pedido en varios nodos: repone pods borrados, los reparte, actualiza sin cortes y deja de enviar tráfico a los que no están listos.
  - *¿Cómo genero contraseñas para `.env`?* Con `openssl rand -hex 16`: 16 bytes al azar escritos en hexadecimal, es decir, 32 caracteres (0-9 y a-f). Sin símbolos no hay problemas con `$`, `#` o comillas al leer el fichero. PostgreSQL solo usa `POSTGRES_PASSWORD` la primera vez, al crear el volumen: cambiarla después en `.env` no cambia la de la base de datos.

### Estructura de la aplicación
- **Qué es:** el código de la web repartido en módulos, cada uno con una responsabilidad.

| Fichero | Contenido |
|---|---|
| `main.py` | Punto de entrada: crea la aplicación y une las piezas |
| `config.py` | Variables de entorno y rutas de los datos |
| `basedatos.py` | Conexión con PostgreSQL y SQL compartido |
| `carga_inicial.py` | Tablas y catálogos. La ejecuta `preparar_db.py`, que será el Job |
| `cache.py` | Redis: lectura, invalidación y vigilancia |
| `metricas.py` | Middleware y `/metrics` |
| `rutas/` | Un fichero por grupo de endpoints; `salud.py` tiene `/livez` y `/status` |

- **Para qué se usa:** encontrar y cambiar cada cosa sin recorrer un fichero de 1.500 líneas.
- **Qué no hace / con qué se confunde:** no son microservicios. Sigue siendo una sola aplicación, una imagen y un proceso; en Kubernetes es un único Deployment.
- **Dónde y cómo se usa en mi proyecto:** cada fichero de `rutas/` crea un `APIRouter` y `main.py` lo añade con `include_router`. Los ficheros estáticos se montan al final, porque `/` recoge todo lo que no sea una ruta.
- **Por qué así:** el ConfigMap y el Secret se corresponden con `config.py`, y las probes, con `salud.py`: es fácil señalar en el código lo que usa Kubernetes.
- **Pregunta de defensa:** ¿qué cambiaría en el despliegue si cada fichero de `rutas/` fuera un microservicio?

### Lint
- **Qué es:** un programa que lee el código **sin ejecutarlo** y avisa de errores probables y descuidos: nombres sin definir, variables sin usar, imports desordenados.
- **Para qué se usa:** encontrar en segundos fallos que no necesitan arrancar nada. Por eso va antes que los tests en el pipeline.
- **Qué no hace / con qué se confunde:** no comprueba que la web funcione (eso son los tests) ni da formato al código (eso es un *formatter*). Pasar el lint no significa que el código sea correcto.
- **Dónde y cómo se usa en mi proyecto:** Ruff, configurado en `ruff.toml`. En local, `docker compose run --rm lint`; en GitHub Actions, la misma versión.
- **Por qué así:** Ruff es rápido y reúne varias herramientas (flake8, isort). Versión fijada, para que una regla nueva no rompa el pipeline sin haber tocado el código. No se aplica el formateador: cambiaría casi todos los ficheros sin aportar nada a la práctica.
- **Pregunta de defensa:** el lint pasa y los tests fallan. ¿Es posible? ¿Y al revés?

### GitHub Actions
- **Qué es:** el servicio de GitHub que ejecuta tareas cuando pasa algo en el repositorio, como un `push`.

| Palabra | Significado |
|---|---|
| **Workflow** | El fichero YAML completo, en `.github/workflows/` |
| **Evento** (`on`) | Lo que lo pone en marcha |
| **Job** | Grupo de pasos en una máquina propia. Los jobs van en paralelo, salvo que uno use `needs` |
| **Step** | Un comando (`run`) o una acción ya hecha (`uses`) |
| **Runner** | La máquina que ejecuta el job. Nueva y vacía cada vez |

- **Para qué se usa:** integración continua (CI): comprobar cada cambio siempre igual, sin depender de que alguien se acuerde.
- **Qué no hace / con qué se confunde:** no impide el `push`: comprueba **después** de que el código llegue. Para bloquear una fusión hacen falta reglas de protección de rama. Los jobs no comparten ficheros: cada uno descarga el código. Un runner de GitHub no puede entrar en un clúster k3d de mi PC; por eso el deploy es simulado.
- **Dónde y cómo se usa en mi proyecto:** `.github/workflows/ci.yaml`: primero el lint y, si pasa, los tests.
- **Por qué así:** se usa el mismo Compose que en local, así que se comprueba lo mismo en los dos sitios. Alternativa: `services:` de GitHub Actions, que arranca PostgreSQL y Redis pero obliga a repetir su configuración en el workflow. Las contraseñas salen de `.env.example`: son de ejemplo y la base de datos desaparece al acabar.
- **Pregunta de defensa:** ¿por qué el job de los tests vuelve a descargar el código si el del lint ya lo hizo?
