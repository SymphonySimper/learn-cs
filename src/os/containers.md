# Containers and virtual machines

"It works on my machine." "Then we will ship your machine." That joke describes containers quite well. They solve isolation and packaging, and they are often confused with virtual machines, which are something else entirely.

## Virtual machines

A **virtual machine** (VM) is a computer simulated in software, on which a complete operating system runs with its own kernel. The program that manages them is a **hypervisor**.

- **Type 1** runs directly on the hardware: Xen, Hyper-V, VMware ESXi. Linux with **KVM** is the kernel acting as one.
- **Type 2** runs as a program in a normal system: VirtualBox.

How can this be fast? Most instructions run directly on the CPU. Only privileged ones, such as changing the page tables, must be caught (**trap and emulate**). Modern CPUs have a special guest mode for it (Intel VT-x, AMD-V) and can translate addresses twice in hardware (guest virtual → guest physical → real). Devices are imitated, or offered through a simplified interface that the guest knows about (**virtio**, paravirtualisation).

Compute costs a few percent. Each VM needs its own kernel and memory.

This is the foundation of the cloud: one physical server, divided among customers who do not trust each other.

## Containers

A container is **not** a small VM. It is an ordinary process (or several) to which the kernel shows a restricted view. On Linux, two features do that:

**Namespaces** limit what a process can *see*:

| Namespace | Own view of |
|---|---|
| pid | processes: the first one inside has PID 1 |
| mnt | the file system |
| net | network interfaces, ports |
| uts | the host name |
| user | user IDs: root inside, nobody special outside |
| ipc, cgroup | shared memory, control groups |

**Control groups** (cgroups) limit what it can *use*: CPU, memory, I/O.

You can build one without Docker:

```bash
unshare --user --map-root-user --pid --fork --mount-proc bash
```

In this shell, `ps aux` shows only two processes, and you seem to be root. Yet you are still an ordinary process on the same kernel.

| | VM | Container |
|---|---|---|
| Kernel | its own | shared with the host |
| Start | seconds (micro-VMs: 0.1 s) | milliseconds |
| Overhead | memory for a whole system | nearly none |
| Isolation | strong: small interface | weaker: 300+ system calls into one kernel |
| Runs another OS | yes | no |

On a Mac or on Windows, Docker runs a Linux VM in the background, because Linux containers need a Linux kernel.

**Security.** A bug in the kernel can let a process out of its container. So providers that run strangers' code put a VM around it: Firecracker (AWS Lambda), Kata, or gVisor, which answers the system calls itself. Additional layers: **seccomp** (a filter for system calls), dropped **capabilities** (parts of root's power), and not running as root inside.

## Images

The other half of Docker's success is packaging. An **image** is a file system with everything the program needs, except the kernel. It consists of **layers**, one per build step:

```dockerfile
FROM debian:12-slim
RUN apt-get update && apt-get install -y libpq5
COPY target/release/server /usr/local/bin/server
USER 1000
CMD ["server"]
```

Each layer is an archive of the changed files, named by the hash of its content. Ten images on the same base store and load it only once. An **overlay file system** stacks the layers and puts a writable one on top. Changing a file copies it up first: copy-on-write, once more. When the container is removed, that top layer goes away. So data belongs in **volumes**.

Rules that follow from the layers:

- Put what changes rarely at the top, and your code last, so that the build cache helps.
- Deleting a file in a later layer does not make the image smaller, and *does not remove a secret*.
- Use **multi-stage builds**: compile in one image, and copy only the result into a small one.
- Name exact versions or digests. `latest` is a moving target.

The formats are standardised (**OCI**), so images built by Docker run under Podman, containerd or Kubernetes.

**PID 1 has duties.** The first process in a container must collect zombies and gets no default signal handling. If your program ignores `SIGTERM`, each stop takes ten seconds and then kills it. A tiny init such as `tini` helps.

## Orchestration

With hundreds of containers on dozens of machines, somebody must decide what runs where, restart what crashes, and connect everything. **Kubernetes** does this. Its key idea is **declarative**: you describe the wanted state ("three copies of this image"), and controllers compare it again and again with reality and act on the difference (a **reconciliation loop**).

- A **pod** is one or more containers that share a network and run together.
- A **deployment** keeps n copies alive and replaces them step by step on updates.
- A **service** gives them one stable address.
- A **node** is a machine.

It is powerful and complicated. For a few services, one machine with Docker Compose or systemd is easier to run.

## Other ways to isolate

- **WebAssembly**: a sandboxed instruction set, starting in microseconds.
- **Language isolates**: many customers in one V8 engine (Cloudflare Workers).
- **Unikernels**: program and kernel library in one image, without processes.
- **Nix**: no isolation at run time, but reproducible packages, by giving each its own path that contains a hash.
- **chroot** and **BSD jails**: the ancestors.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Hypervisor | The program that runs virtual machines |
| Host, guest | The real system; the one inside |
| Namespace, cgroup | Limits what is seen; limits what is used |
| Image, layer, registry | The package; its parts; the place where images are stored |
| OCI | The standard for images and runtimes |
| Pod, node | Containers running together; a machine |
| Sidecar | A helper container next to the main one |
| Noisy neighbour | Another tenant who takes your share |
| Cold start | The delay until something not yet running is ready |

## Exercises

1. In a container, `uname -r` shows the version of the host. Why?
2. A build copies `.env` into the image, uses it, and deletes it in the next step. Is the secret safe?
3. Why does each small change to your code reinstall all dependencies, and how do you order the Dockerfile to avoid it?
4. A Java or Node program in a container limited to 512 MB is killed again and again. What might be wrong?

<details><summary>Answers</summary>

1. There is only one kernel.
2. No. It is still in the earlier layer, and anybody with the image can read it. Use build secrets.
3. Copying all the code comes before the install step, so any change invalidates its cache. Copy only the lock file first, install, and then copy the rest.
4. The runtime may size its heap by the memory of the host, not by the limit. Newer versions respect cgroups. Otherwise set the heap size yourself.

</details>

## Going deeper

- "Containers from Scratch", a talk by Liz Rice: a container in about 100 lines of Go.
- *Kubernetes: Up and Running*, Burns, Beda, Hightower and Evenson.
- "Firecracker: Lightweight Virtualization for Serverless Applications" (paper).
