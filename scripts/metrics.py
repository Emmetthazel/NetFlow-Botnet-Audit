"""Mesures d'evaluation du dispositif ALPHANET.

Les fonctions de ce module ne lisent pas les captures. Elles servent a la
fois au calcul sur CTU-13 et aux tests unitaires.
"""

from __future__ import annotations


def is_infected_flow(label: str) -> bool:
    """Un flux From-Botnet designe une activite partie de l'hote infecte.

    To-Botnet n'est pas retenu : ce sont des machines externes qui parlent
    vers le botnet, pas des hotes du reseau surveille.
    """
    return "From-Botnet" in (label or "")


def is_c2_flow(label: str) -> bool:
    """Canal de commande : flux From-Botnet dont le libelle contient -CC."""
    return is_infected_flow(label) and "-CC" in label


def safe_int(value: str) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _rate(numerator: int, denominator: int):
    if denominator <= 0:
        return None
    return round(numerator / denominator, 4)


def f1_score(tp: int, fp: int, fn: int):
    if tp + fp == 0 or tp + fn == 0:
        return None
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    if precision + recall == 0:
        return 0.0
    return round(2 * precision * recall / (precision + recall), 4)


def confusion(truth: set, predicted: set, universe: set) -> dict:
    """Matrice sur un univers ferme.

    truth et predicted doivent decrire le meme type d'objet (hote, ou couple
    hote-destination). L'univers est elargi s'il lui manque un element, afin
    qu'un vrai positif ne disparaisse pas du denominateur.
    """
    truth = set(truth)
    predicted = set(predicted)
    universe = set(universe) | truth | predicted
    tp_set = truth & predicted
    fp_set = predicted - truth
    fn_set = truth - predicted
    tn_set = universe - truth - predicted
    tp, fp, fn, tn = len(tp_set), len(fp_set), len(fn_set), len(tn_set)
    precision = _rate(tp, tp + fp)
    recall = _rate(tp, tp + fn)
    specificity = _rate(tn, tn + fp)
    accuracy = _rate(tp + tn, len(universe))
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1_score(tp, fp, fn),
        "accuracy": accuracy,
        "universe": len(universe),
        "false_negatives": sorted(fn_set, key=str),
    }


def pool_counts(blocks: list[dict]) -> dict:
    """Somme des effectifs de plusieurs scenarios, puis recalcul des taux.

    Les hotes ne sont pas fusionnes d'une capture a l'autre : chaque scenario
    est une observation independante. Sommer les IP uniques serait faux, les
    memes adresses de laboratoire revenant d'une experience a l'autre.
    """
    tp = sum(block["tp"] for block in blocks)
    fp = sum(block["fp"] for block in blocks)
    tn = sum(block["tn"] for block in blocks)
    fn = sum(block["fn"] for block in blocks)
    universe = tp + fp + tn + fn
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": _rate(tp, tp + fp),
        "recall": _rate(tp, tp + fn),
        "specificity": _rate(tn, tn + fp),
        "f1": f1_score(tp, fp, fn),
        "accuracy": _rate(tp + tn, universe),
        "universe": universe,
        "scenarios": len(blocks),
    }


def c2_predictions(beacon_pairs: set, dedicated_pairs: set) -> set:
    """Seuls le beacon et le canal dedie nomment une destination C2.

    Le pair-a-pair et le flood ICMP ne comptent pas comme une identification
    de serveur de commande.
    """
    return set(beacon_pairs) | set(dedicated_pairs)


def _host_scores(infected: set, alerted: set, universe: set) -> dict:
    scored = confusion(infected, alerted, universe)
    scored.pop("false_negatives", None)
    missed = sorted(infected - alerted)
    scored["missed_hosts"] = missed
    scored["detected_infected"] = len(infected & alerted)
    scored["alerted"] = len(alerted)
    return scored


def beacon_alerts(rows: list[dict], cv_max: float) -> tuple[set, set]:
    hosts = set()
    channels = set()
    for row in rows:
        if row["port"] in row["excluded_ports"]:
            continue
        if not (5 <= row["median"] <= 900):
            continue
        if row["cv"] <= cv_max:
            hosts.add(row["host"])
            channels.add((row["host"], row["remote"]))
    return hosts, channels


