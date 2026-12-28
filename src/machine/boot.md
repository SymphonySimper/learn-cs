# How a computer boots

You press the power button. Memory is empty, and no operating system is running to load the operating system. How does it start? The process is called **booting**, from "pulling yourself up by your bootstraps". Each step loads a slightly more capable one.

## The chain

```text
power on
  -> CPU starts at a fixed address
     -> firmware (UEFI): sets up memory, finds devices
        -> boot loader: finds and loads the kernel
           -> kernel: page tables, drivers, scheduler
              -> init (process 1): starts services
                 -> login screen
```

**1. Reset.** The CPU sets its registers to known values and fetches its first instruction from a fixed address. The board is wired so that this address leads to a flash chip, not to RAM.

**2. Firmware.** The program in that chip is the **firmware**: **UEFI** on today's PCs, **BIOS** on old ones. RAM does not work yet, so the first code runs with the CPU cache as its only memory. It then "trains" the memory (finds timings at which the wires transmit reliably), checks the hardware, enumerates the PCIe devices, and looks for something to boot.

**3. Boot loader.** UEFI understands a simple file system. It opens a special partition (the **EFI system partition**, formatted as FAT) and starts a program from it, such as GRUB or systemd-boot. This lets you choose a system, and then loads the kernel into memory, together with a small temporary file system, the **initramfs**.

(On an old BIOS, the loader had to fit into the first 512 bytes of the disk. That is why loaders have several stages with odd names.)

**4. Kernel.** It unpacks itself, sets up page tables and interrupt handlers, wakes the other cores, and starts its drivers. Here is a chicken-and-egg problem: the driver for the disk may itself be on the disk. That is what the initramfs is for. It contains the few drivers and tools needed to reach the real **root file system**.

**5. Init.** The kernel starts exactly one program, with process ID 1. On most Linux systems, this is **systemd**. All other processes descend from it. It starts services in the order of their dependencies (a topological sort of a DAG!) and in parallel where possible.

## Secure boot

If someone replaces your boot loader, everything above it is compromised, and no antivirus can tell. So each stage checks the cryptographic signature of the next. This is a **chain of trust**, and it starts at a **root of trust**: a key burnt into the hardware, which cannot be changed.

A **TPM** (trusted platform module) is a small separate chip that records what was started (**measured boot**), and hands over a disk encryption key only if the measurements are the expected ones.

Phones and consoles use the same mechanism to stop their owners from installing other systems. Whether this is security or control depends on who holds the keys.

## Booting on small devices

A microcontroller has no firmware, loader or kernel. At reset, it reads two numbers from the start of its flash: the initial stack pointer and the address of the first function. A few instructions copy the initial values of global variables from flash to RAM, set the rest to zero, and call `main`. That is all, and it takes microseconds. This is what "bare metal" means.

Even in a normal program, `main` is not the first thing to run. The dynamic linker loads libraries, and a small piece of startup code prepares the arguments and calls you.

## Sleep and hibernation

- **Sleep** (suspend to RAM): all is off except the memory, which is kept refreshed.
- **Hibernate** (suspend to disk): memory is written to disk, and the power goes off completely.

A phone never really boots during the day. It spends nearly all of its life in sleep states, waking for milliseconds.

## Virtual and cloud machines

In the cloud, the "power button" is an API call, and the firmware is emulated. Micro virtual machines strip this chain down (no BIOS, a minimal kernel, few devices) and start in about a tenth of a second. Containers do not boot at all: they are processes on a kernel that is already running. The operating systems part explains the difference.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Firmware | Software stored in the hardware itself |
| BIOS, UEFI | The old and new firmware of PCs |
| POST | Power-on self-test |
| Boot loader | The program that loads the kernel |
| initramfs | A temporary file system in memory, used while booting |
| init, PID 1 | The first process |
| Root of trust | The part you have to trust without checking |
| Bare metal | Running directly on hardware, without an OS (or without a VM) |
| Bricked | Firmware so broken that the device cannot start |

## Exercises

1. Why can the first instructions not come from RAM?
2. Why does the initramfs exist, if the kernel could contain all drivers?
3. An update of the boot loader is interrupted by a power cut. How would you design the update so that the device still starts?
4. If you run Linux with systemd, try `systemd-analyze blame` and `systemd-analyze critical-chain`. What limits your boot time?

<details><summary>Answers</summary>

1. RAM loses its content without power, and it does not even work until it has been configured.
2. A kernel with every driver and tool would be huge. Also, reaching the disk may need user interaction, such as a password for encryption.
3. Keep two slots, A and B. Write the update into the one not in use, check it, and then switch with a single small atomic write. If the new one does not start, fall back. Phones and many embedded devices do this.
4. Your own. Usually a service that waits for the network. Only the longest chain matters, the critical path.

</details>

## Going deeper

- OSDev Wiki, for writing your own kernel.
- "Writing an OS in Rust", Philipp Oppermann (blog).
- *The Linux kernel documentation* on the boot process.

You have now gone from a transistor to a running operating system. In the next part you will learn the language that shows the machine most directly: C.
