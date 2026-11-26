from datetime import date, time, timedelta

from django.test import TestCase

from accounts.models import SchoolSettings
from availability.models import TeacherAvailability
from decision_tree.services import train_and_evaluate_c45
from historical_data.models import TrainingDatasetRecord
from scheduling.models import DutyPeriod, FinalDutyRecord
from scheduling.services import (
    finalize_duty_period,
    generate_schedule_for_period,
    validate_manual_slot_assignment,
)
from teachers.models import Teacher
from teaching_schedules.models import TeachingSchedule


class SchedulerWhiteAndBlackBoxTests(TestCase):
    def setUp(self):
        SchoolSettings.get_solo()
        days = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat']
        rows = []
        for i in range(15):
            rows.append(TrainingDatasetRecord(
                weekday_name=days[i % 5],
                availability_status='Tersedia',
                teaching_conflict='Tidak Bentrok',
                duty_count_4weeks=i % 3,
                teacher_active='Aktif',
                target_label='Layak',
            ))
        for i in range(10):
            rows.append(TrainingDatasetRecord(
                weekday_name=days[i % 5],
                availability_status='Tidak Tersedia',
                teaching_conflict='Tidak Bentrok',
                duty_count_4weeks=0,
                teacher_active='Aktif',
                target_label='Tidak Layak',
            ))
        TrainingDatasetRecord.objects.bulk_create(rows)
        train_and_evaluate_c45()

        self.t1 = Teacher.objects.create(teacher_code='G1', full_name='Andi', status_active=True)
        self.t2 = Teacher.objects.create(teacher_code='G2', full_name='Budi', status_active=True)
        self.t_inactive = Teacher.objects.create(teacher_code='G3', full_name='Cici', status_active=False)

    def test_fairness_and_constraints(self):
        # Monday 2026-12-07 and Tuesday 2026-12-08
        mon = date(2026, 12, 7)
        tue = date(2026, 12, 8)

        # Andi has 2 duties in last 4 weeks, Budi has 0 -> Budi should be prioritized on Monday
        FinalDutyRecord.objects.create(
            teacher=self.t1, teacher_name_snapshot=self.t1.full_name,
            duty_date=mon - timedelta(days=7), weekday=0, source='historical_import',
        )
        FinalDutyRecord.objects.create(
            teacher=self.t1, teacher_name_snapshot=self.t1.full_name,
            duty_date=mon - timedelta(days=14), weekday=0, source='historical_import',
        )

        period = DutyPeriod.objects.create(
            name='Test Week',
            start_date=mon,
            end_date=tue,
            selected_school_days=[mon.isoformat(), tue.isoformat()],
        )
        generate_schedule_for_period(period, allow_repeat_fallback=False)

        slots = list(period.slots.order_by('duty_date'))
        self.assertEqual(slots[0].assigned_teacher, self.t2)  # Budi (0 duties)
        self.assertEqual(slots[1].assigned_teacher, self.t1)  # Andi (no repeat!)

    def test_unfilled_when_candidates_insufficient_and_fallback(self):
        mon = date(2026, 12, 7)
        tue = date(2026, 12, 8)
        wed = date(2026, 12, 9)

        # Make Budi unavailable all week, only Andi active & available
        TeacherAvailability.objects.create(teacher=self.t2, weekday=0, available_status='unavailable')
        TeacherAvailability.objects.create(teacher=self.t2, weekday=1, available_status='unavailable')
        TeacherAvailability.objects.create(teacher=self.t2, weekday=2, available_status='unavailable')

        period = DutyPeriod.objects.create(
            name='Shortage Week',
            start_date=mon,
            end_date=wed,
            selected_school_days=[mon.isoformat(), tue.isoformat(), wed.isoformat()],
        )
        generate_schedule_for_period(period, allow_repeat_fallback=False)
        slots = list(period.slots.order_by('duty_date'))
        self.assertEqual(slots[0].assigned_teacher, self.t1)
        self.assertEqual(slots[1].slot_status, 'unfilled')
        self.assertIn('Kandidat tidak mencukupi', slots[1].unfilled_reason)

        # With repeat fallback enabled
        generate_schedule_for_period(period, allow_repeat_fallback=True)
        slots = list(period.slots.order_by('duty_date'))
        self.assertEqual(slots[1].assigned_teacher, self.t1)
        self.assertEqual(slots[1].slot_status, 'warning_repeat')

    def test_manual_override_validation_and_finalize(self):
        mon = date(2026, 12, 7)
        # Budi has teaching conflict on Monday 08:00-10:00
        TeachingSchedule.objects.create(
            teacher=self.t2, weekday=0, start_time=time(8, 0), end_time=time(10, 0), subject='Matematika'
        )
        period = DutyPeriod.objects.create(
            name='Manual Test',
            start_date=mon,
            end_date=mon,
            selected_school_days=[mon.isoformat()],
        )
        generate_schedule_for_period(period)
        slot = period.slots.first()
        self.assertEqual(slot.assigned_teacher, self.t1)

        is_valid, warnings_list, _ = validate_manual_slot_assignment(slot, self.t2)
        self.assertFalse(is_valid)
        self.assertTrue(any('Bentrok mengajar' in w for w in warnings_list))

        finalize_duty_period(period)
        period.refresh_from_db()
        self.assertEqual(period.status, 'final')
        self.assertEqual(FinalDutyRecord.objects.filter(period=period).count(), 1)

    def test_generate_records_candidates_to_training_dataset(self):
        mon = date(2026, 12, 7)
        tue = date(2026, 12, 8)
        # Budi tidak tersedia Senin -> baris dataset harus berlabel Tidak Layak.
        TeacherAvailability.objects.create(teacher=self.t2, date=mon, available_status='unavailable')

        period = DutyPeriod.objects.create(
            name='Dataset Test',
            start_date=mon,
            end_date=tue,
            selected_school_days=[mon.isoformat(), tue.isoformat()],
        )
        source = f'Generate Jadwal #{period.pk}'
        generate_schedule_for_period(period, allow_repeat_fallback=False)

        rows = TrainingDatasetRecord.objects.filter(source_file__startswith=source)
        self.assertEqual(rows.count(), 4)  # 2 guru aktif x 2 hari
        unavailable_row = rows.get(weekday_name='Senin', availability_status='Tidak Tersedia')
        self.assertEqual(unavailable_row.target_label, 'Tidak Layak')
        self.assertEqual(
            rows.filter(target_label='Layak').count(),
            3,
        )

        # Generate ulang harus mengganti, bukan menduplikasi baris periode ini.
        generate_schedule_for_period(period, allow_repeat_fallback=False)
        self.assertEqual(
            TrainingDatasetRecord.objects.filter(source_file__startswith=source).count(),
            4,
        )
