# Conceptos para estudiar: Práctica 3

## Índice

- **Arquitectura de Kubernetes**
  - [Las herramientas: Docker, k3d, kubectl y Helm](#las-herramientas-docker-k3d-kubectl-y-helm)
  - [Kubeconfig y contextos](#kubeconfig-y-contextos)
  - [Diferencia de versiones entre kubectl y el clúster](#diferencia-de-versiones-entre-kubectl-y-el-clúster)
  - [Estado deseado y ciclo de control](#estado-deseado-y-ciclo-de-control)
  - [Componentes de un clúster](#componentes-de-un-clúster)
  - [De `kubectl apply` al pod en marcha](#de-kubectl-apply-al-pod-en-marcha)
  - [Leer `kubectl describe pod`](#leer-kubectl-describe-pod)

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
