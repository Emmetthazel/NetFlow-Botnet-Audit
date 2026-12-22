"""Quick label and host profile of a CTU-13 binetflow file."""
import collections
import sys

path = sys.argv[1]
labels = collections.Counter()
botnet_ips = collections.Counter()
from_bot_dst = collections.Counter()
from_bot_dport = collections.Counter()
n = 0
with open(path, "r", encoding="utf-8", errors="replace") as f:
    header = f.readline()
    for line in f:
        n += 1
        parts = line.rstrip("\n").split(",")
        if len(parts) < 15:
            continue
        src, dst, dport, label = parts[3], parts[6], parts[7], parts[14]
        # label family
        lab = label
        if "From-Botnet" in lab:
            key = "From-Botnet"
            botnet_ips[src] += 1
            from_bot_dst[dst] += 1
            from_bot_dport[dport] += 1
        elif "To-Botnet" in lab:
            key = "To-Botnet"
            botnet_ips[dst] += 1
        elif "From-Normal" in lab or lab.startswith("flow=Normal") or "Normal" in lab:
            key = "Normal"
        elif "Background" in lab:
            key = "Background"
        else:
            key = lab[:40]
        labels[key] += 1

print("rows", n)
print("labels", labels.most_common(12))
print("botnet endpoint counts (top 15)")
for ip, c in botnet_ips.most_common(15):
    print(f"  {ip} {c}")
print("from-botnet destinations top 15")
for ip, c in from_bot_dst.most_common(15):
    print(f"  {ip} {c}")
print("from-botnet dports top 15")
for p, c in from_bot_dport.most_common(15):
    print(f"  {p} {c}")
