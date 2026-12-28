# Storage devices

Memory forgets when the power goes. Storage does not, and it is a thousand times slower. Databases and file systems have the shape they have because of how these devices behave.

## Spinning disks

A **hard disk** (HDD) is a stack of magnetic platters turning at 7200 revolutions per minute, with a head on an arm. To read, it must

1. move the arm to the right track (**seek**), about 4–8 ms;
2. wait for the right spot to come round (**rotational latency**), on average half a turn, 4 ms;
3. read as it passes, at about 200 MB/s.

So a random read takes around 10 ms, which gives about 100 per second. Reading *in sequence* is fast. Reading 4 KB pieces at random gives 0.4 MB/s, **500 times slower** than in sequence.

Fifty years of software were shaped by that ratio: B-trees, logs that only append, schedulers that sort requests. HDDs are now for bulk data and backups, where price per terabyte matters.

## Flash and SSDs

An **SSD** stores charge in transistors. Nothing moves, so random access is fine. But flash has strange rules:

- You read and write **pages** (4–16 KB).
- You cannot overwrite a page. You must first erase it, and only whole **blocks** of several MB can be erased.
- Each block survives a limited number of erasures, from about a hundred thousand (one bit per cell, **SLC**) down to about a thousand (four bits per cell, **QLC**).

A controller inside the drive hides all that. Its software is the **flash translation layer** (FTL). When you overwrite a page, it writes the data to a fresh page elsewhere, updates a map, and marks the old page as garbage. Later, **garbage collection** copies what is still valid out of a block and erases it. **Wear levelling** spreads the erasures evenly.

Consequences you can notice:

- **Write amplification.** Moving valid data means that the drive writes more than you asked for. Small random writes are the worst case.
- **A full drive is slow**, because there is little free space for shuffling. The **TRIM** command tells the drive which data was deleted.
- **Speed drops during long writes**, when the fast cache area is used up.
- The delay can jump when garbage collection runs at a bad moment. That is a source of tail latency.

It is a log-structured store inside a box. You will see the same design again in databases (LSM trees).

| | HDD | SATA SSD | NVMe SSD |
|---|---|---|---|
| Random read | 10 ms | 100 µs | 50–80 µs |
| Random reads per second (**IOPS**) | 100 | 90,000 | 1,000,000 |
| Sequential | 200 MB/s | 550 MB/s | 7–14 GB/s |

An NVMe drive reaches a million reads per second only if you ask for many **at the same time**. With one request after another, 80 µs each gives 12,500. The number of requests in flight is the **queue depth**. Little's law from the probability chapter says how many you need: 1,000,000 per second × 80 µs = 80.

## Is it really saved?

`write()` returns when your data is in the kernel's page cache, in *memory*. If the power fails now, it is gone. To be sure, call **`fsync`**, which waits until the device says that the data is safe. It costs from tens of microseconds (server drives with a capacitor) to several milliseconds.

```c
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

/* Replaces a file so that a crash leaves the old or the new one, never half. */
int save(const char *path, const char *text) {
    char tmp[256];
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    int fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) return -1;
    ssize_t n = strlen(text);
    if (write(fd, text, n) != n || fsync(fd) != 0) { close(fd); return -1; }
    close(fd);
    return rename(tmp, path);     /* rename is atomic */
}

int main(void) {
    if (save("config.txt", "volume=7\n") != 0) return 1;
    char buf[64] = {0};
    FILE *f = fopen("config.txt", "r");
    if (!f || !fgets(buf, sizeof buf, f)) return 1;
    fclose(f);
    printf("%s", buf);
}
```

```output
volume=7
```

Write to a temporary file, `fsync`, rename. Remember this pattern. (To be strict, `fsync` the directory as well, so that the rename itself survives.)

## RAID and redundancy

**RAID** combines several drives:

| Level | Idea | Survives | Usable space |
|---|---|---|---|
| 0 | spread the data | nothing | 100% |
| 1 | mirror | 1 loss | 50% |
| 5 | one parity block per stripe | 1 loss | (n−1)/n |
| 6 | two parity blocks | 2 losses | (n−2)/n |
| 10 | mirrors, then spread | 1 per mirror | 50% |

Parity is XOR: with P = A ⊕ B ⊕ C, a lost B is A ⊕ C ⊕ P.

**RAID is not a backup.** It protects against dead drives, not against deleted files, malware or fire. The usual rule for backups is **3-2-1**: three copies, on two kinds of media, one of them elsewhere. And a backup that you have never restored is only a hope.

Bits also decay silently (**bit rot**). File systems such as ZFS and Btrfs store checksums, notice it, and repair from a second copy.

## Remote storage

In the cloud, disks are usually across a network:

- **Block storage** looks like a disk and belongs to one machine. A round trip takes around a millisecond or less.
- **File storage** looks like a shared folder.
- **Object storage** (S3 and similar) holds whole objects by name, over HTTP. It is cheap and practically unlimited, with tens of milliseconds of latency. Objects are replaced as a whole.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Seek | Moving the disk head. Loosely: any random access |
| IOPS | Input/output operations per second |
| Queue depth | Requests in flight at once |
| NVMe | The fast protocol for SSDs on PCI Express |
| FTL, wear levelling | The SSD's inner bookkeeping, spreading the wear |
| Write amplification | Bytes written to the device per byte you wrote |
| fsync | "Do not return until it is safe" |
| Durability | It survives a crash |
| Page cache | File data kept in memory by the kernel |
| Torn write | A write of which only a part arrived |

## Exercises

1. An HDD must read 10,000 records of 1 KB, scattered randomly, from a 10 GB file. Is it faster to read the whole file?
2. How many commits per second can a database do if each needs its own `fsync` of 2 ms? How could it do more?
3. Why does deleting a file not make it unreadable at once?
4. RAID 5 has the blocks 1010, 0110 and parity 1100. The second drive dies. Restore it.

<details><summary>Answers</summary>

1. Random: 10,000 × 10 ms = 100 s. Everything in sequence: 10 GB / 200 MB/s = 50 s. Yes! Databases make this very decision.
2. 500. With **group commit**, many transactions share one `fsync`.
3. Only the entry in the directory is removed. The data remains until it is overwritten, or until TRIM and garbage collection erase it. Encrypting the disk and discarding the key is the reliable way.
4. 1010 ⊕ 1100 = 0110.

</details>

## Going deeper

- "Files are hard", Dan Luu (blog), on how hard it is to save something correctly.
- *Operating Systems: Three Easy Pieces*, the part on persistence.
- "Coding for SSDs", Emmanuel Goossaert (blog series).
