# Kubernetes from the inside

Kubernetes ("K8s": K, eight letters, s) seems huge, but it's built from *one* idea, repeated about thirty times: **write down what should be; a loop compares it with what is, and does the next small step.** If you see this loop everywhere, the rest is vocabulary.

First read [containers](../os/containers.md) and [cloud](cloud.md). A container is an ordinary process with restricted view and limits.

## The parts

```text
            kubectl, CI
                │
           API server ───── etcd   (the only memory; replicated with Raft)
          ┌─────┼──────────────┐
   scheduler  controllers     kubelet on each node ── container runtime
   (where?)   (what's missing?)  (start, watch, report)
```

Everybody talks *only* to the API server, nobody directly to anybody else. It's a database with rules and the possibility of being notified of changes (**watch**).

What happens at `kubectl apply` for a deployment with 3 replicas?

1. API server: check, store in etcd. *Finished.* The command returns, and nothing is running yet.
2. **Deployment controller** sees a deployment without a ReplicaSet → creates one.
3. **ReplicaSet controller** sees "should 3, is 0" → creates 3 pod objects, still without a place.
4. **Scheduler** sees pods without a node → chooses, writes the node's name into them.
5. **Kubelet** there sees a pod for itself → fetches the image, starts it, reports "running".
6. **Endpoint controller** sees ready pods → enters their addresses for the service.

Steps 2 to 6 are five loops which know nothing of one another. If one fails, it goes on where it was after a restart, because the state lies in etcd.

```python
import itertools

class Cluster:
    def __init__(self, nodes):
        self.free, self.sets, self.pods, self.number = dict(nodes), {}, {}, itertools.count(1)
        self.size = dict(nodes)
    def replicaset(self):
        for name, spec in self.sets.items():
            mine = [p for p, v in self.pods.items() if v["set"] == name]
            for _ in range(spec["replicas"] - len(mine)):
                self.pods[f"{name}-{next(self.number)}"] = {"set": name, "cpu": spec["cpu"], "node": None}
            for p in mine[spec["replicas"]:]: self.kill(p)
    def scheduler(self):
        for name, p in self.pods.items():
            if p["node"]: continue
            fits = [n for n, f in self.free.items() if f >= p["cpu"]]                                  # filter
            if not fits: continue                                                                     # stays pending
            same = lambda n: sum(q["node"] == n and q["set"] == p["set"] for q in self.pods.values())
            p["node"] = min(fits, key=lambda n: (same(n), -self.free[n]))                             # score: spread out
            self.free[p["node"]] -= p["cpu"]
    def kill(self, name):
        p = self.pods.pop(name)
        if p["node"] in self.free: self.free[p["node"]] += p["cpu"]
    def node_dies(self, node):
        del self.free[node]
        for name in [n for n, p in self.pods.items() if p["node"] == node]: self.kill(name)
    def step(self, what):
        self.replicaset(); self.scheduler()
        print(f"{what:<22}", ", ".join(f"{n}@{p['node'] or 'PENDING'}" for n, p in self.pods.items()))

c = Cluster({"n1": 2000, "n2": 2000, "n3": 2000})                    # thousandths of a core
c.sets["web"] = {"replicas": 3, "cpu": 800}; c.step("web x3")
c.sets["db"] = {"replicas": 1, "cpu": 1500}; c.step("db needs 1500m")
c.sets["web"]["replicas"] = 2;               c.step("web x2")
c.node_dies("n2");                           c.step("node n2 dies")
c.node_dies("n3");                           c.step("node n3 dies")
```

```output
web x3                 web-1@n1, web-2@n2, web-3@n3
db needs 1500m         web-1@n1, web-2@n2, web-3@n3, db-4@PENDING
web x2                 web-1@n1, web-2@n2, db-4@n3
node n2 dies           web-1@n1, db-4@n3, web-5@n1
node n3 dies           web-1@n1, web-5@n1, db-6@PENDING
```

See what happens to `db`: every node has free capacity, but no *single* one enough. It stays **pending**, though the cluster as a whole looks half empty.

## What you write

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: web }
spec:
  replicas: 3
  selector: { matchLabels: { app: web } }
  template:
    metadata: { labels: { app: web } }
    spec:
      containers:
        - name: web
          image: registry.example/web:1.4.2      # never :latest
          ports: [{ containerPort: 8080 }]
          resources:
            requests: { cpu: 200m, memory: 256Mi }
            limits: { memory: 256Mi }
          readinessProbe: { httpGet: { path: /ready, port: 8080 } }
---
apiVersion: v1
kind: Service
metadata: { name: web }
spec:
  selector: { app: web }
  ports: [{ port: 80, targetPort: 8080 }]
