import math
from collections import Counter
from typing import Any


FEATURE_NAMES = [
    'weekday_name',
    'availability_status',
    'teaching_conflict',
    'duty_count_4weeks',
    'teacher_active',
]

NUMERIC_FEATURES = {'duty_count_4weeks'}

FEATURE_LABELS = {
    'weekday_name': 'Hari',
    'availability_status': 'Ketersediaan',
    'teaching_conflict': 'Bentrok Mengajar',
    'duty_count_4weeks': 'Jumlah Piket 4 Minggu',
    'teacher_active': 'Status Aktif',
}


def entropy(labels: list[str]) -> float:
    """Hitung Shannon entropy dari daftar label."""
    total = len(labels)
    if total == 0:
        return 0.0
    counts = Counter(labels)
    ent = 0.0
    for count in counts.values():
        p = count / total
        if p > 0:
            ent -= p * math.log2(p)
    return ent


def split_info(partition_sizes: list[int], total: int) -> float:
    """Hitung Split Information untuk normalisasi Gain Ratio C4.5."""
    if total == 0:
        return 0.0
    si = 0.0
    for size in partition_sizes:
        if size > 0:
            p = size / total
            si -= p * math.log2(p)
    return si


def _majority_label(labels: list[str]) -> str:
    counts = Counter(labels)
    # Tie-break deterministik: pilih jumlah terbanyak, lalu alfabetis
    return sorted(counts.items(), key=lambda x: (-x[1], x[0]))[0][0]


def _best_numeric_split(
    samples: list[dict[str, Any]],
    feature: str,
    target_key: str,
    base_entropy: float,
) -> tuple[float, float | None, dict[str, list[dict[str, Any]]]]:
    """Cari threshold terbaik untuk atribut numerik menggunakan Gain Ratio."""
    total = len(samples)
    sorted_vals = sorted({float(s[feature]) for s in samples})
    if len(sorted_vals) < 2:
        return 0.0, None, {}

    best_ratio = 0.0
    best_threshold = None
    best_partitions: dict[str, list[dict[str, Any]]] = {}

    for i in range(len(sorted_vals) - 1):
        threshold = (sorted_vals[i] + sorted_vals[i + 1]) / 2.0
        left = [s for s in samples if float(s[feature]) <= threshold]
        right = [s for s in samples if float(s[feature]) > threshold]
        if not left or not right:
            continue

        weighted_ent = (
            (len(left) / total) * entropy([s[target_key] for s in left])
            + (len(right) / total) * entropy([s[target_key] for s in right])
        )
        gain = base_entropy - weighted_ent
        si = split_info([len(left), len(right)], total)
        if si <= 1e-12:
            continue
        ratio = gain / si
        if ratio > best_ratio:
            best_ratio = ratio
            best_threshold = threshold
            best_partitions = {
                f'<= {threshold:g}': left,
                f'> {threshold:g}': right,
            }

    return best_ratio, best_threshold, best_partitions


def _best_categorical_split(
    samples: list[dict[str, Any]],
    feature: str,
    target_key: str,
    base_entropy: float,
) -> tuple[float, dict[str, list[dict[str, Any]]]]:
    """Hitung Gain Ratio untuk atribut kategorikal."""
    total = len(samples)
    groups: dict[str, list[dict[str, Any]]] = {}
    for s in samples:
        val = str(s[feature])
        groups.setdefault(val, []).append(s)

    if len(groups) < 2:
        return 0.0, {}

    weighted_ent = 0.0
    sizes = []
    for subset in groups.values():
        sizes.append(len(subset))
        weighted_ent += (len(subset) / total) * entropy([s[target_key] for s in subset])

    gain = base_entropy - weighted_ent
    si = split_info(sizes, total)
    if si <= 1e-12:
        return 0.0, {}

    return gain / si, groups


def compute_root_gain_ratios(
    samples: list[dict[str, Any]],
    features: list[str] | None = None,
    target_key: str = 'target_label',
) -> dict[str, float]:
    """Hitung Gain Ratio setiap fitur pada root dataset untuk informasi evaluasi."""
    if not samples:
        return {}
    features = features or FEATURE_NAMES
    base_ent = entropy([s[target_key] for s in samples])
    ratios: dict[str, float] = {}
    for feat in features:
        if feat in NUMERIC_FEATURES:
            ratio, _, _ = _best_numeric_split(samples, feat, target_key, base_ent)
        else:
            ratio, _ = _best_categorical_split(samples, feat, target_key, base_ent)
        ratios[feat] = round(ratio, 4)
    return ratios