def dedicated_alerts(
    rows: list[dict],
    web_min_flows: int,
    web_min_span: float,
    other_min_flows: int,
    other_min_span: float,
) -> tuple[set, set]:
    hosts = set()
    channels = set()
    for row in rows:
        if row["web"]:
            ok = row["flows"] >= web_min_flows and row["span"] >= web_min_span
        elif row["service"]:
            ok = False
        else:
            ok = row["flows"] >= other_min_flows and row["span"] >= other_min_span
        if ok:
            hosts.add(row["host"])
            channels.add((row["host"], row["remote"]))
    return hosts, channels


def p2p_hosts_at(rows: list[dict], min_peers: int, min_udp_out: int = 15, max_peers: int = 2000) -> set:
    return {
        row["host"]
        for row in rows
        if min_peers <= row["peers"] <= max_peers and row["udp_out"] >= min_udp_out
    }


def icmp_hosts_at(rows: list[dict], min_flows: int) -> set:
    return {row["host"] for row in rows if row["flows"] >= min_flows}


def scan_hosts_at(rows: list[dict], min_destinations: int, max_avg_pkts: float = 3) -> set:
    return {
        row["host"]
        for row in rows
        if row["destinations"] >= min_destinations and row["avg_pkts"] <= max_avg_pkts
    }


def _compact(scored: dict) -> dict:
    return {
        "tp": scored["tp"],
        "fp": scored["fp"],
        "fn": scored["fn"],
        "precision": scored["precision"],
        "recall": scored["recall"],
        "f1": scored["f1"],
    }


def sensitivity_report(
    beacon_rows: list[dict],
    dedicated_rows: list[dict],
    p2p_rows: list[dict],
    icmp_rows: list[dict],
    scan_rows: list[dict],
    infected: set,
    gt_channels: set,
    host_universe: set,
    channel_universe: set,
) -> dict:
    """Effet de chaque seuil, les autres conditions de la regle restant fixes.

    Ce balayage est fait sur les memes captures que l'evaluation. Ce n'est
    pas une validation sur des donnees tenues a l'ecart.
    """
    beacon = []
    for cv_max in (0.20, 0.30, 0.40, 0.50, 0.60, 0.80):
        hosts, channels = beacon_alerts(beacon_rows, cv_max)
        beacon.append(
            {
                "cv_max": cv_max,
                "current": cv_max == 0.40,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": _compact(confusion(gt_channels, channels, channel_universe)),
            }
        )

    dedicated_web = []
    for min_flows in (10, 20, 30, 50, 100):
        hosts, channels = dedicated_alerts(dedicated_rows, min_flows, 300, 6, 60)
        dedicated_web.append(
            {
                "web_min_flows": min_flows,
                "current": min_flows == 30,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": _compact(confusion(gt_channels, channels, channel_universe)),
            }
        )

    dedicated_other = []
    for min_flows in (4, 6, 10, 20):
        hosts, channels = dedicated_alerts(dedicated_rows, 30, 300, min_flows, 60)
        dedicated_other.append(
            {
                "other_min_flows": min_flows,
                "current": min_flows == 6,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": _compact(confusion(gt_channels, channels, channel_universe)),
            }
        )

    p2p = []
    for min_peers in (10, 30, 50, 100, 200):
        hosts = p2p_hosts_at(p2p_rows, min_peers)
        p2p.append(
            {
                "min_peers": min_peers,
                "current": min_peers == 30,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": None,
            }
        )

    flood = []
    for min_flows in (20, 40, 80, 200, 500):
        hosts = icmp_hosts_at(icmp_rows, min_flows)
        flood.append(
            {
                "min_flows": min_flows,
                "current": min_flows == 80,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": None,
            }
        )

    scan = []
    for min_destinations in (20, 40, 80):
        hosts = scan_hosts_at(scan_rows, min_destinations)
        scan.append(
            {
                "min_destinations": min_destinations,
                "current": min_destinations == 40,
                "host": _compact(_host_scores(infected, hosts, host_universe)),
                "c2_channel": None,
            }
        )

    return {
        "note": (
            "Un seul seuil varie a la fois. Les autres conditions restent celles "
            "du dispositif evalue. Mesure sur les memes scenarios : ce n'est pas "
            "une validation independante, et aucun seuil n'est retenu d'apres ce balayage."
        ),
        "beacon_cv": beacon,
        "dedicated_web_min_flows": dedicated_web,
        "dedicated_other_min_flows": dedicated_other,
        "p2p_min_peers": p2p,
        "icmp_min_flows": flood,
        "scan_min_destinations": scan,
    }
