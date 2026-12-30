# Fase 0: preparación

## Dónde estamos

Repositorio público creado, herramientas instaladas en WSL y teoría básica del clúster vista con experimentos. Todavía no hay nada de la práctica desplegado en Kubernetes.

## Mapa

```mermaid
flowchart LR
  PC["PC: localhost:8080"] --> LB["serverlb (fuera de Kubernetes)"]
  subgraph Clúster k3d
    LB --> T["Traefik (Ingress controller)"]
    T -. "falta: Ingress y Service" .-> W["pods de la web"]
  end
```

## Qué hicimos y por qué

- **Repositorio (0.1):** nuevo, con la aplicación, los tests y los dibujos de la Práctica 2. Las prácticas anteriores no se tocan.
- **Herramientas (0.2):** Docker, `kubectl`, k3d, Helm y `make`, todo en Ubuntu (WSL).
- **Teoría (0.3):** ciclo de control, componentes y recorrido de un pod, comprobados borrando un pod y creando dos que fallan a propósito.
- **Clúster de ensayo (0.4):** un server y dos agents, para ver los nodos, la entrada publicada y la memoria. Ya está borrado.

## Decisiones clave

| Decisión | Motivo |
|---|---|
| Trabajar en WSL | El Makefile y los scripts son de Bash |
| dev con 1 nodo y pro con 3 | Los tres nodos ocuparon algo más de 1 GB sin aplicación; hay unos 6,6 GB libres. En pro se podrá enseñar la caída de un nodo |
| API del clúster solo en `127.0.0.1` | k3d la publica en `0.0.0.0` si no se indica otra cosa |
| Practicar Service, PDB y vaciado de nodos con la propia aplicación | Se aprende lo mismo y el trabajo queda en la práctica |

## Qué demostramos

- Al borrar un pod, el ReplicaSet crea otro **nuevo** (otro nombre y otra IP).
- Un pod que no cabe se queda en `Pending`, sin nodo. Con una imagen inexistente sí tiene nodo, pero acaba en `ImagePullBackOff`.
- Un clúster sin Ingress responde `404 page not found`: contesta Traefik, no la aplicación.

## Tropiezos

- `k3d cluster create` falla si ya existe un clúster con ese nombre: comprobarlo antes con `k3d cluster list`.

## Preguntas de defensa

- **¿Quién repone un pod borrado?** El controlador de ReplicaSet, que ve menos pods de los deseados. El scheduler solo elige el nodo y el kubelet lo arranca.
- **¿Quién reinicia un contenedor que se cae?** El kubelet de su nodo, dentro del mismo pod.
- **¿Es lo mismo `serverlb` que un Service `LoadBalancer`?** No. El primero es un contenedor de k3d, fuera del clúster; el segundo es un objeto de Kubernetes.

## Qué viene ahora

Fase 1: aplicación en local, endpoints de salud y métricas, tests y pipeline.
