# Computational biology

Life has a program: four letters, three billion characters, 1.5 GB for a human (each letter twice, one from each parent). It's been running for four billion years, has no comments, and has been changed exclusively by random edits in production. This chapter is an example of how computer science changes another science.

## Biology in one minute

**DNA** (letters A, C, G, T) is copied to **RNA**, and this is translated into **proteins**: chains of 20 kinds of amino acids that fold into three-dimensional machines. Three letters = one amino acid (**codon**). \\( 4^3 = 64 \\) codons for 20 amino acids and "stop": redundant code, which softens some errors.

```python
bases = "TCAG"
acids = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
table = {a + b + c: acids[16 * i + 4 * j + k] for i, a in enumerate(bases) for j, b in enumerate(bases) for k, c in enumerate(bases)}

def protein(dna):
    start = dna.find("ATG")                                          # "begin here"
    out = ""
    for i in range(start, len(dna) - 2, 3):
        if table[dna[i:i + 3]] == "*": break                         # "stop"
        out += table[dna[i:i + 3]]
    return out
gene = "CCATGGTGCATCTGACTCCTGAGGAGAAGTCTTAAGC"                       # beginning of human haemoglobin
print("healthy:       ", protein(gene))
print("one letter off:", protein(gene.replace("CCTGAGGAG", "CCTGTGGAG")), " <- sickle-cell disease")
print("one missing:   ", protein(gene.replace("GTGCAT", "GTCAT")), " <- everything after it is shifted")
```

```output
healthy:        MVHLTPEEKS
one letter off: MVHLTPVEKS  <- sickle-cell disease
one missing:    MVI  <- everything after it is shifted
```

## Comparing: alignment

Which places in two sequences correspond? Letters can be swapped, inserted, lost. That's **edit distance**, i.e. dynamic programming (algorithms part), with biologically sensible costs. **Needleman–Wunsch** compares the sequences as a whole (*global*). **Smith–Waterman** finds the best matching section (*local*).

```python
def align(a, b, same=1, other=-1, gap=-2):
    s = [[gap * (i + j) if i == 0 or j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            s[i][j] = max(s[i-1][j-1] + (same if a[i-1] == b[j-1] else other), s[i-1][j] + gap, s[i][j-1] + gap)
    i, j, x, y = len(a), len(b), "", ""
    while i or j:                                                     # walk back
        if i and j and s[i][j] == s[i-1][j-1] + (same if a[i-1] == b[j-1] else other): i, j, x, y = i-1, j-1, a[i-1] + x, b[j-1] + y
        elif i and s[i][j] == s[i-1][j] + gap: i, x, y = i-1, a[i-1] + x, "-" + y
        else: j, x, y = j-1, "-" + x, b[j-1] + y
    return s[-1][-1], x, y
score, x, y = align("GATTACAGATTACA", "GATACAGTTTACA")
print(x, "".join("|" if p == q else " " for p, q in zip(x, y)), y, f"score {score}", sep="\n")
```

```output
GATTACAGATTACA
|| ||||| |||||
GA-TACAGTTTACA
score 9
```

O(nm) is too slow for databases with trillions of letters. **BLAST** finds short exact hits first through an index, and extends only there: seeds, then extend. A typical compromise: 1000 times as fast, and sometimes something is overlooked.

## Assembling a genome

Devices read only pieces: millions of snippets of 150 letters, or fewer of 10,000 and more. It's a puzzle with a billion parts, many of them the same, and some with errors.

- **With a reference**: look up where each snippet fits. For this, there is the **Burrows–Wheeler transform** with an FM index: search in a compressed text, in time independent of its length.
- **Without** (*de novo*): break the snippets into overlapping pieces of length k (**k-mers**), build a **de Bruijn graph** from them, and look for a path that uses each edge once: an **Eulerian path**, linear time! (The Hamiltonian formulation, each *node* once, would be NP-complete. The right modelling makes all the difference.)

Repetitions longer than the snippets cannot be resolved. That's why the human genome was only really complete in 2022, with long reads.

## Folding

The chain of letters determines the shape, and the shape the function. Predicting the shape from the chain was unsolved for 50 years. **AlphaFold 2** (2020) reached nearly experimental accuracy; Nobel Prize in Chemistry 2024. Ideas in it: compare related proteins (if two places always change *together*, they probably touch), attention over pairs, geometry built in. 200 million predicted structures are public.

The other way round, too: **design proteins** with diffusion models that never existed in nature.

## Further fields

- **Phylogenetics**: family trees from differences. (With viruses, in real time.)
- **Single cells**: which genes are active in each of a million cells? Tables 1,000,000 × 20,000, PCA and UMAP.
- **Genome-wide studies**: a million tests at the same time. With p < 0.05, you get 50,000 false hits, so the threshold is 5·10⁻⁸.
- **Medicines**: search billions of molecules on the computer before anything goes to the laboratory.
- **CRISPR** is a tool for *editing* DNA. Search for places with similar text is a string-matching problem with consequences.
- **Neuroscience**: maps of all connections (*connectome*): the fruit fly brain, 140,000 neurons, was completed in 2024.
- **DNA as storage**: 200 petabytes per gram, thousands of years durable, slow to read and write. With Reed–Solomon against errors.

## Particularities

- Data are **noisy**, and batches differ by laboratory, day and device (*batch effect*). You often find the laboratory rather than the illness.
- **Privacy**: a genome can't be made anonymous, and says something about your relatives.
- **Reproducibility**: workflows (Nextflow, Snakemake), containers, versions of the databases.
- The most important skill is talking to biologists.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Genome, gene | All the DNA; section for a product |
| Base pair, codon | One letter with its partner; group of three |
| Read, coverage | Snippet; how often each place was read |
| Alignment, assembly | Laying side by side; putting together |
| k-mer, contig | Piece of length k; section put together |
| SNP, variant | One different letter; deviation |
| FASTA/FASTQ, BAM, VCF | Sequences; aligned; variants |
| Omics | Measuring all of something at once |
| In silico | On the computer |

## Exercises

1. Why does losing *three* letters often do less harm than losing one?
2. Build a de Bruijn graph from "ACGTACGA" with k = 3, and find the path.
3. Change the alignment so that a long gap is cheaper than many short ones (*affine gap costs*).

<details><summary>Answers</summary>

1. One amino acid is missing, but the reading frame remains.

</details>

## Going deeper

- Rosalind (rosalind.info): learn bioinformatics by programming exercises.
- *Bioinformatics Algorithms*, Compeau and Pevzner, with videos.
- "Highly accurate protein structure prediction with AlphaFold", Jumper et al.
