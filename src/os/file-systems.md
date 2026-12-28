# File systems

A disk is an array of numbered blocks. People want names, folders, permissions, and data that survives a crash. A **file system** builds the second out of the first.

## The pieces of a Unix file system

```text
[ superblock | bitmaps | inode table | data blocks ................ ]
```

- The **superblock** describes the whole: size, type, where things are.
- **Bitmaps** say which blocks and inodes are free.
- An **inode** describes one file: size, owner, permissions, times, and where its blocks are. It does *not* contain the name.
- **Data blocks** hold contents, usually 4 KB each.

A **directory** is a file whose contents are a table from names to inode numbers. To open `/home/ann/notes.txt`: read the root directory, find `home` → inode 12, read that directory, find `ann` → inode 340, and so on. The kernel caches these steps.

Because the name is not in the inode, several things follow:

- **Hard link**: two names for the same inode. Neither is "the original". The inode counts its names, and the file goes away when the count reaches zero *and* nobody has it open.
- **Symbolic link**: a small file that contains a path. It can point to nothing.
- **Renaming** within a file system changes only a directory entry. It is fast at any size, and atomic.
- **Deleting a file that a program has open** removes the name, while the data stays until the program closes it. That is why a full disk may stay full after you delete a huge log: the server still holds it. (`lsof +L1` finds such files.)

```c
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    int fd = open("a.txt", O_RDWR | O_CREAT | O_TRUNC, 0644);
    if (fd < 0 || write(fd, "still here", 10) != 10) return 1;
    if (link("a.txt", "b.txt") != 0) return 1;

    struct stat s;
    fstat(fd, &s);
    printf("names: %ld\n", (long)s.st_nlink);
    unlink("a.txt");
    unlink("b.txt");
    fstat(fd, &s);
    printf("names: %ld, size: %ld\n", (long)s.st_nlink, (long)s.st_size);

    char buf[11] = {0};
    if (pread(fd, buf, 10, 0) != 10) return 1;
    printf("%s\n", buf);
}
```

```output
names: 2
names: 0, size: 10
still here
```

## Finding the blocks of a file

Small files need a few block numbers, and huge ones need millions. The classic solution is a lopsided tree: 12 direct pointers in the inode, then one pointer to a block full of pointers, then a double and a triple indirect one. Most files are small, so most reads need no detour.

Modern systems store **extents**: "1000 blocks from number 5000 on". One entry covers a big continuous piece.

## Crashes

Appending one block to a file changes three things: the bitmap (block in use), the inode (new size and pointer), and the data. The disk can do only one at a time. If the power fails in between, the file system is inconsistent: a block may be used by nobody, or by two files.

**Check everything.** Early systems ran `fsck` over the entire disk after each crash. On today's sizes that takes hours.

**Journaling.** First write what you are going to do into a **journal**, then a mark "complete", and only then do it. After a crash, read the journal: complete entries are done again, and incomplete ones are ignored. This is **write-ahead logging**, the same technique that databases use. ext4, XFS and NTFS work this way.

Usually only the **metadata** (inodes, directories, bitmaps) goes through the journal. So after a crash the structure is right, but recently written *contents* may be missing. That is why `fsync` remains your job.

**Copy-on-write.** Never overwrite. Write the changed block to a new place, then its parent with the new pointer, and so on up to the root. Switching the root is one atomic step. A crash leaves the old tree or the new one. ZFS, Btrfs and APFS work this way. **Snapshots** are nearly free: keep the old root. The price is that files get scattered.

**Log-structured.** Write everything one after another into a log, and clean up later. Fits flash. F2FS on phones is of this type.

## Beyond local disks

The **virtual file system** (VFS) is the kernel's common interface. Below it may be ext4, a network, or something invented: `/proc` has no disk at all. **FUSE** lets ordinary programs provide a file system.

**NFS** and **SMB** serve files over the network. Now two machines have caches, and questions of consistency arise that belong to the part on distributed systems.

## Permissions

Each file has an owner, a group, and nine bits: read, write and execute for the owner, the group and everyone else.

```text
-rwxr-x---   7 5 0     owner: all; group: read and execute; others: nothing
drwxr-xr-x             for directories, x means "may pass through"
```

**setuid** programs run with the rights of their *owner*. `passwd` needs that to change the password file. Every setuid root program is a potential hole. **ACLs** allow finer rules.

## Practical facts

- Millions of files in one directory are possible, but many tools suffer. Spread them over subdirectories, as Git does with the first two characters of the hash.
- Many small files are much slower to copy than one large file. Each needs metadata work.
- A disk can be full although space is left: all inodes are used up (`df -i`).
- macOS and Windows usually ignore upper and lower case in names, and Linux does not. Projects break when they move.
- A path can contain any byte except `/` and zero, including newlines. Scripts that assume otherwise are buggy.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Inode | The record of a file, without its name |
| Hard link, symlink | A second name; a file that holds a path |
| Extent | A continuous run of blocks |
| Metadata | Data about data |
| Journal, WAL | Write intentions first, then act |
| Copy-on-write file system | Never overwrites; cheap snapshots |
| fsck | Checks and repairs a file system |
| Mount | Attach a file system at a place in the tree |
| VFS, FUSE | The kernel's common interface; file systems in user space |

## Exercises

1. Why can a hard link not cross from one file system to another?
2. Moving a 10 GB file is instant within a disk and slow to a USB stick. Why?
3. An editor saves by writing a new file and renaming it over the old one. What happens to hard links of the old file?
4. How does a snapshot in a copy-on-write system use so little space, and when does it start to use much?

<details><summary>Answers</summary>

1. It is a directory entry with an inode number, and these numbers are only meaningful within one file system.
2. Within a disk, only directory entries change. Across disks, all data must be copied and then deleted.
3. They still point to the old inode, and so to the old contents.
4. It shares all blocks with the live version. Each block changed later must be kept twice.

</details>

## Going deeper

- *Operating Systems: Three Easy Pieces*, the part on persistence.
- "All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications" (paper).
- *Practical File System Design*, Dominic Giampaolo. Free, about the BeOS file system.