```

**Labels** hold it together: the service doesn't know the deployment. It looks for pods with `app: web`. A typing error here = service without targets, without an error message.

**Requests** are for the scheduler: this much is *reserved*. **Limits** are enforced: above the memory limit it's killed (**OOMKilled**); above the CPU limit it's slowed down, visible as strange pauses. Common advice: set requests for both, a limit for memory, and none for CPU. (This is disputed in shared clusters.)

**Probes**: *readiness* = "send me traffic". *Liveness* = "if not, restart me". A liveness probe that asks the database is a classic: the database hiccups, and *all* your pods restart.

## Networking

Each pod gets its own IP address, and any can reach any other directly, without NAT. A plugin (**CNI**: Cilium, Calico) provides this.

Pods come and go, so there is the **service**: a virtual address behind which no machine stands. On each node, rules in the kernel (iptables, IPVS, eBPF) rewrite it to one of the ready pods. In DNS: `web.shop.svc.cluster.local`.

From outside: service type `LoadBalancer`, or **Ingress / Gateway API**: one entrance for many host names, incl. TLS.

By default, *everyone may talk to everyone*. **NetworkPolicy** restricts it; use it.

## Storage and state

A pod's disk disappears with it. **PersistentVolumeClaim**: "I need 20 GB", and the cluster gets a disk. **StatefulSet**: fixed names (`db-0`, `db-1`), own disk each, started in order.

Databases in Kubernetes? Possible, with a good **operator** (a controller which knows how to do backups and failover for *this* database). If a managed one is available, usually take that.

## Extending

**Custom resource definitions** (CRD) teach the API server new kinds, and your own controller supplies the loop. That's how `cert-manager` (`kind: Certificate`), databases and Argo CD work. This extensibility, more than containers, is why Kubernetes won.

**Helm**: packages with templates and values. **Kustomize**: a base plus differences, without templates.

## If it doesn't run

Always in this order:

```bash
kubectl get pods
kubectl describe pod web-7d4b9-x2x1     # the events at the bottom say nearly everything
kubectl logs web-7d4b9-x2x1 --previous  # of the crashed one
kubectl get events --sort-by=.lastTimestamp
```

| Status | Usually |
|---|---|
| `Pending` | requests too large; no matching node; disk not available |
| `ImagePullBackOff` | name misspelt, or no access to the registry |
| `CrashLoopBackOff` | *your program* ends. Logs! Configuration missing? |
| `OOMKilled` | memory limit too low, or a leak |
| `Running`, but `0/1` ready | readiness probe fails |
| All green, service doesn't answer | labels don't match, wrong `targetPort`, NetworkPolicy |
| `Terminating` for ever | node gone, or a *finalizer* is waiting |

Last cause, often the first suspected: DNS in the cluster.

## Updating without interruption

**Rolling update**: start new ones, wait for readiness, stop old ones. Three things must be right: the readiness probe is honest; the program finishes its current requests on `SIGTERM` (and waits a few seconds *before* it stops accepting, because the removal from the service takes time to spread); the database copes with both versions at once (**expand/contract**).

**PodDisruptionBudget**: "never fewer than 2 when nodes are being maintained". **Autoscaling**: HPA (more pods), VPA (larger ones), Cluster Autoscaler or Karpenter (more nodes).

## Security

Not as `root`, read-only file system, no additional capabilities. RBAC for people *and* programs. **Secrets** are only base64 by default, *not* encrypted: switch on encryption in etcd, or use an external store. Whoever may start pods can usually read every secret in the namespace.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Control plane, etcd | Administration; its database |
| Reconciliation, controller | Bringing into line; the loop that does it |
| Pod, ReplicaSet, Deployment | Smallest unit; n of them; with updates |
| Service, Ingress, Gateway | Stable address; entrance from outside |
| Kubelet, kube-proxy, CNI, CSI | Agent on the node; address rewriting; network and disk plugins |
| Label, selector | Tag; search for it |
| Requests, limits | Reserved; maximum |
| Taint, toleration, affinity | Node repels; pod puts up with it; preferences |
| CRD, operator | Own kind; controller for it |
| HPA, PDB | Automatic number; minimum during maintenance |
| DaemonSet | One on each node (logs, network) |
| Helm chart, manifest | Package; YAML file |

## Exercises

1. In the program, place `db` first and then `web`. Does it end differently? What does this say about scheduling?
2. Install `kind` or `k3d`. Run the YAML above with an image of your own. Then break it in four ways from the table, and find each by its symptoms.
3. Delete a pod, then the ReplicaSet, then the deployment. Explain each time what comes back.

<details><summary>Answers</summary>

1. The order matters: it's bin packing (NP-hard) and decided one at a time. That's why there's preemption (more important pods push others out) and *descheduler*.
3. Pod: comes back (ReplicaSet). ReplicaSet: comes back (deployment). Deployment: everything is gone, since nobody wants it any more.

</details>

## Going deeper

- "Kubernetes the Hard Way", Kelsey Hightower: build one by hand.
- *Kubernetes in Action*, Marko Lukša. The best book on it.
- learnk8s.io and "A visual guide on troubleshooting Kubernetes deployments".
- "Borg, Omega, and Kubernetes", Burns et al.: where the ideas came from.
