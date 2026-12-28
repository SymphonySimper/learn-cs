# Company networks: intranet, directories and zero trust

The internet connects everyone. An **intranet** is the opposite: a network only for the people of one organisation, with the same technology (IP, DNS, HTTP). An **extranet** lets selected partners in. This chapter goes through what happens when you open your laptop in an office, and why the old picture of "inside safe, outside dangerous" is being given up.

## Opening the laptop

1. **Port or Wi-Fi**: the switch asks "who are you?" *before* it lets anything through (**802.1X**). Your laptop shows a certificate or password. The switch does not know you, and asks a **RADIUS** server, which answers "yes, and put them into VLAN 20".
2. **VLAN 20**: one physical network divided into several logical ones. Guests, printers, office and telephones don't see each other.
3. **DHCP** gives an address, plus the *internal* DNS server.
4. **Internal DNS** knows names such as `wiki.corp.example`. Outside they don't exist, or lead elsewhere (**split-horizon DNS**).
5. **Login** happens at the directory. You now have a ticket, and mail, wiki and file shares let you in without asking again.
6. Towards the internet: through **NAT** and a **firewall**, often also a proxy.

If "the network is broken", go through these steps in order. Most cases are 3 or 4.

## The addresses

Private ranges, which anyone may use inside and which are never routed on the internet: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`.

```python
import ipaddress as ip

site = ip.ip_network("10.20.0.0/16")
needs = {"office": 900, "phones": 400, "guests": 200, "servers": 60, "printers": 20}
free = [site]
plan = {}
for name, hosts in sorted(needs.items(), key=lambda n: -n[1]):       # largest first, so that nothing is cut up
    prefix = 32 - (hosts + 2 - 1).bit_length()                       # + network and broadcast address
    block = min((n for n in free if n.prefixlen <= prefix), key=lambda n: (-n.prefixlen, n))
    free.remove(block)
    plan[name] = next(block.subnets(new_prefix=prefix))
    if block != plan[name]: free += block.address_exclude(plan[name])
for name, net in plan.items():
    print(f"{name:<9}{str(net):<16} room for {net.num_addresses - 2:>5}, needs {needs[name]}")

