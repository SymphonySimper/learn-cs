# Strings and text search

Searching for a word in a text seems trivial until the text is a genome, a source tree of a hundred million lines, or a stream of network packets.

## Finding a pattern

The naive way tries each position: O(n · m) in the worst case for a text of length n and a pattern of length m. In ordinary text the first letter usually fails, so it is nearly O(n). But `aaaa…ab` in `aaaa…a` is a disaster, and attackers know that.

**Knuth–Morris–Pratt** (KMP) never goes back in the text. If you have matched `abcab` and the next letter fails, you know that the text ended in `ab`, which is also the beginning of the pattern. So go on from there. A table, computed from the pattern alone, says for each prefix how long the longest piece is that is both its beginning and its end. O(n + m), always.

```c
#include <stdio.h>
#include <string.h>

int find(const char *text, const char *pat) {
    int m = strlen(pat), fail[m + 1];
    fail[0] = -1;
    for (int i = 0, k = -1; i < m;) {            /* the pattern against itself */
        while (k >= 0 && pat[i] != pat[k]) k = fail[k];
        fail[++i] = ++k;
    }
    for (int i = 0, k = 0; text[i]; i++) {
        while (k >= 0 && text[i] != pat[k]) k = fail[k];
        if (++k == m) return i - m + 1;
    }
    return -1;
}

int main(void) {
    printf("%d %d\n", find("abcabcabdab", "abcabd"), find("aaaaaaaa", "aab"));
}
```

```output
3 -1
```

**Boyer–Moore** compares from the *end* of the pattern. If the text has a letter there that does not occur in the pattern at all, you can jump by the whole length. Longer patterns are found *faster*. `grep` uses relatives of it.

**Rabin–Karp** compares hashes. A **rolling hash** treats a window as a number in some base, modulo a prime. Moving the window takes away one digit and adds another, in O(1). It is good for many patterns of equal length, and for finding duplicates.

In practice, SIMD wins for short patterns: look for the rarest byte of the pattern, 32 positions at a time (`memchr`), and check only there. ripgrep works like this.

## Many patterns at once

**Aho–Corasick** builds a trie from all patterns and adds failure links as in KMP. One pass over the text finds all occurrences of thousands of words. It is used in virus scanners, intrusion detection and content filters.

## Tries

A **trie** (from re*trie*val, spoken "try") branches by letter. Words with the same beginning share a path:

```text
 root -c-> . -a-> . -t*          words: cat, car, card, dog
                   \-r* -d*      * = a word ends here
      -d-> . -o-> . -g*
```

Looking up costs the length of the word, however many words there are. And you can list all words with a given prefix, which hash tables cannot do: **autocomplete**. A **radix tree** joins chains with a single child into one edge. Routers find the longest matching prefix of an address with these.

## Indexing a text

If you search the same text often, prepare it.

**Suffix array**: the starting positions of all suffixes, sorted alphabetically. Each occurrence of a pattern is the beginning of some suffix, and they lie side by side. So binary search finds them all in O(m log n). A **suffix tree** is faster and much bigger.

**Burrows–Wheeler transform**: sort all rotations of a text and take the last column. Equal letters cluster together, so it compresses well (bzip2), and strangely, it can be undone. With small additional tables it becomes the **FM-index**, which searches a compressed genome.

**Inverted index**: for each word, the list of documents that contain it. This is how search engines work, and the database part covers it. **Trigram index**: the same for every three-letter piece. It makes even `LIKE '%foo%'` and regular expressions on source code fast.

## Similar, not equal

- **Edit distance**: you know it from the last chapter. For a dictionary of 100,000 words, comparing with all is slow. Use a trie with a bound, a **Levenshtein automaton**, or first fetch the words that share enough trigrams.
- **Phonetic codes** such as Soundex map words that sound alike to the same key.
- **MinHash** estimates how similar two *documents* are. See probabilistic structures.
- **Embeddings** compare meaning. See machine learning.

## Regular expressions

A regex describes a set of strings. There are two kinds of engines, and the difference is important:

- **Automata** (RE2, Go, Rust's `regex`, `grep`): O(n) guaranteed, but no backreferences.
- **Backtracking** (Perl, Python, Java, JavaScript): more features, and exponential time in bad cases. `(a+)+$` on `aaaaaaaaaaaaaaaaaaaaaaaaaaaa!` tries every way to divide the a's. If users can supply the text or the pattern, this is an attack, **ReDoS**. In 2019, one such expression took Cloudflare down worldwide.

The theory part shows how automata work, and why there is no shortcut for backreferences.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Needle, haystack | What you look for, and where |
| Prefix, suffix | Beginning, end |
| Substring / subsequence | Connected / with gaps allowed |
| Trie, radix tree | Tree by letters; with chains merged |
| Rolling hash | A hash that follows a moving window in O(1) |
| Suffix array | All suffixes in sorted order |
| n-gram, trigram | Runs of n (three) characters or words |
| Fuzzy matching | Finding similar strings |
| ReDoS, catastrophic backtracking | A regex that takes exponential time |

## Exercises

1. What is the KMP table for `abab`?
2. Find the longest substring that occurs at least twice in a text.
3. A firewall has 100,000 forbidden domains, with all their subdomains. How do you check a name fast?
4. Why is a trie with an array of 256 pointers per node usually a bad idea, and what helps?

<details><summary>Answers</summary>

1. −1, 0, 0, 1, 2: "abab" begins and ends with "ab".
2. Build the suffix array. The answer is the longest common beginning of two *neighbours*.
3. A trie over the parts in reverse: com → example → ads. If you pass an end marker, the name is blocked. Or try a hash lookup for each suffix of the name, at most a handful.
4. 2 KB per node, nearly all empty. Use small sorted arrays that grow by stages (the **adaptive radix tree**), or a hash map per node.

</details>

## Going deeper

- *Algorithms on Strings, Trees and Sequences*, Dan Gusfield.
- "ripgrep is faster than {grep, ag, git grep, ucg, pt, sift}", Andrew Gallant (blog).
- "Regular Expression Matching Can Be Simple And Fast", Russ Cox (website).