def build_c45_tree(
    samples: list[dict[str, Any]],
    features: list[str] | None = None,
    target_key: str = 'target_label',
    max_depth: int = 6,
    min_samples_split: int = 2,
    depth: int = 0,
) -> dict[str, Any]:
    """Bangun pohon keputusan C4.5 berbasis Gain Ratio secara rekursif."""
    if features is None:
        features = list(FEATURE_NAMES)

    labels = [s[target_key] for s in samples]
    majority = _majority_label(labels)
    class_dist = dict(Counter(labels))

    # Kasus dasar: semua label sama
    if len(set(labels)) == 1:
        return {
            'type': 'leaf',
            'label': labels[0],
            'samples': len(samples),
            'distribution': class_dist,
        }

    # Kasus dasar: tidak ada fitur tersisa, kedalaman maksimal, atau sampel terlalu sedikit
    if not features or depth >= max_depth or len(samples) < min_samples_split:
        return {
            'type': 'leaf',
            'label': majority,
            'samples': len(samples),
            'distribution': class_dist,
        }

    base_ent = entropy(labels)
    best_feature = None
    best_ratio = 0.0
    best_threshold = None
    best_partitions: dict[str, list[dict[str, Any]]] = {}
    is_numeric = False

    for feat in features:
        if feat in NUMERIC_FEATURES:
            ratio, threshold, partitions = _best_numeric_split(samples, feat, target_key, base_ent)
            if ratio > best_ratio and partitions:
                best_ratio = ratio
                best_feature = feat
                best_threshold = threshold
                best_partitions = partitions
                is_numeric = True
        else:
            ratio, partitions = _best_categorical_split(samples, feat, target_key, base_ent)
            if ratio > best_ratio and partitions:
                best_ratio = ratio
                best_feature = feat
                best_threshold = None
                best_partitions = partitions
                is_numeric = False

    if best_feature is None or best_ratio <= 1e-9:
        return {
            'type': 'leaf',
            'label': majority,
            'samples': len(samples),
            'distribution': class_dist,
        }

    remaining_features = (
        features if is_numeric else [f for f in features if f != best_feature]
    )

    if is_numeric:
        children = {}
        for branch_key, subset in best_partitions.items():
            children[branch_key] = build_c45_tree(
                subset,
                remaining_features,
                target_key=target_key,
                max_depth=max_depth,
                min_samples_split=min_samples_split,
                depth=depth + 1,
            )
        return {
            'type': 'node',
            'feature': best_feature,
            'feature_label': FEATURE_LABELS.get(best_feature, best_feature),
            'split_type': 'numeric',
            'threshold': best_threshold,
            'gain_ratio': round(best_ratio, 4),
            'majority_label': majority,
            'samples': len(samples),
            'distribution': class_dist,
            'children': children,
        }

    children = {}
    for branch_val, subset in sorted(best_partitions.items()):
        children[branch_val] = build_c45_tree(
            subset,
            remaining_features,
            target_key=target_key,
            max_depth=max_depth,
            min_samples_split=min_samples_split,
            depth=depth + 1,
        )

    return {
        'type': 'node',
        'feature': best_feature,
        'feature_label': FEATURE_LABELS.get(best_feature, best_feature),
        'split_type': 'categorical',
        'gain_ratio': round(best_ratio, 4),
        'majority_label': majority,
        'samples': len(samples),
        'distribution': class_dist,
        'children': children,
    }


def predict_one(tree: dict[str, Any], sample: dict[str, Any]) -> str:
    """Klasifikasikan satu sampel menggunakan pohon C4.5 hasil training."""
    node = tree
    while node.get('type') == 'node':
        feature = node['feature']
        split_type = node.get('split_type', 'categorical')
        children = node.get('children', {})

        if split_type == 'numeric':
            threshold = node['threshold']
            val = float(sample.get(feature, 0))
            branch = f'<= {threshold:g}' if val <= threshold else f'> {threshold:g}'
            if branch in children:
                node = children[branch]
            else:
                return node.get('majority_label', 'Tidak Layak')
        else:
            val = str(sample.get(feature, ''))
            if val in children:
                node = children[val]
            else:
                return node.get('majority_label', 'Tidak Layak')

    return node.get('label', 'Tidak Layak')


def extract_rules(tree: dict[str, Any], prefix: list[str] | None = None) -> list[str]:
    """Ekstrak aturan IF-THEN yang mudah dibaca dari struktur pohon C4.5."""
    if not tree:
        return []
    prefix = prefix or []
    if tree.get('type') == 'leaf':
        cond_str = ' DAN '.join(prefix) if prefix else 'SEMUA KONDISI'
        return [f'JIKA {cond_str} MAKA {tree["label"]} (n={tree.get("samples", 0)})']

    rules: list[str] = []
    feat_label = tree.get('feature_label', tree.get('feature', ''))
    for branch_key, child in tree.get('children', {}).items():
        if tree.get('split_type') == 'numeric':
            cond = f'{feat_label} {branch_key}'
        else:
            cond = f'{feat_label} = "{branch_key}"'
        rules.extend(extract_rules(child, prefix + [cond]))
    return rules
