# Virtual System and Services — Lab Manual (Tasks 01–16)

**University:** Muhammad Nawaz Sharif University of Engineering and Technology, Multan
**Program:** BS-IT | **Semester:** 6th | **Session:** 2023–2027
**Student:** ____________________ | **Reg. No.:** ____________________
**Supervisor:** ____________________

> **Note on screenshots and results.** This manual contains objectives, procedures, commands, expected behaviour and Q&A. Places marked `📷 Insert your screenshot` must be filled with **your own** screenshots taken while performing the task on your machine. No outputs here were produced on a real VirtualBox host; command outputs are described as *expected*, not as measured results.

## Requirements
- Oracle VirtualBox 7.x; CPU with Intel VT-x / AMD-V enabled in BIOS/UEFI
- ISOs: Linux Mint (Cinnamon), Ubuntu Desktop, Kali Linux (optional)
- Host: Windows/Linux/macOS, ≥ 8 GB RAM, ≥ 50 GB free disk

---

## Task 01 — Fundamentals of virtual systems
**Objective:** Understand what a virtual machine (VM) is and why it is used.

**Theory.** A VM is a software-emulated computer with virtual CPU, RAM, disk and NIC, running its own *guest* OS on top of a *host* through a **hypervisor**. Benefits: isolation, safe testing, snapshots, hardware consolidation, portability (export/import), cost savings.

**Q&A**
1. *How does a VM work?* The hypervisor multiplexes physical resources and presents virtual hardware to each guest; with VT-x/AMD-V most guest instructions run directly on the CPU.
2. *Main benefits?* Isolation, flexibility, rollback (snapshots), efficient hardware use.

## Task 02 — Virtualization types and host compatibility
**Objective:** Distinguish hypervisor types and check that the host supports virtualization.

| | Type 1 (bare-metal) | Type 2 (hosted) |
|---|---|---|
| Runs on | Hardware directly | Host OS |
| Examples | ESXi, Hyper-V, KVM, Xen | VirtualBox, VMware Workstation |
| Use | Servers, cloud | Desktop, labs |

**Procedure**
- Windows: Task Manager → Performance → CPU → *Virtualization: Enabled*, or `systeminfo` (Hyper-V Requirements).
- Linux: `lscpu | grep -i virtualization` and `grep -E -c '(vmx|svm)' /proc/cpuinfo` (result > 0 means supported).
- If disabled: enable *Intel Virtualization Technology* / *SVM Mode* in BIOS/UEFI.

📷 Insert your screenshot (Virtualization: Enabled).

## Task 03 — Installing VirtualBox and obtaining OS images
**Procedure**
1. Download VirtualBox from virtualbox.org; install with defaults (accept network driver prompt on Windows).
2. Download ISOs from the official sites (ubuntu.com, linuxmint.com, kali.org).
3. Verify the ISO checksum: `sha256sum file.iso` (Linux) or `certutil -hashfile file.iso SHA256` (Windows) and compare with the published value.

📷 Insert your screenshot (VirtualBox Manager, ISO files).

## Task 04 — VM creation, CPU virtualization, bootable USB
**Procedure**
1. *New* → name, type Linux, version Ubuntu (64-bit), ISO.
2. Hardware: RAM 4096 MB, CPUs 2 (do not exceed physical cores), disk 25–30 GB VDI, dynamically allocated.
3. *Settings → System → Processor*: enable PAE/NX; *Acceleration*: enable VT-x/AMD-V (nested paging).
4. *Display*: Video memory 128 MB, enable 3D acceleration if needed.
5. Bootable Ubuntu USB (optional): Rufus (Windows) or `sudo dd if=ubuntu.iso of=/dev/sdX bs=4M status=progress conv=fsync` (**double-check `/dev/sdX`**, it will be erased).

**Q:** *Why not give the VM all CPU cores?* The host needs resources too; overcommit makes both slow.

## Task 05 — Guest OS installation (Linux Mint) and troubleshooting
**Procedure:** Start VM → choose "Start Linux Mint" → run *Install Linux Mint* → language, keyboard, *Erase disk and install* (erases only the virtual disk) → user/password → reboot, remove ISO (*Devices → Optical Drives → Remove disk*). Install Guest Additions: *Devices → Insert Guest Additions CD image*, then `sudo apt update && sudo apt install -y build-essential dkms linux-headers-$(uname -r)` and run the installer from the CD, reboot.

**Troubleshooting**
| Problem | Fix |
|---|---|
| "VT-x is not available" / 64-bit not offered | Enable virtualization in BIOS; disable Hyper-V/Windows Hypervisor Platform if conflicting |
| Black screen after boot | Raise video memory, disable 3D, try VMSVGA controller |
| Slow VM | More RAM/CPU, enable acceleration, install Guest Additions |
| Boots ISO again | Remove ISO from optical drive / fix boot order |

## Task 06 — Managing virtual disk resources
**Commands (inside the guest)**
```bash
lsblk                 # block devices and partitions
df -h                 # filesystem usage
du -sh ~/*            # size of home subfolders
du -h --max-depth=1 / 2>/dev/null | sort -h | tail
free -h               # RAM and swap
top                   # live processes (q to quit)
htop                  # sudo apt install htop
```
**Expected:** `lsblk` shows a virtual disk (`sda`) of the size you chose; `df -h` shows `/` usage; `free -h` total close to the allocated RAM.

📷 Insert your screenshots.

