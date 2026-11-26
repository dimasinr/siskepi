import hashlib
from dataclasses import dataclass
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import SchoolSettings
from availability.models import TeacherAvailability
from decision_tree.models import ModelTrainingRun
from decision_tree.services import classify_candidate
from historical_data.models import TrainingDatasetRecord
from scheduling.models import DutyPeriod, DutySlot, FinalDutyRecord
from teachers.models import Teacher
from teaching_schedules.models import WEEKDAY_MAP, TeachingSchedule


@dataclass
class CandidateEvaluation:
    teacher: Teacher
    is_available: bool
    has_conflict: bool
    fairness_count: int
    c45_label: str
    is_eligible: bool
    rejection_reasons: list[str]


def check_teacher_availability(teacher: Teacher, target_date: date) -> tuple[bool, str]:
    """Periksa ketersediaan guru pada tanggal tertentu (tanggal spesifik prioritas utama)."""
    specific = TeacherAvailability.objects.filter(teacher=teacher, date=target_date).first()
    if specific:
        if specific.available_status == 'unavailable':
            return False, specific.notes or 'Tidak tersedia pada tanggal tersebut'
        return True, 'Tersedia (tanggal spesifik)'

    weekly = TeacherAvailability.objects.filter(
        teacher=teacher,
        date__isnull=True,
        weekday=target_date.weekday(),
    ).first()
    if weekly:
        if weekly.available_status == 'unavailable':
            return False, weekly.notes or f'Tidak tersedia setiap hari {WEEKDAY_MAP.get(target_date.weekday())}'
        return True, 'Tersedia (pola mingguan)'

    return True, 'Tersedia (default)'


def check_teaching_conflict(
    teacher: Teacher,
    target_date: date,
    duty_start_time,
    duty_end_time,
) -> tuple[bool, str]:
    """Periksa bentrok jadwal mengajar guru dengan jam piket sekolah."""
    schedules = TeachingSchedule.objects.filter(teacher=teacher).filter(
        Q(specific_date=target_date)
        | Q(specific_date__isnull=True, weekday=target_date.weekday())
    )
    for sched in schedules:
        if sched.start_time < duty_end_time and sched.end_time > duty_start_time:
            subj = f' ({sched.subject})' if sched.subject else ''
            return True, f'Bentrok mengajar {sched.start_time:%H:%M}-{sched.end_time:%H:%M}{subj}'
    return False, ''


def get_fairness_count(teacher: Teacher, target_date: date, window_weeks: int = 4) -> int:
    """Hitung jumlah piket final guru dalam N minggu terakhir sebelum target_date."""
    window_start = target_date - timedelta(weeks=window_weeks)
    window_end = target_date - timedelta(days=1)
    return FinalDutyRecord.objects.filter(
        teacher=teacher,
        duty_date__gte=window_start,
        duty_date__lte=window_end,
    ).count()


def _tie_breaker_key(teacher: Teacher, target_date: date, rule: str):
    if rule == 'teacher_code':
        return (teacher.teacher_code or 'ZZZZZZ', teacher.full_name.lower())
    if rule == 'random_seeded':
        digest = hashlib.sha256(f'{target_date.isoformat()}:{teacher.id}'.encode()).hexdigest()
        return (digest, teacher.full_name.lower())
    return (teacher.full_name.lower(), teacher.id)


def evaluate_candidate(
    teacher: Teacher,
    target_date: date,
    model_run: ModelTrainingRun,
    settings_obj: SchoolSettings,
) -> CandidateEvaluation:
    """Evaluasi kelayakan satu kandidat guru untuk slot tanggal tertentu."""
    reasons: list[str] = []

    if not teacher.status_active:
        reasons.append('Guru berstatus nonaktif')

    is_available, avail_note = check_teacher_availability(teacher, target_date)
    if not is_available:
        reasons.append(avail_note)

    has_conflict, conflict_note = check_teaching_conflict(
        teacher,
        target_date,
        settings_obj.duty_start_time,
        settings_obj.duty_end_time,
    )
    if has_conflict:
        reasons.append(conflict_note)

    fairness_count = get_fairness_count(
        teacher,
        target_date,
        window_weeks=settings_obj.fairness_window_weeks,
    )

    features = {
        'weekday_name': WEEKDAY_MAP.get(target_date.weekday(), 'Senin'),
        'availability_status': 'Tersedia' if is_available else 'Tidak Tersedia',
        'teaching_conflict': 'Bentrok' if has_conflict else 'Tidak Bentrok',
        'duty_count_4weeks': fairness_count,
        'teacher_active': 'Aktif' if teacher.status_active else 'Nonaktif',
    }
    c45_label = classify_candidate(model_run, features)
    if c45_label != 'Layak':
        reasons.append('Klasifikasi C4.5: Tidak Layak')

    is_eligible = (
        teacher.status_active
        and is_available
        and not has_conflict
        and c45_label == 'Layak'
    )

    return CandidateEvaluation(
        teacher=teacher,
        is_available=is_available,
        has_conflict=has_conflict,
        fairness_count=fairness_count,
        c45_label=c45_label,
        is_eligible=is_eligible,
        rejection_reasons=reasons,
    )


