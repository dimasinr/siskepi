import csv
import io
from dataclasses import dataclass

import openpyxl

from historical_data.models import TrainingDatasetRecord


REQUIRED_COLUMNS = {
    'weekday_name',
    'availability_status',
    'teaching_conflict',
    'duty_count_4weeks',
    'teacher_active',
    'target_label',
}

COLUMN_ALIASES = {
    'hari': 'weekday_name',
    'weekday': 'weekday_name',
    'weekday_name': 'weekday_name',
    'ketersediaan': 'availability_status',
    'availability': 'availability_status',
    'availability_status': 'availability_status',
    'bentrok': 'teaching_conflict',
    'bentrok_mengajar': 'teaching_conflict',
    'teaching_conflict': 'teaching_conflict',
    'jumlah_piket_4_minggu': 'duty_count_4weeks',
    'jumlah_piket': 'duty_count_4weeks',
    'duty_count_4weeks': 'duty_count_4weeks',
    'status_aktif': 'teacher_active',
    'teacher_active': 'teacher_active',
    'label': 'target_label',
    'kelayakan': 'target_label',
    'target_label': 'target_label',
}


@dataclass
class ImportResult:
    created_count: int
    errors: list[str]


def _normalize_row(raw_row: dict) -> dict:
    normalized = {}
    for k, v in raw_row.items():
        if k is None:
            continue
        key = COLUMN_ALIASES.get(str(k).strip().lower().replace(' ', '_'))
        if key:
            normalized[key] = '' if v is None else str(v).strip()
    return normalized


def _normalize_label(val: str) -> str:
    low = val.strip().lower()
    if low in {'layak', '1', 'ya', 'yes', 'eligible'}:
        return 'Layak'
    if low in {'tidak layak', 'tidak_layak', '0', 'tidak', 'no', 'ineligible'}:
        return 'Tidak Layak'
    return val.strip()


def import_dataset_file(uploaded_file, replace_existing: bool = False) -> ImportResult:
    """Import dataset historis berlabel dari file CSV atau Excel (.xlsx)."""
    filename = uploaded_file.name
    lower_name = filename.lower()

    rows: list[dict] = []
    if lower_name.endswith('.csv'):
        content = uploaded_file.read().decode('utf-8-sig', errors='replace')
        reader = csv.DictReader(io.StringIO(content))
        rows = [_normalize_row(r) for r in reader]
    elif lower_name.endswith('.xlsx'):
        wb = openpyxl.load_workbook(uploaded_file, data_only=True)
        ws = wb.active
        all_rows = list(ws.iter_rows(values_only=True))
        if not all_rows:
            return ImportResult(0, ['File Excel kosong.'])
        headers = [str(h).strip() if h is not None else '' for h in all_rows[0]]
        for raw in all_rows[1:]:
            if all(cell is None or str(cell).strip() == '' for cell in raw):
                continue
            row_dict = dict(zip(headers, raw))
            rows.append(_normalize_row(row_dict))
    else:
        return ImportResult(0, ['Format file harus .csv atau .xlsx.'])

    if not rows:
        return ImportResult(0, ['Tidak ada baris data yang dapat dibaca dari file.'])

    missing_cols = REQUIRED_COLUMNS - set(rows[0].keys())
    if missing_cols:
        return ImportResult(
            0,
            [f'Kolom wajib tidak ditemukan: {", ".join(sorted(missing_cols))}.'],
        )

    to_create: list[TrainingDatasetRecord] = []
    errors: list[str] = []

    for idx, row in enumerate(rows, start=2):
        label = _normalize_label(row.get('target_label', ''))
        if label not in {'Layak', 'Tidak Layak'}:
            errors.append(f'Baris {idx}: label "{row.get("target_label")}" tidak valid (harus Layak / Tidak Layak).')
            continue

        try:
            duty_count = int(float(row.get('duty_count_4weeks', 0)))
        except (ValueError, TypeError):
            errors.append(f'Baris {idx}: nilai jumlah piket harus berupa angka.')
            continue

        if duty_count < 0:
            errors.append(f'Baris {idx}: jumlah piket tidak boleh negatif.')
            continue

        to_create.append(
            TrainingDatasetRecord(
                weekday_name=row.get('weekday_name', ''),
                availability_status=row.get('availability_status', ''),
                teaching_conflict=row.get('teaching_conflict', ''),
                duty_count_4weeks=duty_count,
                teacher_active=row.get('teacher_active', ''),
                target_label=label,
                source_file=filename,
            )
        )

    if errors and not to_create:
        return ImportResult(0, errors[:10])

    if replace_existing:
        TrainingDatasetRecord.objects.all().delete()

    TrainingDatasetRecord.objects.bulk_create(to_create)
    return ImportResult(len(to_create), errors[:10])
