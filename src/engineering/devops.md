# DevOps in practice

Once there were two departments. **Development** was rewarded for change, and **operations** for nothing changing. They threw software over a wall at one another, and both were right. **DevOps** is the insight that this is *one* job: the people who build it also run it, and what's done by hand is automated.

It isn't a tool, and strictly speaking not a job title either, although there are adverts for it. The related words: **SRE** (Google's version, with error budgets and software methods), **platform engineering** (a team builds the paved road for the others).

## Four numbers

Research over many years (DORA, book *Accelerate*) found four that go with good organisations:

| | Good teams |
|---|---|
| **Deployment frequency** | several times a day |
| **Lead time**: from commit to production | under a day |
| **Change failure rate** | few percent |
| **Time to restore** | under an hour |

The surprise: speed and stability do *not* contradict each other. Teams that deliver often deliver small changes, and small things are easy to understand and take back.

## One change, from beginning to end

1. **Branch**, a few hours old. Tests run locally.
2. **Pull request**. The CI runs lint, build, tests and a security scan, in under 10 minutes. A person reads it.
3. **Merge.** *One* artefact is built (container image), named after the commit, and signed. This exact one goes through all environments.
4. **Staging**: it is deployed there automatically, and a few smoke tests run.
5. **Production, 1%** (canary): a few users get the new version. Compare the error rate and latency with the old version, automatically.
6. 10%, 50%, 100%. Or back, in seconds.
7. The feature is still off (**feature flag**). It's switched on for staff, then for everybody. The flag is deleted after two weeks.
8. **Watch** for a while. The person who wrote it does this.

## Ways of delivering

| | How | Price |
|---|---|---|
| **Recreate** | stop old, start new | downtime |
| **Rolling** | one after another | both versions at once |
| **Blue–green** | build a complete second one, switch over | twice the machines, for a while |
| **Canary** | a small share first | needs good measuring |
| **Shadow** | copy of the traffic, answer thrown away | effects must be suppressed |

How do you decide whether the canary is worse, or just unlucky?

```python
import math, random
random.seed(3)

def worse(old_errors, old_n, new_errors, new_n):
    """How surprising would this difference be if both were equally good? (one-sided, normal approximation)"""
    p = (old_errors + new_errors) / (old_n + new_n)
    spread = math.sqrt(p * (1 - p) * (1 / old_n + 1 / new_n)) or 1e-9
    z = (new_errors / new_n - old_errors / old_n) / spread
    return 0.5 * math.erfc(z / math.sqrt(2))

def rollout(new_rate, old_rate=0.005, traffic=100_000):
    for share in (0.01, 0.05, 0.25):
        n_new, n_old = int(traffic * share), int(traffic * (1 - share))
        e_new = sum(random.random() < new_rate for _ in range(n_new))
        e_old = sum(random.random() < old_rate for _ in range(n_old))
        p = worse(e_old, n_old, e_new, n_new)
        if p < 0.001: return f"rolled back at {share:.0%}: {e_new / n_new:.2%} against {e_old / n_old:.2%} errors, {e_new} users affected"
    return "goes to 100%"

for rate in (0.005, 0.009, 0.03): print(f"true error rate {rate:.1%}: {rollout(rate)}")
```

```output
true error rate 0.5%: goes to 100%
true error rate 0.9%: rolled back at 5%: 0.84% against 0.51% errors, 42 users affected
true error rate 3.0%: rolled back at 1%: 2.50% against 0.45% errors, 25 users affected
```

A serious bug is noticed at 1%, a slight one only with more traffic. With 50 requests a day, a canary says *nothing*, and you need other protection.

## Configuration: three tools, three jobs

- **Terraform/OpenTofu**: *creates* machines, networks, databases ([cloud](cloud.md)).
- **Ansible**: *sets up* existing machines over SSH. No agent needed.
- **Kubernetes, GitOps**: *runs* applications.

```yaml
- hosts: web
  become: true
  tasks:
    - name: nginx is installed
      ansible.builtin.package: { name: nginx, state: present }
    - name: configuration is up to date
      ansible.builtin.template: { src: nginx.conf.j2, dest: /etc/nginx/nginx.conf, validate: "nginx -t -c %s" }
      notify: reload nginx
  handlers:
    - name: reload nginx
      ansible.builtin.service: { name: nginx, state: reloaded }
```

It describes *states* ("is installed"), not commands. So you can run it as often as you like. The older ones, Puppet and Chef, have an agent on each machine.

If you build images and exchange machines instead (**immutable**), you need much less of it. **Packer** makes such images. **NixOS** describes the entire system in one file.

**GitOps** (Argo CD, Flux): Git holds the wanted state, and a controller *in* the cluster pulls it. CI needs no access to production, every change has an author, and "back" is `git revert`.

**Secrets** never in Git in plain text: Vault, the cloud's secret manager, or encrypted with SOPS.

## Seeing what happens