def _summarize_unfilled_reasons(
    evaluations: list[CandidateEvaluation],
    assigned_ids_in_period: set[int],
) -> str:
    if not evaluations:
        return 'Tidak ada guru aktif yang terdaftar di sistem.'

    unavail_cnt = sum(1 for e in evaluations if not e.is_available)
    conflict_cnt = sum(1 for e in evaluations if e.has_conflict)
    ineligible_c45_cnt = sum(1 for e in evaluations if e.c45_label != 'Layak')
    repeated_cnt = sum(
        1 for e in evaluations if e.is_eligible and e.teacher.id in assigned_ids_in_period
    )

    parts = []
    if unavail_cnt:
        parts.append(f'{unavail_cnt} guru tidak tersedia')
    if conflict_cnt:
        parts.append(f'{conflict_cnt} guru bentrok jadwal mengajar')
    if ineligible_c45_cnt:
        parts.append(f'{ineligible_c45_cnt} guru berlabel Tidak Layak (C4.5)')
    if repeated_cnt:
        parts.append(f'{repeated_cnt} kandidat layak sudah mendapat tugas minggu ini')

    return 'Kandidat tidak mencukupi: ' + ', '.join(parts) + '.' if parts else 'Tidak ada kandidat yang memenuhi syarat.'


DATASET_SOURCE_PREFIX = 'Generate Jadwal'


def _dataset_source_label(period: DutyPeriod) -> str:
    name = period.name or f'{period.start_date:%d/%m/%Y} - {period.end_date:%d/%m/%Y}'
    return f'{DATASET_SOURCE_PREFIX} #{period.pk} - {name}'


def record_candidates_to_training_dataset(
    period: DutyPeriod,
    evaluations_by_date: dict[date, list[CandidateEvaluation]],
) -> int:
    """Catat hasil evaluasi kandidat saat generate jadwal ke dataset historis C4.5.

    Baris lama milik periode ini diganti agar generate ulang tidak menduplikasi data.
    Label mengikuti aturan dasar sekolah (aktif, tersedia, tidak bentrok), bukan
    prediksi C4.5, supaya dataset tidak melingkar ke model itu sendiri.
    """
    source_label = _dataset_source_label(period)
    TrainingDatasetRecord.objects.filter(source_file=source_label).delete()

    rows: list[TrainingDatasetRecord] = []
    for target_date, evaluations in evaluations_by_date.items():
        weekday_name = WEEKDAY_MAP.get(target_date.weekday(), 'Senin')
        for evaluation in evaluations:
            rules_eligible = (
                evaluation.teacher.status_active
                and evaluation.is_available
                and not evaluation.has_conflict
            )
            rows.append(
                TrainingDatasetRecord(
                    weekday_name=weekday_name,
                    availability_status='Tersedia' if evaluation.is_available else 'Tidak Tersedia',
                    teaching_conflict='Bentrok' if evaluation.has_conflict else 'Tidak Bentrok',
                    duty_count_4weeks=evaluation.fairness_count,
                    teacher_active='Aktif' if evaluation.teacher.status_active else 'Nonaktif',
                    target_label='Layak' if rules_eligible else 'Tidak Layak',
                    source_file=source_label,
                )
            )

    if rows:
        TrainingDatasetRecord.objects.bulk_create(rows)
    return len(rows)


