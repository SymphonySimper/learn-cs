# Cloud and infrastructure as code

"The cloud is just someone else's computer." True, and yet not all: it's someone else's computer that you can get with a program in 30 seconds and give back an hour later.

## What you rent

| Level | You look after | Example |
|---|---|---|
| **IaaS** | operating system upwards | EC2, Hetzner |
| **Containers** | image | Kubernetes, Cloud Run, Fly |
| **PaaS** | code | Heroku, Render |
| **Serverless** | functions | Lambda, Workers |
| **SaaS** | nothing | GitHub, Stripe |

Further up: less work, less control, more dependence, and with constant load usually more expensive.

## The building blocks

The three large providers (AWS, Azure, GCP) have hundreds of services, but it always comes down to these:

- **Compute**: virtual machines, containers, functions.
- **Object storage** (S3): huge, cheap, 11 nines of durability. `PUT`/`GET` of whole objects. Nearly everything else is built on it.
- **Block storage** (EBS): a virtual disk over the network.
- **Managed databases**: backups and failover included. They are mostly worth their money.
- **Network** (VPC): private address ranges, public and private subnets, firewall rules (*security groups*), load balancers.
- **IAM**: who may do what? The most important and least loved. Roles instead of permanent keys, only the necessary rights.
- **Queue, cache, DNS, CDN, secrets, logs.**

A **region** is a place on the Earth. An **availability zone** is a separate data centre within it, 1–2 ms away from the others. The usual protection is to spread the system over three zones.

## Infrastructure as code

Clicking things together in a web interface: nobody knows afterwards what is there or why. So describe it in files, in Git, with review.

**Declarative**: you say *what* there should be, and the tool compares with what *is*, and calculates the steps. (Tools for this are Terraform/OpenTofu, Pulumi and CloudFormation.)

```python
def plan(desired, actual):
    for name in desired:
        if name not in actual: yield "create", name, desired[name]
        elif desired[name] != actual[name]:
            fixed = desired[name].get("region") != actual[name].get("region")          # can't be changed in place
            yield ("REPLACE" if fixed else "update"), name, desired[name]
    for name in actual:
        if name not in desired: yield "DELETE", name, None

def apply(desired, actual):
    for action, name, spec in list(plan(desired, actual)):
        print(f"  {action} {name}")
        if spec is None: del actual[name]
        else: actual[name] = dict(spec)

actual = {}
wanted = {"web": {"size": "small", "region": "north"}, "db": {"size": "large", "region": "north"}}
print("first run");  apply(wanted, actual)
print("second run"); apply(wanted, actual)
actual["web"]["size"] = "huge";  print("someone clicked around");  apply(wanted, actual)
wanted["db"]["region"] = "south"; print("database moves"); print("  plan:", [(a, n) for a, n, _ in plan(wanted, actual)])
```

```output
first run
  create web
  create db
second run
someone clicked around
  update web
database moves
  plan: [('REPLACE', 'db')]
```

Run twice, nothing happens the second time: **idempotent**. The last line is a lesson for life: "REPLACE db" means *delete, and create a new, empty one*. **Always read the plan before applying it.**

**State**: the tool remembers what belongs to it. Store it centrally, with a lock. **Drift**: somebody clicked by hand.

## Kubernetes

The same idea, but as a *continuously running loop*: "there should be three" → counts two → starts one. It never stops. (**Reconciliation**.)

- **Pod**: one or a few containers that live together. Dies, and is replaced, never repaired.
- **Deployment**: "run three of these, and replace them gradually".
- **Service**: a fixed name and address in front of changing pods.
- **Ingress / Gateway**: the way in from outside.
- **ConfigMap, Secret**, **StatefulSet** (with identity and disk), **Job**, **Namespace**.
- **Requests and limits**: how much CPU and memory is planned, and how much is the maximum. Too much memory: killed.
- **Liveness** asks "is it alive?" If not, the container is restarted. **Readiness** asks "is it ready?" If not, it gets no traffic.

**Do you need it?** For many teams with many services, it's a good common platform. For one app and three people, you don't. A VM with systemd or Compose carries further than you'd think.

## Pets and cattle

Do you have servers with names that you look after, or numbered ones that you replace? **Immutable infrastructure** means that you never change a running server. You build a new image, and exchange the server. Then nobody has to ask "what happened on this machine in the last two years?" any more.

**GitOps**: the state in Git *is* the desired one. A controller brings the cluster there.

## Costs

The most frequent surprises: **traffic outwards** (*egress*), things forgotten, logs, over-large machines, traffic between zones, a function that calls itself.

- Set a **budget alarm** first. Do this before everything else.
- Tag everything with its owner.
- Permanent load: reserved (−30–60%) or your own servers. Use **spot** machines (−70–90%) for work that may be interrupted.
- Rule of thumb: at constant high load, renting plain servers costs a fraction. You're paying for flexibility and for services.
- **FinOps**: each bill item gets an owner (labels!), each team sees its costs, alarms at unusual rises. Order of savings: switch off what nobody uses → make it smaller → commit for 1–3 years → rebuild.

## Security

- **Shared responsibility**: they protect the data centre, and you protect your configuration. Almost all "cloud hacks" are open buckets and leaked keys.
- No long-lived keys. OIDC from CI, roles for machines.
- Separate accounts for test and production.
- Log every action (CloudTrail).
- Protect the root account with a hardware key, and then lock the key away.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Region, AZ | Place; independent data centre there |
| VPC, subnet, security group | Private network; part; firewall |
| Egress | Outgoing traffic (costs money) |
| Autoscaling, scale to zero | Quantity follows load; down to nothing |
| Provisioning | Setting up resources |
| Drift, state | Deviation; stored knowledge |
| Declarative, reconciliation | What instead of how; bringing into line |
| Control plane, data plane | Administers; does the work |
| Sidecar, operator | Assistant container; program that runs an application |
| Spot, reserved | Interruptible; committed |
| Vendor lock-in | Difficult to leave |

## Exercises

1. In the program, add `prevent_destroy`, which makes the plan fail.
2. Rent the smallest VM, set up a website on it using only files in Git, delete it, and bring it back with one command.
3. Estimate: 10 TB of traffic a month at 9 cents per GB. And at a provider with 20 TB included?

<details><summary>Answers</summary>

3. 900 dollars; 0.

</details>

## Going deeper

- *Kubernetes Up & Running*, Burns et al. "Kubernetes the Hard Way", Kelsey Hightower.
- *Infrastructure as Code*, Kief Morris.
- "Choose Boring Technology", Dan McKinley.
- The Google SRE books. Free online.