partner = ip.ip_network("10.20.4.0/22")
print("merging with a partner using", partner, "-> collides with", [n for n, net in plan.items() if net.overlaps(partner)])
```

```output
office   10.20.0.0/22     room for  1022, needs 900
phones   10.20.4.0/23     room for   510, needs 400
guests   10.20.6.0/24     room for   254, needs 200
servers  10.20.7.0/26     room for    62, needs 60
printers 10.20.7.64/27    room for    30, needs 20
merging with a partner using 10.20.4.0/22 -> collides with ['phones', 'guests', 'servers', 'printers']
```

The last line is a classic. Two companies merge, both use `10.0.0.0/8`, and suddenly there are two machines with the same address. So choose an unusual range such as `10.87.0.0/16`, not `10.0.0.0/24` and `192.168.1.0/24` like everybody else. The same goes for cloud networks and your VPN.

## The directory

2000 people, 3000 computers, 500 groups. Who may do what? A **directory** holds it in one place: a tree optimised for reading. **LDAP** is the protocol for asking it. `cn=Ada,ou=Engineering,dc=corp,dc=example` is an address in the tree, read from right to left.

**Active Directory** (Microsoft) = LDAP + Kerberos + DNS + rules for all PCs (**group policy**). It's the heart of most company networks, and therefore the first target of every attacker. **Entra ID**, Okta and Google Workspace are the cloud counterparts, which speak OIDC and SAML instead (→ [authentication](../security/auth.md)). **SCIM** creates and deletes accounts in all connected applications. The deleting is the important part.

## Kerberos

The problem: you want to use 50 services without giving any of them your password. Kerberos (MIT, 1980s, named after the dog with three heads) solves it with tickets and only symmetric cryptography:

```text
1. You     -> KDC:  I'm Ada                KDC -> you: TGT, encrypted so that only your password opens the reply
2. You     -> KDC:  TGT + "wiki please"    KDC -> you: ticket for the wiki, sealed with the wiki's key
3. You     -> wiki: ticket                 wiki opens it: "the KDC says that this is Ada, until 6 p.m."
```

The wiki never talks to the KDC, and never sees your password. The cinema ticket principle: the person who checks the ticket need not know the box office's customers.

- Everything depends on **clocks** (5 minutes tolerance) and on **DNS names**. These two cause most errors.
- **Pass the ticket**: use a genuine ticket stolen from memory. **Golden ticket**: anyone who steals the KDC's own key can write tickets for anybody.

## Working from outside: VPN

A tunnel into the company network (WireGuard, IPsec, see [middleboxes](middleboxes.md)). **Full tunnel**: everything goes through the company. **Split tunnel**: only company addresses do.

Its flaw: once you are in, you are *in*. One stolen laptop, and the attacker sees the entire internal network, in which nothing is locked because "it's internal".

## Zero trust

The answer (Google's BeyondCorp, after being attacked in 2009): *the network position proves nothing.* Each request is checked, whether from the office or a café:

- **Who** is it? The person logs in with a hardware key.
- **Which device** is it? Is it managed, encrypted and up to date?
- **May** this person reach *this* application? The question is not about "the network", but about one application.

Technically: a proxy in front of each application that asks the identity provider. No VPN needed. Between servers: mTLS and **microsegmentation** (each service may only talk to those it needs).

"Zero trust" is also printed on every security product. The idea is an architecture; you can't buy it in a box.

## Protecting what remains

- **Segmentation**: production, office, guests and building technology apart. In 2013, attackers reached the tills of the retailer Target through its heating contractor's access.
- **DMZ**: a zone between outside and inside for what must be reachable by both.
- **NAC, MDM, EDR**: who may connect; managing devices; watching them for suspicious behaviour.
- **Egress filtering**: servers may only talk outwards to what they need. It stops most malware from calling home.
- **DLP**: looks for confidential things leaving.

## Several sites

**MPLS**: a private line rented from a provider; reliable, expensive. **SD-WAN**: the same over ordinary internet lines, with software choosing the best. **SASE**: that plus security from the cloud.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Intranet, extranet | Internal network; opened to partners |
| 802.1X, RADIUS | Login before the port opens; the server that decides |
| Split-horizon DNS | Different answers inside and outside |
| LDAP, DN | Protocol for directories; full name of an entry |
| AD, domain controller, GPO | Microsoft's directory; its server; central rules |
| Kerberos, KDC, TGT | Ticket system; who issues; the ticket for getting tickets |
| IdP, SCIM | Who confirms identities; creating and deleting accounts |
| Zero trust, ZTNA | Check every request; network access of this kind |
| Lateral movement | Going from one captured machine to the next |
| East–west, north–south | Traffic within; in and out |
| SD-WAN, SASE | Connecting sites by software; plus security |
| MDM, EDR, NAC, DLP | Managing devices; watching; admission; against leaks |

## Exercises

1. "I can ping `10.0.3.7`, but `wiki.corp` doesn't open." Which layer is suspicious, and what's your next command?
2. Why does Kerberos need clocks that agree?
3. Your company wants to get rid of its VPN. List what an application needs before it can be reached directly from the internet.

<details><summary>Answers</summary>

1. Name resolution. `dig wiki.corp`: which server answers? Is it the internal one?
2. A ticket and its proof carry times, so that a recorded one can't be replayed later. If the clocks differ, valid ones look old.
3. Login through the identity provider with a second factor, TLS, a check of the device, authorisation per application, updates, logs, protection against overload. And no longer any feature that relied on "only colleagues can reach it".

</details>

## Going deeper

- "BeyondCorp: A New Approach to Enterprise Security", Ward and Beyer (Google).
- "Designing an Authentication System: a Dialogue in Four Scenes", Bill Bryant: Kerberos as a play. Truly.
- *Zero Trust Networks*, Gilman and Barth.