## Task 07 — Resource allocation check and stress testing
```bash
nproc && free -h && lscpu | head -20       # compare with VM settings
sudo apt install -y stress stress-ng
stress --cpu 2 --timeout 60                # load 2 CPU workers for 60 s
stress --vm 1 --vm-bytes 1G --timeout 60   # allocate 1 GB RAM
stress-ng --cpu 2 --vm 1 --vm-bytes 512M --timeout 60s --metrics-brief
```
Observe in a second terminal with `htop`/`vmstat 2`/`iostat -x 2` (`sudo apt install sysstat`). **Expected:** CPU near 100 % on the stressed cores; used RAM rises by the allocated amount and returns after the test. Keep `--vm-bytes` below the VM's RAM to avoid swapping/OOM kill.

## Task 08 — Snapshots
**Procedure:** *Machine → Take Snapshot* ("Clean install") → change something (create `~/before.txt`, install a package) → take snapshot 2 → *Snapshots → Restore* "Clean install".
**Expected:** after restoring, changes made after the snapshot are gone. Snapshots store differences (differencing disks); they consume host disk and slow I/O if chained deeply, and are not a substitute for backups.

## Task 09 — NAT networking
**Procedure:** *Settings → Network → Attached to: NAT*. In the guest: `ip a`, `ping -c 3 8.8.8.8`, `ping -c 3 google.com`, `curl -I https://example.com`.
**Expected:** guest gets `10.0.2.15`, internet works, but the guest is **not reachable** from LAN/host without port forwarding (*Advanced → Port Forwarding*, e.g. host 2222 → guest 22). NAT is safest: VM is hidden behind the host.

## Task 10 — Bridged networking
**Procedure:** *Attached to: Bridged Adapter* → choose the physical NIC. In the guest renew the lease (`sudo dhclient -r && sudo dhclient`) and run `ip a`.
**Expected:** the VM gets an address from the **router's** subnet (e.g. 192.168.x.x), is visible to other LAN devices and can host services reachable from them. Less isolated than NAT; may not work on some Wi-Fi/campus networks.

| | NAT | Bridged |
|---|---|---|
| IP | 10.0.2.x private | LAN subnet |
| Reachable from LAN | No (w/o forwarding) | Yes |
| Security | Higher | Lower |

## Task 11 — Running two VMs simultaneously
**Procedure:** Start VM1 (Mint) and VM2 (Ubuntu) with 2 GB RAM each; open Windows Task Manager (or `htop`/`free -h` on a Linux host) and watch `VirtualBoxVM.exe` processes while idle, then run `stress --cpu 1` in one VM.
**Analysis to write:** RAM is reserved per VM; CPU is time-shared by the host scheduler; disk I/O contends. Total allocated RAM must stay well below host RAM.
📷 Insert your Task Manager screenshot.

## Task 12 — Peripheral virtualization
**Procedure (requires Guest Additions):** *Devices → Shared Clipboard → Bidirectional*; *Drag and Drop → Bidirectional*; *Shared Folders → add* (host folder, *Auto-mount*, *Make Permanent*). In the guest: `sudo usermod -aG vboxsf $USER`, re-login, folder appears under `/media/sf_<name>`.
**Test:** copy text both ways; drag a file; create a file in the shared folder and see it on the host.

## Task 13 — Cloning and export/import (OVA)
- **Clone:** *Machine → Clone* → *Full clone* (independent copy) or *Linked clone* (shares parent disk via snapshot, small but depends on parent). Choose *Reinitialize MAC addresses*.
- **Export:** *File → Export Appliance* → OVF 2.0/OVA → portable single file with VM config + disks. **Import:** *File → Import Appliance*.
- **Difference:** cloning duplicates a VM on the same host; export/import moves a VM between hosts/products.

## Task 14 — Suspend, resume and shutdown
- **Save machine state** (*Close → Save the machine state*): RAM written to disk; resume exactly where you left off, instantly; no guest OS boot.
- **ACPI shutdown:** guest shuts down cleanly; next start does a full boot.
- **Power off:** like pulling the plug — risk of filesystem damage.
**Expected:** a terminal/editor opened before saving state is still open after resume; after shutdown it is not.

## Task 15 — Local VM vs Cloud VM
| Aspect | Local VM (VirtualBox) | Cloud VM (AWS EC2 / Azure VM / GCP Compute Engine) |
|---|---|---|
| Hardware | Your PC | Provider data centre |
| Cost | Free software, own hardware | Pay-as-you-go (per second/hour) |
| Scalability | Limited by host | Resize/scale out on demand |
| Availability | Host must be on | High availability, SLAs |
| Access | Console/local network | Public IP, SSH/RDP, over the Internet |
| Networking | NAT/Bridged | VPC/VNet, security groups/firewalls |
| Backup | Snapshots/OVA | Managed snapshots/images |
| Best for | Learning, testing | Production, hosting, elastic workloads |

## Task 16 — Linux commands: local vs cloud VM
```bash
ssh user@<host>                       # remote login (cloud: ssh -i key.pem ubuntu@<public-ip>)
chmod 400 key.pem                     # key must not be world-readable
scp file.txt user@<host>:/home/user/  # copy to remote
scp user@<host>:/var/log/syslog .     # copy from remote
systemctl status ssh                  # service state
sudo systemctl enable --now ssh       # start now and at boot
sudo systemctl restart ssh
df -h ; free -h ; htop                # same tools locally and in cloud
```
**Differences:** local VM — connect via NAT port forwarding/bridged IP, password login is common; cloud VM — key-based SSH, security group must allow port 22, public IP, root volume sized/billed by provider. The commands themselves are identical because both run Linux.
*I did not connect to any cloud provider while preparing this manual; perform the cloud part on a free-tier account yourself and attach your screenshots.*

---

## Conclusion
Virtual machines provide isolated, flexible environments. This lab covered VM creation, resource monitoring and stress testing, snapshots, NAT vs bridged networking, peripheral integration, cloning/export, state management and a comparison with cloud VMs.