From [observability](../backend/observability.md): metrics, logs, traces. In detail about the third, since it's the least familiar. **Distributed tracing** follows *one* request through all services. Each work step is a **span** with a beginning, end and parent. The trace number travels along in a header (`traceparent`). **OpenTelemetry** is the common standard for all three.

```python
spans = [  # name, parent, start, end in ms
    ("GET /checkout", None, 0, 480), ("auth", "GET /checkout", 5, 25), ("load cart", "GET /checkout", 30, 330),
    ("SELECT item 1", "load cart", 35, 130), ("SELECT item 2", "load cart", 135, 228), ("SELECT item 3", "load cart", 232, 325),
    ("charge card", "GET /checkout", 335, 470),
]
def show(name, depth=0):
    _, _, a, b = next(s for s in spans if s[0] == name)
    children = [s for s in spans if s[1] == name]
    own = (b - a) - sum(e - s for _, _, s, e in children)
    print(f"{'  ' * depth + name:<20}{' ' * (a // 12)}{'█' * max(1, (b - a) // 12)} {b - a} ms, of which own {own}")
    for c in children: show(c[0], depth + 1)
show("GET /checkout")
```

```output
GET /checkout       ████████████████████████████████████████ 480 ms, of which own 25
  auth              █ 20 ms, of which own 20
  load cart           █████████████████████████ 300 ms, of which own 19
    SELECT item 1     ███████ 95 ms, of which own 95
    SELECT item 2              ███████ 93 ms, of which own 93
    SELECT item 3                      ███████ 93 ms, of which own 93
  charge card                                  ███████████ 135 ms, of which own 135
```

You see it at once: three queries *one after another*, an N+1. No log would have shown it so clearly.

## When it burns

Somebody is **on call**. The pager rings at 3 a.m.:

1. **Acknowledge.** Somebody is looking after it.
2. **How bad is it?** The severity goes from SEV1 (everything down) to SEV4.
3. **Stop the damage, don't look for the cause.** What was changed last? Take it back. Or switch off the feature flag, or send the traffic elsewhere. You can understand it *later*.
4. With a large one, distribute roles: **incident commander** (leads, doesn't type), technician, communication. One channel, with times.
5. **Status page**: honest, early, regular. "We're looking into it" is better than silence.
6. Afterwards the **postmortem**, blameless: timeline, effects, causes (plural), what went *well*, measures with a name and date.

**Five whys**: The site was down. Why? The disk was full. Why? Logs weren't rotated. Why? It was a new server without the standard setup. Why? It had been created by hand. → *There* is something to improve. Don't stop at "Tim made a mistake": human error is where the question begins. Why was that mistake so easy to make?

A **runbook** per alarm: what does it mean, what do I look at, what do I do? If the steps are always the same, make a program out of it.

Healthy: at most one or two incidents per shift, and every alarm needs an action. **Alarm fatigue** is dangerous: anyone who is woken 40 times for nothing sleeps through the 41st.

## Toil

**Toil**: manual, repeated, grows with the size, leaves nothing lasting. Google limits it to 50% of the time. Automate in stages: write down → script → button → by itself. The first stage already brings half.

## Shift left

Do things earlier, where they're cheap: security checks in the pull request (**DevSecOps**: dependencies, secrets, images), costs in the Terraform plan, accessibility in the component test.

## Beginning

A small team needs: Git, CI with tests, one command to deploy, one to go back, backups that have been *restored for practice*, five alarms, and a page with "what to do if". That's better than a Kubernetes that nobody understands.

## Jargon you can now read

| Term | Meaning |
|---|---|
| DevOps, SRE, platform engineering | Together; with software methods; building the common road |
| DORA metrics | The four numbers |
| Blue–green, canary, shadow | Switching over; small share; copied traffic |
| Artefact, promotion | Finished result; on to the next environment |
| GitOps | Git is the wanted state |
| Playbook (Ansible), runbook | Description of states; instructions for an alarm |
| Span, trace | One step; all steps of a request |
| On call, pager, SEV1 | On duty; alarm; highest level |
| MTTR, MTTD | Time to repair; to notice |
| Toil | Repeated manual work without lasting value |
| Golden path | Recommended, well-supported way |
| Rollback, roll forward | Back; fix it with a new version |

## Exercises

1. For your current project: what are the four numbers? Which one would be easiest to improve?
2. The canary program tests three times. Why is the threshold 0.001 rather than 0.05?
3. Write a runbook for "disk 90% full".
4. When is rolling back *not* possible?

<details><summary>Answers</summary>

2. You look several times and deploy every day. At 5%, every seventh good version would be stopped (1 − 0.95³ = 14%).
4. If the database has been changed irreversibly, or data in a new format have already been written that the old version can't read. That is why you use expand/contract.

</details>

## Going deeper

- *The Phoenix Project*, Kim, Behr and Spafford: a novel about it. Reads itself.
- *Accelerate*, Forsgren, Humble and Kim: the research.
- Google's SRE books, free online. *Incident Management for Operations*, Schnepp et al.
- "How Complex Systems Fail", Richard Cook. Four pages, one of the best texts in this whole book.