@transaction.atomic
def generate_schedule_for_period(
    period: DutyPeriod,
    allow_repeat_fallback: bool | None = None,
) -> DutyPeriod:
    """Generate draft jadwal piket untuk semua hari sekolah dalam periode."""
    if period.status == 'final':
        raise ValueError('Periode yang sudah Final tidak dapat di-generate ulang secara langsung.')

    model_run = ModelTrainingRun.get_latest_valid()
    if not model_run:
        raise ValueError('Model C4.5 belum tersedia atau tidak valid. Jalankan training terlebih dahulu.')

    settings_obj = SchoolSettings.get_solo()
    if allow_repeat_fallback is None:
        allow_repeat_fallback = settings_obj.allow_weekly_repeat_fallback

    active_teachers = list(Teacher.objects.filter(status_active=True).order_by('full_name'))

    # Hapus slot draft sebelumnya agar generate ulang bersih
    period.slots.all().delete()

    selected_dates = sorted({date.fromisoformat(d) for d in period.selected_school_days})
    assigned_in_period_counts: dict[int, int] = {}
    evaluations_by_date: dict[date, list[CandidateEvaluation]] = {}

    for target_date in selected_dates:
        evaluations = [
            evaluate_candidate(t, target_date, model_run, settings_obj)
            for t in active_teachers
        ]
        evaluations_by_date[target_date] = evaluations
        eligible = [e for e in evaluations if e.is_eligible]
        fresh_eligible = [e for e in eligible if assigned_in_period_counts.get(e.teacher.id, 0) == 0]

        chosen: CandidateEvaluation | None = None
        is_repeat = False

        if fresh_eligible:
            fresh_eligible.sort(
                key=lambda e: (
                    e.fairness_count,
                    _tie_breaker_key(e.teacher, target_date, settings_obj.tie_breaker_rule),
                )
            )
            chosen = fresh_eligible[0]
        elif eligible and allow_repeat_fallback:
            eligible.sort(
                key=lambda e: (
                    assigned_in_period_counts.get(e.teacher.id, 0),
                    e.fairness_count,
                    _tie_breaker_key(e.teacher, target_date, settings_obj.tie_breaker_rule),
                )
            )
            chosen = eligible[0]
            is_repeat = True

        if chosen:
            assigned_in_period_counts[chosen.teacher.id] = (
                assigned_in_period_counts.get(chosen.teacher.id, 0) + 1
            )
            DutySlot.objects.create(
                period=period,
                duty_date=target_date,
                weekday=target_date.weekday(),
                required_count=settings_obj.default_required_count,
                assigned_teacher=chosen.teacher,
                classification_result=chosen.c45_label,
                slot_status='warning_repeat' if is_repeat else 'filled',
                unfilled_reason=(
                    'Pengulangan dalam minggu yang sama (fallback diaktifkan).'
                    if is_repeat
                    else ''
                ),
                fairness_count_snapshot=chosen.fairness_count,
                is_manual_override=False,
            )
        else:
            reason = _summarize_unfilled_reasons(
                evaluations,
                set(assigned_in_period_counts.keys()),
            )
            DutySlot.objects.create(
                period=period,
                duty_date=target_date,
                weekday=target_date.weekday(),
                required_count=settings_obj.default_required_count,
                assigned_teacher=None,
                classification_result='',
                slot_status='unfilled',
                unfilled_reason=reason,
                fairness_count_snapshot=0,
                is_manual_override=False,
            )

    period.dataset_rows_added = record_candidates_to_training_dataset(period, evaluations_by_date)
    return period


def validate_manual_slot_assignment(
    slot: DutySlot,
    teacher: Teacher | None,
) -> tuple[bool, list[str], CandidateEvaluation | None]:
    """Validasi pilihan guru manual oleh admin terhadap ketersediaan, bentrok, dan C4.5."""
    if teacher is None:
        return True, ['Slot dikosongkan oleh admin.'], None

    settings_obj = SchoolSettings.get_solo()
    model_run = ModelTrainingRun.get_latest_valid()
    warnings: list[str] = []

    if not teacher.status_active:
        warnings.append('Guru berstatus nonaktif.')

    is_available, avail_note = check_teacher_availability(teacher, slot.duty_date)
    if not is_available:
        warnings.append(f'Ketersediaan: {avail_note}.')

    has_conflict, conflict_note = check_teaching_conflict(
        teacher,
        slot.duty_date,
        settings_obj.duty_start_time,
        settings_obj.duty_end_time,
    )
    if has_conflict:
        warnings.append(conflict_note + '.')

    other_same_week = slot.period.slots.filter(assigned_teacher=teacher).exclude(pk=slot.pk).exists()
    if other_same_week:
        warnings.append('Guru ini sudah bertugas di hari lain pada periode minggu yang sama.')

    evaluation = None
    if model_run:
        evaluation = evaluate_candidate(teacher, slot.duty_date, model_run, settings_obj)
        if evaluation.c45_label != 'Layak':
            warnings.append('Klasifikasi C4.5 menunjukkan Tidak Layak.')

    # Hard block jika guru nonaktif atau bentrok mengajar? PRD AC-06: "Sistem memvalidasi pilihan manual."
    # Kita kembalikan blocking=False hanya jika tidak ada hard error, atau beri flag has_hard_issue
    has_hard_issue = (not teacher.status_active) or (not is_available) or has_conflict
    return (not has_hard_issue), warnings, evaluation


@transaction.atomic
def finalize_duty_period(period: DutyPeriod) -> DutyPeriod:
    """Simpan jadwal sebagai Final dan catat ke FinalDutyRecord untuk fairness."""
    if period.status == 'final':
        return period

    # Cek duplikasi periode final pada rentang tanggal yang sama
    duplicate_final = DutyPeriod.objects.filter(
        status='final',
        start_date=period.start_date,
        end_date=period.end_date,
    ).exclude(pk=period.pk).exists()
    if duplicate_final:
        raise ValueError(
            f'Sudah ada jadwal Final untuk periode {period.start_date:%d/%m/%Y} - {period.end_date:%d/%m/%Y}.'
        )

    period.status = 'final'
    period.finalized_at = timezone.now()
    period.save(update_fields=['status', 'finalized_at'])

    FinalDutyRecord.objects.filter(period=period).delete()
    records = []
    for slot in period.slots.select_related('assigned_teacher').all():
        if slot.assigned_teacher:
            records.append(
                FinalDutyRecord(
                    period=period,
                    teacher=slot.assigned_teacher,
                    teacher_name_snapshot=slot.assigned_teacher.full_name,
                    duty_date=slot.duty_date,
                    weekday=slot.weekday,
                    source='final_schedule',
                )
            )
    FinalDutyRecord.objects.bulk_create(records)
    return period
