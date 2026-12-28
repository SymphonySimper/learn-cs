# Access control and multi-tenancy

"Can Ada see this document?" sounds like an `if`. In a real product the answer depends on teams, folders, shared links, departments, subscriptions, support staff and a law. This chapter shows how the question grows, and how to build it so that it doesn't end up in 400 scattered `if`s.

## The shape of the question

Always the same: may **subject** S do **action** A on **object** O (in **context** C)?

Separate two things: where it is *decided* (one place), and where it is *enforced* (at every access). In code: `authorize(user, "invoice:read", invoice)` everywhere, and the rules behind it only once.

## Growing up in five steps

**1. Owner.** `invoice.owner == user`. This is enough for a diary.

**2. Roles (RBAC).** Admin, editor, reader. Check *permissions* in the code, never role names: `can("invoice:delete")`, not `role == "admin"`. Otherwise you'll be searching the whole code when the role "accountant" is added.

RBAC breaks with *role explosion*: "editor, but only for project X" → `editor_project_x`, and soon there are more roles than people.

**3. Roles per resource.** Ada is editor *in project X*. That's what most products need: a table (user, role, project).

**4. Attributes (ABAC).** "Doctors, own ward, during the shift, from a hospital device." Rules over properties. Powerful, but the question "*who* can see this file?" becomes hard to answer.

**5. Relations (ReBAC).** Folders in folders, groups in groups, shared links. Store only simple facts, and derive the rest:

```python
facts = {
    ("group:eng", "member", "user:ada"), ("group:eng", "member", "group:interns"), ("group:interns", "member", "user:tim"),
    ("folder:plans", "viewer", "group:eng"), ("folder:plans", "owner", "user:eva"),
    ("doc:roadmap", "parent", "folder:plans"), ("doc:salaries", "owner", "user:eva"),
}
implied_by = {"viewer": ["editor"], "editor": ["owner"]}                  # an owner may edit, an editor may view

def check(obj, relation, user, depth=0):
    if depth > 10: return None                                              # protects against cycles
    for o, r, who in facts:
        if (o, r) == (obj, relation):
            if who == user: return [f"{who} is {r} of {o}"]
            if who.startswith("group:") and (why := check(who, "member", user, depth + 1)):
                return why + [f"{who} is {r} of {o}"]
        if relation != "member" and (o, r) == (obj, "parent") and (why := check(who, relation, user, depth + 1)):
            return why + [f"{obj} lies in {who}"]
    for stronger in implied_by.get(relation, []):
        if why := check(obj, stronger, user, depth + 1): return why
    return None

for who, obj, rel in [("tim", "doc:roadmap", "viewer"), ("tim", "doc:roadmap", "editor"), ("eva", "doc:roadmap", "editor"), ("ada", "doc:salaries", "viewer")]:
    why = check(obj, rel, f"user:{who}")
    print(f"{who} {rel} of {obj}:", "yes, " + "; ".join(why) if why else "no")
```

```output
tim viewer of doc:roadmap: yes, user:tim is member of group:interns; group:interns is member of group:eng; group:eng is viewer of folder:plans; doc:roadmap lies in folder:plans
tim editor of doc:roadmap: no
eva editor of doc:roadmap: yes, user:eva is owner of folder:plans; doc:roadmap lies in folder:plans
ada viewer of doc:salaries: no
```

This is the principle of Google's **Zanzibar** (Drive, YouTube, Calendar) and its open relatives SpiceDB and OpenFGA. Notice that it can say *why*. This is worth gold for support.

**Policy as code** (OPA with Rego, Cedar): rules in files of their own, versioned, tested and readable by auditors.

## The hard question: lists

`check` answers about *one* object. But the page shows "all documents I may see", sorted, 20 per page, out of 10 million. Should you load everything and filter it? That is impossible. There are two ways:

- Put the condition into the SQL query. Fast, but now the rule exists twice.
- Ask the authorisation service "which objects may Ada see?", and filter by these numbers. Works up to a few thousand.

Think of it *early*. Search, export, statistics, notifications and autocomplete are lists as well, and that's exactly where things leak. ("3 results, of which you may see 0" is already a leak.)

## Several customers in one system

**Multi-tenancy**: one installation, many companies (**tenants**). The worst of all bugs is that company A sees data of company B.

| | Separation | Effort | For |
|---|---|---|---|
| **Pool**: all in the same tables, column `tenant_id` | by code | lowest | thousands of small customers |
| **Bridge**: a schema or database each | good | migrations × n | hundreds |
| **Silo**: an installation each | the best | highest | few large ones with special wishes |

Often mixed: small ones in the pool, the large bank in a silo.

In a pool, somebody will forget `WHERE tenant_id = ?` one day. So let the *database* guard it (**row-level security**):

```sql
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;      -- also for the owner of the table
CREATE POLICY own_tenant ON invoices
  USING (tenant_id = current_setting('app.tenant')::bigint);

-- at the start of each transaction, from the verified session, never from the request:
SELECT set_config('app.tenant', '42', true);         -- true: only for this transaction
```

The `true` matters: with a connection pool, the next request would otherwise inherit the previous customer.

Separation concerns more than tables: the *cache key* must contain the tenant, as must search index, file paths, background jobs, logs and exports.

**Noisy neighbour**: one customer imports 50 million rows, and all others wait. Limits per tenant, fair queues, shards.

## Special cases that always come

- **Support staff** want to see what the customer sees (**impersonation**): with a reason, limited in time, logged, visible to the customer. They never use the customer's password.
- **Break glass**: emergency access that sets off an alarm.
- **Service accounts**: whom do they belong to when the person leaves?
- **Shared links**: anyone who has the link has the right. So links should expire, and you must be able to withdraw them.
- **Separation of duties**: the person who enters a payment may not approve it. A protection against fraud, and against mistakes.
- **Audit log**: who did what, when, on whose behalf. Entries can only be added, never changed.

## Testing

Two users and two tenants in every test database. For each endpoint automatically: call as the wrong user, as the wrong tenant, without login. Expected: 404, not 403, if even the existence is confidential. These tests are boring, and find the most expensive bugs.

## Jargon you can now read

| Term | Meaning |
|---|---|
| PDP, PEP | Where it's decided; where it's enforced |
| RBAC, ABAC, ReBAC | By role; by property; by relationship |
| Role explosion | More and more roles for special cases |
| Least privilege | Only what's necessary |
| Tenant, multi-tenancy | Customer organisation; many in one system |
| Pool, bridge, silo | Shared; partly; entirely separated |
| RLS | Row-level security: the database filters |
| Noisy neighbour | One uses up everything for all |
| Impersonation | Acting as somebody else, on record |
| Entitlement | What the subscription includes |
| Horizontal / vertical escalation | To equals' data / to higher rights |

## Exercises

1. Add "block": a blocked person has no access, no matter through which way. Where does the check go?
2. Your cache has the key `invoice:1042`. What's wrong with it in a multi-tenant system?
3. "The boss of each project's owner may read everything in it." Which model? Which facts do you need?

<details><summary>Answers</summary>

1. At the very beginning, before any reason for yes is looked for: *deny beats allow*.
2. If numbers are only unique per tenant, customers see each other's invoices. And even with unique ones: an answer from the cache has skipped the check. Key with the tenant, check before reading.
3. ReBAC: (person, boss, person), (project, owner, person), and a rule that joins them.

</details>

## Going deeper

- "Zanzibar: Google's Consistent, Global Authorization System".
- *Authorization Academy* (Oso, free): explained step by step.
- PostgreSQL's manual on row security policies.
- "SaaS Tenant Isolation Strategies" (AWS whitepaper).
