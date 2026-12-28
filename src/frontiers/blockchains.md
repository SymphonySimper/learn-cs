# Blockchains

Take away the noise, and what remains is an interesting answer to a precise question: *how do strangers agree on the order of transactions if nobody is in charge, and some of them lie?*

(This chapter explains the technology. It's no investment advice.)

## The problem

Digital money can be copied. If I send the same coin to two people, who's entitled to it? A bank solves that with a table and trust. Without a bank, everyone must have the *same* table, i.e. consensus (distributed systems part). But Raft assumes known, honest participants. Here anyone may join, even with a million fake identities (**Sybil attack**). Voting by heads is therefore pointless.

**Nakamoto's idea** (Bitcoin, 2008): vote by something that can't be faked: computing power.

## The parts

You know every one of them:

- **Signatures**: only the owner can spend.
- **Hash chain**: each block contains the hash of the previous one. Anyone who changes something old must recalculate everything after it.
- **Merkle tree**: prove that a transaction is in the block with few hashes.
- **Peer-to-peer gossip**: spreads the news from node to node.
- **Proof of work**: find a number so that the hash of the block begins with many zeros. You can only find it by trying. Difficult to find, trivial to check.

```python
import hashlib, json, random
random.seed(1)
h = lambda x: hashlib.sha256(x.encode()).hexdigest()

def mine(prev, txs, zeros):
    nonce = 0
    while not (digest := h(f"{prev}|{json.dumps(txs)}|{nonce}")).startswith("0" * zeros): nonce += 1
    return {"prev": prev, "txs": txs, "nonce": nonce, "hash": digest}
def valid(chain, zeros):
    return all(b["hash"] == h(f"{b['prev']}|{json.dumps(b['txs'])}|{b['nonce']}") and b["hash"].startswith("0" * zeros)
               and (i == 0 or b["prev"] == chain[i - 1]["hash"]) for i, b in enumerate(chain))

chain, prev, tries = [], "0" * 64, 0
for txs in (["ada->ben 5"], ["ben->cleo 2"], ["cleo->dan 1"]):
    chain.append(mine(prev, txs, 3)); prev = chain[-1]["hash"]; tries += chain[-1]["nonce"] + 1
    print(prev[:20], chain[-1]["txs"], "nonce", chain[-1]["nonce"])
print("valid:", valid(chain, 3), f"after {tries} hashes, about 3 * 16^3 = {3 * 16 ** 3} expected")
chain[0]["txs"] = ["ada->eve 5"]
print("after forging block 1:", valid(chain, 3))

# An attacker with a share q of the computing power is z blocks behind. Does it ever catch up?
def catches_up(q, z, runs=20000):
    won = 0
    for _ in range(runs):
        gap = z
        while 0 <= gap < 40: gap += -1 if random.random() < q else 1
        won += gap < 0
    return won / runs
for q in (0.1, 0.3, 0.45): print(f"attacker {q:.0%}:", {z: f"{catches_up(q, z):.1%}" for z in (1, 3, 6)})
```

```output
0000bf8a3a9040f3787d ['ada->ben 5'] nonce 835
00018b2ae19fa20d8fa5 ['ben->cleo 2'] nonce 3040
0000ad8ffd2b6228950d ['cleo->dan 1'] nonce 3812
valid: True after 7690 hashes, about 3 * 16^3 = 12288 expected
after forging block 1: False
attacker 10%: {1: '1.2%', 3: '0.0%', 6: '0.0%'}
attacker 30%: {1: '18.4%', 3: '3.2%', 6: '0.3%'}
attacker 45%: {1: '67.0%', 3: '44.8%', 6: '24.8%'}
```

**The longest chain** (most work) counts. Two blocks at the same time? Both go on for a while, until one gets longer. So a transaction isn't *final*, only more and more *probable*: which is why people "wait for six confirmations". With over 50% of the computing power, an attacker always wins.

**Miners** are paid with new coins and fees. The difficulty adapts so that a block comes every ten minutes, however many take part. That's why more computers make the network *not faster*, only more expensive: Bitcoin consumes as much electricity as a medium-sized country, for about 7 transactions per second.

## Proof of stake

Instead of electricity, you risk a deposit. To propose or confirm blocks, you deposit coins, and you lose them if it is proven that you cheated (**slashing**). Ethereum switched in 2022: energy −99.95%. Closer to classical Byzantine consensus, with real finality. Criticism: the rich get richer.

## Smart contracts

Programs in the chain which everyone executes identically (**EVM**, language Solidity). Because everyone executes everything, every operation costs **gas**, which also solves the halting problem in practice: no gas, stop.

What's special for programmers: the code is public, *unchangeable*, and directly holds money. So it is the most expensive bug bounty in the world.

- **Reentrancy**: a contract pays out *before* it reduces the balance. The recipient's program calls again right away. The DAO, 2016: 60 million dollars.
- **Oracles**: the chain knows nothing about the outside. Somebody has to tell it, and *that* one must be trusted.
- Prices can be manipulated within one transaction (flash loans).

## Scaling

The **trilemma**: decentralised, secure, fast: choose two. **Layer 2**: calculate outside, and only put the summary into the chain. **Rollups**: *optimistic* (deemed right, unless somebody proves fraud), or with **zero-knowledge proofs** (security part): a short proof that 10,000 transactions were calculated correctly.

ZK proofs may be the most lasting contribution of this field. They also work without a blockchain: prove that you're over 18 without showing your date of birth.

## Do I need one?

```text
Do several parties write?                         no → ordinary database
Do they distrust each other?                      no → ordinary database
Is there really nobody they'd all trust?          no → that one runs a database
May it be slow, expensive, public, uncorrectable? no → signed log (Merkle tree)
```

Hardly anything gets to the bottom. Supply chains, for example: a blockchain ensures that an entry isn't changed, not that it was *true* when entered.

What people often really want is a tamper-proof log, and there's something simpler for that: certificate transparency, Git with signatures.

Real uses: money without a state's permission (good for dissidents, also good for extortionists), stablecoins for transfers abroad. Much of the rest was speculation, and quite a lot of it fraud.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Ledger | The common list |
| Nonce, difficulty, hash rate | Tried number; how many zeros; attempts per second |
| Fork: soft, hard | Split; compatible, or not |
| Mempool | Waiting transactions |
| UTXO | Unspent outputs: Bitcoin's accounting |
| Wallet, seed phrase | Your keys; from which they're derived |
| Gas | Fee per calculation step |
| Finality | From when irreversible |
| 51% attack | Majority of the computing power |
| DeFi, NFT, DAO | Finance programs; entry of ownership; organisation as a program |

## Exercises

1. Set the zeros to 4. How much longer does it take?
2. Why does the loser of a fork not lose their money?
3. Repair this order: `send(amount); balance[user] -= amount;`

<details><summary>Answers</summary>

1. 16 times on average.
2. The transactions mostly go back to the mempool, and get into a later block. Only the miner's reward is gone.
3. First reduce the balance, then send (*checks–effects–interactions*).

</details>

## Going deeper

- "Bitcoin: A Peer-to-Peer Electronic Cash System", Satoshi Nakamoto. 9 pages, readable.
- *Mastering Bitcoin*, Andreas Antonopoulos. Free online.
- *Bitcoin and Cryptocurrency Technologies*, Narayanan et al. Free online.
- "Ethernaut": hack contracts as a game.
