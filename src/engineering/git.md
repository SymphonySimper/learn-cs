# Git from the inside

Most people learn Git as a list of magic spells, and when something goes wrong, they delete the folder and clone again. But Git is a small, elegant data structure with an awkward user interface. Once you know the data structure, you need hardly any spells.

## Four kinds of object

Git is a store: put in content, get back its **hash**. The same content always has the same hash. (**Content-addressed.**)

- **Blob**: the content of a file. It has no name, only bytes.
- **Tree**: a directory: list of names → hashes of blobs or trees.
- **Commit**: hash of a tree (*the entire state*) + parent commit(s) + author + message.
- **Tag**: a name for a commit, which can carry a signature.

So a commit is no difference. It is a **snapshot** of everything. Differences are calculated when you look. Unchanged files have the same hash and are stored once only.

```python
import hashlib, zlib

store = {}
def put(kind, data):
    full = f"{kind} {len(data)}".encode() + b"\0" + data                    # exactly Git's format
    name = hashlib.sha1(full).hexdigest()
    store[name] = zlib.compress(full)
    return name
def tree(entries):
    return put("tree", b"".join(f"100644 {n}".encode() + b"\0" + bytes.fromhex(h) for n, h in sorted(entries.items())))
def commit(tree, message, parent=None):
    lines = [f"tree {tree}"] + ([f"parent {parent}"] if parent else [])
    who = "Ada <ada@example.org> 1700000000 +0000"
    return put("commit", "\n".join(lines + [f"author {who}", f"committer {who}", "", message, ""]).encode())

print("blob of 'hello\\n':", put("blob", b"hello\n"))
readme, code = put("blob", b"# Demo\n"), put("blob", b"print(1)\n")
first = commit(tree({"README": readme, "main.py": code}), "first")
second = commit(tree({"README": readme, "main.py": put("blob", b"print(2)\n")}), "second", first)
print("second commit:    ", second)
print(zlib.decompress(store[second]).split(b"\0")[1].decode())
print(len(store), "objects; README was stored once")
```

```output
blob of 'hello\n': ce013625030ba8dba906f756967f9e9ca394464a
second commit:     153d5e51ba39421f8584162c7afa848fc2d1b287
tree 47721bd3bad338da51c0c449515f4ba90e5d3f62
parent a43571d45667921ce401856f4a1fa196bc1eb32a
author Ada <ada@example.org> 1700000000 +0000
committer Ada <ada@example.org> 1700000000 +0000

second

8 objects; README was stored once
```

Try it: `echo hello | git hash-object --stdin` gives the same first hash. You've just written the core of Git.

Since each commit contains the hash of its parent, the whole history is fixed: if you change something old, all the hashes after it change. (A Merkle tree, as in the distributed systems part.)

## Branches are sticky notes

A **branch** is a file with a hash in it, 41 bytes. Committing: create the new commit, and move the note on. `HEAD` says which branch you're on. That's why creating branches costs nothing.

```text
A ← B ← C        main
      ↖
        D ← E    feature  ← HEAD
```

A **remote** branch (`origin/main`) is a note about where the branch was on the server when you last looked. `fetch` updates it. `pull` is `fetch` followed by `merge` (or rebase).

## The three places

**Working directory** → `add` → **index** (staging: the next commit under construction) → `commit` → **repository**.

`git add -p` puts in only *parts* of a file. So you can make two clean commits out of an untidy afternoon.

## Merge and rebase

- **Merge**: new commit with two parents. History as it was. Git compares both with the **common ancestor** (*three-way*): if only one side changed something, it wins. If both changed the same place: a **conflict**, and you decide.
- **Rebase**: *copy* your commits, one after another, onto a new place. Straight history, but **new hashes**.

The rule: **don't rebase what others already have.** Otherwise they have the old ones and you the new.

## If something goes wrong

Git almost never deletes. Old commits are only no longer pointed to, and stay for weeks.

| Mess | Way out |
|---|---|
| Typing error in the last message | `git commit --amend` |
| Undo last commit, keep changes | `git reset --soft HEAD~1` |
| Commit on the wrong branch | `git branch new; git reset --hard HEAD~1; git switch new` |
| "I've destroyed everything" | `git reflog`, then `git reset --hard HEAD@{3}` |
| Undo something already published | `git revert <hash>` (a new counter-commit) |
| Rebase in chaos | `git rebase --abort` |
| Password committed | **change it immediately.** Then clean up the history |

`reset --hard` and `clean` are the dangerous ones: uncommitted things are really gone.

## Detective work

- `git blame -w -C file`: who, when, and *in which commit* (that's what matters: read its message).
- `git log -S "text"`: when did this text come or go?
- `git log --follow -p -- file`.
- **`git bisect`** does a binary search for the commit that broke something. `git bisect run ./test.sh` does it by itself: 1000 commits, 10 attempts.

## Good commits

Put *one* thought into each commit. The first line says what (`net: retry on timeout`), the body says **why**; what was changed can be seen. In a year, somebody will be looking for exactly this reason. Probably you.

**Ways of working**: *trunk-based*: short branches, merged every day, unfinished things behind feature flags. Suits nearly everyone. *Git flow* with long-lived branches is for software that maintains several versions at the same time.

## Worth knowing

- `git worktree add ../fix main` gives you a second working directory, without stashing.
- `git stash` puts changes aside. A real commit called "wip" is safer.
- `rerere`: remembers how you solved conflicts.
- **Submodules**: another repository inside. It is mostly more trouble than benefit.
- **LFS** for large binary files.
- **Hooks**: scripts before committing or pushing.
- **jj** (Jujutsu): a newer interface to the same store; no index, conflicts can be postponed.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Blob, tree, commit | Content; directory; state with a history |
| Ref, HEAD | Name for a hash; where you are |
| Detached HEAD | Directly on a commit, without a branch |
| Fast-forward | Only move the note |
| Upstream, origin | The branch being followed; usual name of the server |
| Cherry-pick | Copy a single commit |
| Squash | Several commits into one |
| Force push | Overwrite the history on the server (`--force-with-lease` is safer) |
| Monorepo | Everything in one repository |
| PR / MR | Request to merge |

## Exercises

1. In an experimental repository, look inside with `git cat-file -p HEAD`, then the tree, and then a blob.
2. Destroy a branch with `reset --hard`, and bring it back with the reflog.
3. Create a conflict deliberately, and resolve it.
4. Why does a rebased commit have another hash, although the change is the same?

<details><summary>Answers</summary>

4. The parent, and mostly also the time and the tree, are in the content that is hashed.

</details>

## Going deeper

- *Pro Git*, Scott Chacon. Free online; chapter 10 is the inside.
- "Git from the Bottom Up", John Wiegley.
- "Write yourself a Git!", Thibault Polge.
- ohshitgit.com for emergencies.
