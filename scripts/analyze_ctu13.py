"""Audit du dispositif reseau ALPHANET sur CTU-13 (flux bidirectionnels).

Le detecteur n'utilise pas la colonne Label. Les labels servent uniquement
de verite terrain apres coup.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import metrics

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results" / "audit_metrics.json"

# Reseau surveille : prefixe public de l'universite CTU, qui joue le role
# du reseau d'ALPHANET dans cette capture.
INTERNAL_PREFIX = "147.32."
EXCLUDED_PORTS = {"53", "123"}
WEB_PORTS = {"80", "443", "8080", "8443"}
SERVICE_PORTS = WEB_PORTS | {"993", "995", "143", "110", "25", "587", "465", "22", "21", "3389"}
P2P_ALLOW = {"6881", "51413", "6889"}

SCENARIOS = [
    {
        "id": 1,
        "malware": "Neris",
        "file": "s01_neris.binetflow",
        "capture": "CTU-Malware-Capture-Botnet-42",
        "comportement": "IRC, spam, click-fraud",
    },
    {
        "id": 5,
        "malware": "Virut",
        "file": "s05_virut.binetflow",
        "capture": "CTU-Malware-Capture-Botnet-46",
        "comportement": "HTTP, spam, tentatives de connexion",
    },
    {
        "id": 11,
        "malware": "Rbot",
        "file": "s11_rbot.binetflow",
        "capture": "CTU-Malware-Capture-Botnet-52",
        "comportement": "IRC et inondation ICMP",
    },
    {
        "id": 12,
        "malware": "NSIS.ay",
        "file": "s12_nsis.binetflow",
        "capture": "CTU-Malware-Capture-Botnet-53",
        "comportement": "communication pair-a-pair",
    },
]


def is_internal(ip: str) -> bool:
    return ip.startswith(INTERNAL_PREFIX)


def parse_time(value: str) -> float:
    # 2011/08/10 09:46:53.047277 — le mois est constant, le jour suffit.
    return (
        int(value[8:10]) * 86400
        + int(value[11:13]) * 3600
        + int(value[14:16]) * 60
        + float(value[17:])
    )


def activity_of(label: str) -> str:
    if "-CC" in label:
        return "C2"
    if "SPAM" in label or "SMTP" in label:
        return "Spam"
    if "DNS" in label:
        return "DNS"
    if "ICMP" in label:
        return "Flood ICMP"
    if "P2P" in label:
        return "P2P"
    if "Attempt" in label:
        return "Tentatives"
    if "HTTP" in label or "WEB" in label or "SSL" in label:
        return "Web"
    return "Autre"


def orient(src: str, dst: str, sport: str, dport: str):
    src_in = is_internal(src)
    dst_in = is_internal(dst)
    if src_in and not dst_in:
        return src, dst, sport, dport, "sortant"
    if dst_in and not src_in:
        return dst, src, dport, sport, "entrant"
    if src_in and dst_in:
        return src, dst, sport, dport, "interne"
    return None


def cv_and_median_gap(times: list[float]) -> tuple[float, float] | None:
    if len(times) < 6:
        return None
    ordered = sorted(times)
    gaps = [b - a for a, b in zip(ordered, ordered[1:]) if b > a]
    if len(gaps) < 5:
        return None
    mean_gap = statistics.fmean(gaps)
    if mean_gap <= 0:
        return None
    deviation = statistics.pstdev(gaps)
    return deviation / mean_gap, statistics.median(gaps)


def analyze(scenario: dict) -> dict:
    path = DATA / scenario["file"]
    pair = {}
    hosts_per_remote = defaultdict(set)
    icmp = Counter()
    icmp_times = {}
    scan = {}
    p2p = {}
    udp_out = defaultdict(set)
    host_flows = Counter()
    host_bytes = Counter()
    infected = set()
    infected_bot_flows = Counter()
    cc_pairs = Counter()
    cc_flows = 0
    bot_flows = 0
    activity = Counter()
    first_bot = {}
    first_cc = {}
    rows = 0
    kept = 0

    def add_pair(key, pkts, nbytes, when):
        slot = pair.get(key)
        if slot is None:
            pair[key] = [1, pkts, nbytes, when, when]
        else:
            slot[0] += 1
            slot[1] += pkts
            slot[2] += nbytes
            if when < slot[3]:
                slot[3] = when
            if when > slot[4]:
                slot[4] = when

    with path.open("r", encoding="utf-8", errors="replace") as handle:
        header = handle.readline()
        if not header.startswith("StartTime"):
            raise SystemExit(f"entete inattendue: {path}")
        for line in handle:
            rows += 1
            parts = line.rstrip("\n").split(",")
            if len(parts) < 15:
                continue
            when = parse_time(parts[0])
            proto = parts[2]
            src = parts[3]
            sport = parts[4]
            dst = parts[6]
            dport = parts[7]
            try:
                pkts = int(parts[11]) if parts[11] else 0
                nbytes = int(parts[12]) if parts[12] else 0
            except ValueError:
                continue
            label = parts[14]
            located = orient(src, dst, sport, dport)
            if located is None:
                continue
            host, remote, host_port, remote_port, direction = located
            kept += 1
            host_flows[host] += 1
            host_bytes[host] += nbytes

            if "From-Botnet" in label:
                bot_flows += 1
                infected.add(host)
                infected_bot_flows[host] += 1
                activity[activity_of(label)] += 1
                previous = first_bot.get(host)
                if previous is None or when < previous:
                    first_bot[host] = when
                if "-CC" in label:
                    cc_flows += 1
                    service_port = remote_port if direction == "sortant" else host_port
                    cc_pairs[(host, remote, proto, service_port or "-")] += 1
                    previous_cc = first_cc.get(host)
                    if previous_cc is None or when < previous_cc:
                        first_cc[host] = when

            if proto == "icmp" and direction in ("interne", "sortant"):
                icmp_key = (host, remote)
                icmp[icmp_key] += 1
                if icmp[icmp_key] <= 80:
                    icmp_times.setdefault(icmp_key, []).append(when)

            if direction != "sortant":
                if direction == "entrant" and proto == "udp" and host_port.isdigit() and int(host_port) > 1024:
                    peers = p2p.get((host, host_port))
                    if peers is None:
                        p2p[(host, host_port)] = {remote}
                    else:
                        peers.add(remote)
                continue

            if proto == "udp":
                udp_out[host].add(remote)

            if not remote_port or remote_port in EXCLUDED_PORTS or proto not in ("tcp", "udp"):
                continue

            key = (host, remote, proto, remote_port)
            add_pair(key, pkts, nbytes, when)
            hosts_per_remote[remote].add(host)

            scan_key = (host, proto, remote_port)
            bucket = scan.get(scan_key)
            if bucket is None:
                scan[scan_key] = [1, pkts, {remote}]
            else:
                bucket[0] += 1
                bucket[1] += pkts
                bucket[2].add(remote)

            if rows % 1000000 == 0:
                print(f"  {scenario['id']}: {rows} lignes lues", flush=True)

    # Seconde lecture : horodatages des canaux assez repetes pour un beacon.
    candidates = {key for key, slot in pair.items() if 6 <= slot[0] <= 2000}
    times = defaultdict(list)
    if candidates:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            handle.readline()
            for line in handle:
                parts = line.rstrip("\n").split(",")
                if len(parts) < 15:
                    continue
                located = orient(parts[3], parts[6], parts[4], parts[7])
                if located is None or located[4] != "sortant":
                    continue
                host, remote, _host_port, remote_port, _direction = located
                proto = parts[2]
                if not remote_port or remote_port in EXCLUDED_PORTS or proto not in ("tcp", "udp"):
                    continue
                key = (host, remote, proto, remote_port)
                if key in candidates:
                    times[key].append(parse_time(parts[0]))

    beacon = []
    beacon_web = []
    beacon_rows = []
    excluded_beacon_ports = SERVICE_PORTS | P2P_ALLOW
    for key in candidates:
        stats = cv_and_median_gap(times.get(key, []))
        if stats is None:
            continue
        variation, median_gap = stats
        host, remote, proto, port = key
        flows = pair[key][0]
        ordered = sorted(times[key])
        beacon_rows.append(
            {
                "host": host,
                "remote": remote,
                "port": port,
                "cv": variation,
                "median": median_gap,
                "excluded_ports": excluded_beacon_ports,
            }
        )
        if variation <= 0.40 and 5 <= median_gap <= 900 and port not in SERVICE_PORTS and port not in P2P_ALLOW:
            beacon.append(
                {
                    "host": host,
                    "remote": remote,
                    "proto": proto,
                    "port": port,
                    "flows": flows,
                    "cv": round(variation, 3),
                    "period_s": round(median_gap, 1),
                    "detect_at": ordered[5],
                    "rule": "beacon",
                }
            )
        elif (
            port in WEB_PORTS
            and 6 <= flows <= 40
            and variation <= 0.50
            and 10 <= median_gap <= 900
            and len(hosts_per_remote[remote]) == 1
        ):
            beacon_web.append(
                {
                    "host": host,
                    "remote": remote,
                    "proto": proto,
                    "port": port,
                    "flows": flows,
                    "cv": round(variation, 3),
                    "period_s": round(median_gap, 1),
                    "detect_at": ordered[5],
                    "rule": "beacon web",
                }
            )

    rare = []
    for key, slot in pair.items():
        count = slot[0]
        if not (5 <= count <= 40):
            continue
        host, remote, proto, port = key
        if proto != "tcp" or port in SERVICE_PORTS or port in EXCLUDED_PORTS:
            continue
        if len(hosts_per_remote[remote]) != 1:
            continue
        if slot[4] - slot[3] < 60:
            continue
        rare.append(
            {
                "host": host,
                "remote": remote,
                "proto": proto,
                "port": port,
                "flows": count,
                "detect_at": slot[3],
                "rule": "destination rare",
            }
        )

    # Canal dedie : une seule machine du reseau parle a cette destination.
    # C'est le signal qui reste quand le C2 HTTP n'est pas periodique.
    dedicated = []
    dedicated_rows = []
    for key, slot in pair.items():
        count = slot[0]
        host, remote, proto, port = key
        if port in EXCLUDED_PORTS or port in P2P_ALLOW:
            continue
        if len(hosts_per_remote[remote]) != 1:
            continue
        span = slot[4] - slot[3]
        dedicated_rows.append(
            {
                "host": host,
                "remote": remote,
                "port": port,
                "flows": count,
                "span": span,
                "web": port in WEB_PORTS,
                "service": port in SERVICE_PORTS,
            }
        )
        if port in WEB_PORTS:
            # Le C2 HTTP de Neris est long et exclusif, mais pas periodique.
            if count < 30 or span < 300:
                continue
        else:
            if port in SERVICE_PORTS or count < 6 or span < 60:
                continue
        dedicated.append(
            {
                "host": host,
                "remote": remote,
                "proto": proto,
                "port": port,
                "flows": count,
                "detect_at": slot[3],
                "rule": "canal dedie",
            }
        )

    icmp_rows = [{"host": host, "flows": count} for (host, _remote), count in icmp.items()]
    flood_hosts = {}
    for (host, remote), count in icmp.items():
        if count >= 80:
            seen = icmp_times.get((host, remote), [])
            detect_at = seen[-1] if len(seen) >= 80 else None
            flood_hosts.setdefault(host, []).append(
                {"remote": remote, "flows": count, "detect_at": detect_at}
            )

    scan_rows = []
    scan_hosts = {}
    for (host, proto, port), (count, pkts, remotes) in scan.items():
        unique = len(remotes)
        avg_pkts = pkts / count if count else 0
        scan_rows.append({"host": host, "destinations": unique, "avg_pkts": avg_pkts})
        if unique < 40:
            continue
        if avg_pkts > 3:
            continue
        scan_hosts.setdefault(host, []).append(
            {"proto": proto, "port": port, "destinations": unique, "flows": count}
        )

    p2p_hosts = {}
    p2p_pairs = set()
    p2p_rows = []
    for (host, port), peers in p2p.items():
        if port in P2P_ALLOW:
            continue
        p2p_rows.append({"host": host, "peers": len(peers), "udp_out": len(udp_out[host])})
        if not (30 <= len(peers) <= 2000):
            continue
        if len(udp_out[host]) < 15:
            continue
        p2p_hosts.setdefault(host, []).append({"port": port, "peers": len(peers)})
        for peer in peers:
            p2p_pairs.add((host, peer))

    def pair_set(alerts):
        return {(item["host"], item["remote"]) for item in alerts}

    beacon_pairs = pair_set(beacon)
    web_pairs = pair_set(beacon_web)
    rare_pairs = pair_set(rare)
    dedicated_pairs = pair_set(dedicated)
    c2_pairs = beacon_pairs | dedicated_pairs | p2p_pairs
    c2_hosts = {host for host, _remote in c2_pairs}
    flood_set = set(flood_hosts)
    scan_set = set(scan_hosts)
    any_hosts = c2_hosts | flood_set | scan_set
    gt_cc = {(host, remote) for host, remote, _proto, _port in cc_pairs}

    def recall(hit, base):
        return round(len(hit) / len(base), 4) if base else None

    def precision(hit, alerted):
        return round(len(hit) / len(alerted), 4) if alerted else None

    matched_cc = gt_cc & c2_pairs
    matched_direct = gt_cc & (beacon_pairs | dedicated_pairs)
    infected_hit_any = infected & any_hosts
    infected_hit_c2 = infected & c2_hosts
    fp_hosts = sorted(any_hosts - infected)
    fp_c2_hosts = sorted(c2_hosts - infected)

    volume_rank = {
        host: rank
        for rank, (host, _count) in enumerate(host_flows.most_common(), start=1)
    }

    def delay_for(host: str) -> float | None:
        start = first_cc.get(host, first_bot.get(host))
        if start is None:
            return None
        moments = []
        for bucket in (beacon, dedicated):
            for item in bucket:
                if item["host"] == host and item.get("detect_at") is not None:
                    moments.append(item["detect_at"])
        for item in flood_hosts.get(host, []):
            if item.get("detect_at") is not None:
                moments.append(item["detect_at"])
        if not moments:
            return None
        return round(min(moments) - start, 1)

    host_details = []
    for host in sorted(infected):
        reasons = []
        if any(item["host"] == host for item in beacon):
            reasons.append("beacon")
        if any(item["host"] == host for item in dedicated):
            reasons.append("canal dedie")
        if host in p2p_hosts:
            reasons.append("pair-a-pair")
        if host in flood_hosts:
            reasons.append("flood ICMP")
        if host in scan_hosts:
            reasons.append("scan")
        cc_remotes = sorted(remote for (h, remote) in gt_cc if h == host)
        found_remotes = sorted(remote for (h, remote) in matched_cc if h == host)
        direct_remotes = sorted(remote for (h, remote) in matched_direct if h == host)
        host_details.append(
            {
                "host": host,
                "botnet_flows": infected_bot_flows[host],
                "cc_flows": sum(count for (h, _r, _p, _port), count in cc_pairs.items() if h == host),
                "cc_remotes": cc_remotes,
                "cc_remotes_found": found_remotes,
                "cc_remotes_found_direct": direct_remotes,
                "rules": reasons,
                "volume_rank": volume_rank.get(host),
                "volume_flows": host_flows[host],
                "delay_s": delay_for(host),
            }
        )

    def trim_pairs(items, limit=12):
        ranked = sorted(items, key=lambda item: item["flows"], reverse=True)[:limit]
        trimmed = []
        for item in ranked:
            copied = {k: v for k, v in item.items() if k != "detect_at"}
            copied["is_c2"] = (item["host"], item["remote"]) in gt_cc
            trimmed.append(copied)
        return trimmed

    fp_examples = []
    for host in fp_hosts[:8]:
        reasons = []
        if host in flood_hosts:
            reasons.append("flood ICMP")
        if host in scan_hosts:
            reasons.append("scan")
        if any(item["host"] == host for item in beacon):
            reasons.append("beacon")
        if any(item["host"] == host for item in dedicated):
            reasons.append("canal dedie")
        if host in p2p_hosts:
            reasons.append("pair-a-pair")
        fp_examples.append(
            {
                "host": host,
                "flows": host_flows[host],
                "rules": reasons,
            }
        )

    top_volume = [
        {"host": host, "flows": count, "infected": host in infected}
        for host, count in host_flows.most_common(5)
    ]

    host_universe = set(host_flows)
    direct_pairs = metrics.c2_predictions(beacon_pairs, dedicated_pairs)
    channel_universe = {(item[0], item[1]) for item in pair}
    channel_universe |= gt_cc | direct_pairs
    destination_universe = {remote for _host, remote in channel_universe}

    def pack_confusion(block: dict, kind: str) -> dict:
        packed = {key: value for key, value in block.items() if key != "false_negatives"}
        missed = block["false_negatives"]
        if kind == "channel":
            packed["missed"] = [
                {
                    "host": host,
                    "remote": remote,
                    "flows": sum(
                        count
                        for (left, right, _proto, _port), count in cc_pairs.items()
                        if left == host and right == remote
                    ),
                }
                for host, remote in missed
            ]
        else:
            packed["missed"] = missed
        return packed

    host_confusion = pack_confusion(metrics.confusion(infected, any_hosts, host_universe), "host")
    c2_confusion = pack_confusion(metrics.confusion(gt_cc, direct_pairs, channel_universe), "channel")
    c2_destination = pack_confusion(
        metrics.confusion(
            {remote for _host, remote in gt_cc},
            {remote for _host, remote in direct_pairs},
            destination_universe,
        ),
        "host",
    )
    rule_sets = {
        "beacon": {item["host"] for item in beacon},
        "canal_dedie": {item["host"] for item in dedicated},
        "pair_a_pair": set(p2p_hosts),
        "flood_icmp": set(flood_hosts),
        "scan": set(scan_hosts),
    }
    rules_eval = {}
    for name, hosts in rule_sets.items():
        entry = {
            "identifies_c2": name in {"beacon", "canal_dedie"},
            "host": pack_confusion(metrics.confusion(infected, hosts, host_universe), "host"),
            "c2_channel": None,
        }
        if name == "beacon":
            entry["c2_channel"] = pack_confusion(
                metrics.confusion(gt_cc, beacon_pairs, channel_universe), "channel"
            )
        elif name == "canal_dedie":
            entry["c2_channel"] = pack_confusion(
                metrics.confusion(gt_cc, dedicated_pairs, channel_universe), "channel"
            )
        rules_eval[name] = entry

    sensitivity = metrics.sensitivity_report(
        beacon_rows,
        dedicated_rows,
        p2p_rows,
        icmp_rows,
        scan_rows,
        infected,
        gt_cc,
        host_universe,
        channel_universe,
    )

    result = {
        "scenario": scenario["id"],
        "malware": scenario["malware"],
        "capture": scenario["capture"],
        "comportement": scenario["comportement"],
        "file": scenario["file"],
        "flows_total": rows,
        "flows_reseau_surveille": kept,
        "internal_hosts": len(host_flows),
        "botnet_flows": bot_flows,
        "cc_flows": cc_flows,
        "botnet_share_pct": round(100 * bot_flows / rows, 4) if rows else 0,
        "activity": dict(activity),
        "infected_hosts": sorted(infected),
        "c2_channels": [
            {"host": host, "remote": remote, "proto": proto, "port": port, "flows": count}
            for (host, remote, proto, port), count in cc_pairs.most_common()
        ],
        "host_details": host_details,
        "beacon_examples": trim_pairs(beacon),
        "dedicated_examples": trim_pairs(dedicated, limit=8),
        "dedicated_hits": trim_pairs(
            [item for item in dedicated if (item["host"], item["remote"]) in gt_cc],
            limit=20,
        ),
        "dedicated_top_hosts": [
            {
                "host": host,
                "channels": count,
                "infected": host in infected,
            }
            for host, count in Counter(item["host"] for item in dedicated).most_common(6)
        ],
        "flood": {
            host: [{"remote": item["remote"], "flows": item["flows"]} for item in items]
            for host, items in flood_hosts.items()
        },
        "scan_examples": {
            host: items[:3] for host, items in list(scan_hosts.items())[:8]
        },
        "p2p": p2p_hosts,
        "fp_examples": fp_examples,
        "top_volume": top_volume,
        "evaluation_units": {
            "host": "Hote interne du prefixe 147.32.0.0/16 observe dans la capture.",
            "host_positive": "L'hote apparait dans au moins un flux From-Botnet.",
            "host_predicted": "L'hote declenche au moins une des cinq regles.",
            "c2_channel": "Couple (hote interne, destination) d'un flux sortant, ou couple present dans un libelle -CC.",
            "c2_positive": "Le couple apparait dans un flux From-Botnet dont le libelle contient -CC.",
            "c2_predicted": "Le couple est retenu par le beacon ou par le canal dedie. Le pair-a-pair et le flood ICMP ne comptent pas.",
            "c2_destination": "Adresse de destination, tous hotes confondus. Mesure secondaire : un vrai C2 vu depuis le mauvais hote compterait encore.",
        },
        "host_confusion": host_confusion,
        "c2_confusion": c2_confusion,
        "c2_destination_confusion": c2_destination,
        "rules": rules_eval,
        "sensitivity": sensitivity,
        "metrics": {
            "infected_hosts": len(infected),
            "alerted_hosts": len(any_hosts),
            "c2_alerted_hosts": len(c2_hosts),
            "host_recall": recall(infected_hit_any, infected),
            "host_precision": precision(infected_hit_any, any_hosts),
            "c2_host_recall": recall(infected_hit_c2, infected),
            "c2_host_precision": precision(infected & c2_hosts, c2_hosts),
            "c2_channel_recall": recall(matched_cc, gt_cc),
            "c2_channel_recall_direct": recall(matched_direct, gt_cc),
            "c2_channel_precision": precision(matched_cc, c2_pairs),
            "c2_direct_precision": precision(matched_direct, beacon_pairs | dedicated_pairs),
            "c2_flow_recall_direct": round(
                sum(count for (host, remote, _proto, _port), count in cc_pairs.items() if (host, remote) in matched_direct)
                / cc_flows,
                4,
            ) if cc_flows else None,
            "false_positive_hosts": len(fp_hosts),
            "false_positive_c2_hosts": len(fp_c2_hosts),
            "beacon_pairs": len(beacon_pairs),
            "dedicated_pairs": len(dedicated_pairs),
            "dedicated_hosts": len({item["host"] for item in dedicated}),
            "rejected_web_beacon_hosts": len({item["host"] for item in beacon_web}),
            "rejected_rare_hosts": len({item["host"] for item in rare}),
            "p2p_pairs": len(p2p_pairs),
            "p2p_hosts": len(p2p_hosts),
            "scan_hosts": len(scan_hosts),
            "flood_hosts": len(flood_hosts),
            "beacon_hosts": len({item["host"] for item in beacon}),
            "beacon_web_hosts": len({item["host"] for item in beacon_web}),
            "rare_hosts": len({item["host"] for item in rare}),
        },
    }
    print(
        f"scenario {scenario['id']} {scenario['malware']}: "
        f"hotes infectes {len(infected)}, rappel hote {result['metrics']['host_recall']}, "
        f"rappel C2 {result['metrics']['c2_channel_recall']}, "
        f"precision hote {result['metrics']['host_precision']}",
        flush=True,
    )
    return result


def build_summary(results: list[dict]) -> dict:
    return {
        "unit_note": (
            "Les totaux additionnent les observations de chaque scenario. "
            "Les adresses ne sont pas dedupliquees d'une capture a l'autre."
        ),
        "host": metrics.pool_counts([item["host_confusion"] for item in results]),
        "c2_channel": metrics.pool_counts([item["c2_confusion"] for item in results]),
        "c2_destination": metrics.pool_counts([item["c2_destination_confusion"] for item in results]),
        "scenarios": [
            {
                "scenario": item["scenario"],
                "malware": item["malware"],
                "host": {
                    key: item["host_confusion"][key]
                    for key in ("tp", "fp", "tn", "fn", "precision", "recall", "specificity", "f1", "accuracy")
                },
                "c2_channel": {
                    key: item["c2_confusion"][key]
                    for key in ("tp", "fp", "tn", "fn", "precision", "recall", "specificity", "f1", "accuracy", "universe")
                },
            }
            for item in results
        ],
    }


def main() -> None:
    from plot_results import write_figures

    results = []
    for scenario in SCENARIOS:
        print(f"analyse {scenario['file']}", flush=True)
        results.append(analyze(scenario))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    summary = build_summary(results)
    summary_path = OUT.parent / "evaluation_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    figures = write_figures(results, summary, OUT.parent / "figures")
    print(f"ecrit {OUT}", flush=True)
    print(f"ecrit {summary_path}", flush=True)
    for figure in figures:
        print(f"figure {figure}", flush=True)


if __name__ == "__main__":
    main()
