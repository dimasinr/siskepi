import random
from collections import Counter
from dataclasses import dataclass

from django.db import transaction

from decision_tree.c45 import (
    FEATURE_NAMES,
    build_c45_tree,
    compute_root_gain_ratios,
    extract_rules,
    predict_one,
)
from decision_tree.models import ModelTrainingRun
from historical_data.models import TrainingDatasetRecord


VALID_LABELS = {'Layak', 'Tidak Layak'}


@dataclass
class DatasetValidationResult:
    is_valid: bool
    total_count: int
    class_counts: dict[str, int]
    duplicate_count: int
    errors: list[str]
    warnings: list[str]


def validate_training_dataset(records=None) -> DatasetValidationResult:
    """Validasi kualitas dataset historis sebelum training C4.5."""
    if records is None:
        records = list(TrainingDatasetRecord.objects.all())

    errors: list[str] = []
    warnings: list[str] = []
    total_count = len(records)

    if total_count < 10:
        errors.append(
            f'Jumlah data minimal 10 baris untuk training dan evaluasi (saat ini {total_count} baris).'
        )

    class_counter: Counter[str] = Counter()
    seen_tuples = set()
    duplicate_count = 0

    for idx, rec in enumerate(records, start=1):
        if not rec.weekday_name or not rec.availability_status or not rec.teaching_conflict or not rec.teacher_active:
            errors.append(f'Baris #{idx} memiliki atribut kosong.')
        if rec.duty_count_4weeks is None or rec.duty_count_4weeks < 0:
            errors.append(f'Baris #{idx} memiliki jumlah piket tidak valid ({rec.duty_count_4weeks}).')
        if rec.target_label not in VALID_LABELS:
            errors.append(f'Baris #{idx} memiliki label tidak valid: "{rec.target_label}".')
        else:
            class_counter[rec.target_label] += 1

        row_key = (
            rec.weekday_name,
            rec.availability_status,
            rec.teaching_conflict,
            rec.duty_count_4weeks,
            rec.teacher_active,
            rec.target_label,
        )
        if row_key in seen_tuples:
            duplicate_count += 1
        seen_tuples.add(row_key)

    if class_counter.get('Layak', 0) == 0 or class_counter.get('Tidak Layak', 0) == 0:
        errors.append('Dataset harus memiliki kedua kelas target: "Layak" dan "Tidak Layak".')

    if duplicate_count > 0:
        warnings.append(
            f'Terdapat {duplicate_count} baris identik (duplikat pola atribut & label) dalam dataset.'
        )

    if total_count > 0:
        layak_ratio = class_counter.get('Layak', 0) / total_count
        if layak_ratio < 0.2 or layak_ratio > 0.8:
            warnings.append(
                f'Distribusi kelas agak tidak seimbang (Layak: {layak_ratio:.1%}, '
                f'Tidak Layak: {1 - layak_ratio:.1%}).'
            )

    return DatasetValidationResult(
        is_valid=len(errors) == 0,
        total_count=total_count,
        class_counts={
            'Layak': class_counter.get('Layak', 0),
            'Tidak Layak': class_counter.get('Tidak Layak', 0),
        },
        duplicate_count=duplicate_count,
        errors=errors,
        warnings=warnings,
    )


def _records_to_dicts(records) -> list[dict]:
    return [
        {
            'weekday_name': r.weekday_name,
            'availability_status': r.availability_status,
            'teaching_conflict': r.teaching_conflict,
            'duty_count_4weeks': int(r.duty_count_4weeks),
            'teacher_active': r.teacher_active,
            'target_label': r.target_label,
        }
        for r in records
    ]


def _stratified_split(samples: list[dict], test_ratio: float = 0.2, seed: int = 42):
    rng = random.Random(seed)
    by_label: dict[str, list[dict]] = {}
    for s in samples:
        by_label.setdefault(s['target_label'], []).append(s)

    train_set: list[dict] = []
    test_set: list[dict] = []

    for label, group in sorted(by_label.items()):
        shuffled = list(group)
        rng.shuffle(shuffled)
        n_test = max(1, round(len(shuffled) * test_ratio))
        if n_test >= len(shuffled):
            n_test = max(0, len(shuffled) - 1)
        test_set.extend(shuffled[:n_test])
        train_set.extend(shuffled[n_test:])

    rng.shuffle(train_set)
    rng.shuffle(test_set)
    return train_set, test_set


def compute_metrics(y_true: list[str], y_pred: list[str], positive_label: str = 'Layak') -> dict:
    """Hitung Accuracy, Precision, Recall, F1-Score, dan Confusion Matrix aktual."""
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == positive_label and yp == positive_label)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != positive_label and yp == positive_label)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == positive_label and yp != positive_label)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt != positive_label and yp != positive_label)

    total = len(y_true)
    accuracy = (tp + tn) / total if total > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        'accuracy': round(accuracy, 4),
        'precision': round(precision, 4),
        'recall': round(recall, 4),
        'f1_score': round(f1, 4),
        'confusion_matrix': {
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'tn': tn,
            'labels': ['Layak', 'Tidak Layak'],
        },
    }


def _next_version() -> str:
    count = ModelTrainingRun.objects.count()
    return f'v1.{count}'


@transaction.atomic
def train_and_evaluate_c45(test_ratio: float = 0.2, seed: int = 42) -> tuple[ModelTrainingRun | None, DatasetValidationResult]:
    """Jalankan pipeline training & evaluasi C4.5 dan simpan hasilnya."""
    records = list(TrainingDatasetRecord.objects.all().order_by('id'))
    validation = validate_training_dataset(records)

    if not validation.is_valid:
        return None, validation

    samples = _records_to_dicts(records)
    train_set, test_set = _stratified_split(samples, test_ratio=test_ratio, seed=seed)

    # Bangun model pada train_set untuk evaluasi objektif pada test_set
    eval_tree = build_c45_tree(train_set, features=list(FEATURE_NAMES), max_depth=6)
    y_true = [s['target_label'] for s in test_set]
    y_pred = [predict_one(eval_tree, s) for s in test_set]
    metrics = compute_metrics(y_true, y_pred)

    # Bangun model final menggunakan seluruh dataset tervalidasi untuk produksi
    full_tree = build_c45_tree(samples, features=list(FEATURE_NAMES), max_depth=6)
    rules = extract_rules(full_tree)
    gain_ratios = compute_root_gain_ratios(samples, features=list(FEATURE_NAMES))

    run = ModelTrainingRun.objects.create(
        version=_next_version(),
        dataset_size=len(samples),
        train_size=len(train_set),
        test_size=len(test_set),
        evaluation_method=f'Holdout {int((1 - test_ratio) * 100)}/{int(test_ratio * 100)} Stratified (seed={seed})',
        accuracy=metrics['accuracy'],
        precision=metrics['precision'],
        recall=metrics['recall'],
        f1_score=metrics['f1_score'],
        confusion_matrix_json=metrics['confusion_matrix'],
        tree_json=full_tree,
        rules_text='\n'.join(rules),
        feature_importances_json=gain_ratios,
        model_status='valid',
        notes='; '.join(validation.warnings) if validation.warnings else 'Dataset valid tanpa peringatan.',
    )
    return run, validation


def classify_candidate(model_run: ModelTrainingRun, candidate_features: dict) -> str:
    """Klasifikasikan kandidat guru menggunakan model C4.5 valid."""
    if not model_run or model_run.model_status != 'valid' or not model_run.tree_json:
        raise ValueError('Model C4.5 belum tersedia atau tidak valid.')
    return predict_one(model_run.tree_json, candidate_features)
