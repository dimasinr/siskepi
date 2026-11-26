from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from accounts.models import SchoolSettings
from availability.models import TeacherAvailability
from decision_tree.services import train_and_evaluate_c45
from historical_data.models import TrainingDatasetRecord
from scheduling.models import FinalDutyRecord
from teachers.models import Teacher
from teaching_schedules.models import TeachingSchedule


class Command(BaseCommand):
    help = 'Seed sample data untuk SISKEPI SMK Mahadhika 4 Jakarta'

    def handle(self, *args, **options):
        # 1. Admin user
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@mahadhika4.sch.id', 'admin123')
            self.stdout.write(self.style.SUCCESS('Admin user dibuat (admin / admin123).'))

        # 2. SchoolSettings
        SchoolSettings.get_solo()

        # 3. Teachers
        teachers_data = [
            ('GR-001', 'Ahmad Fauzi, S.Pd.', 'Matematika', True),
            ('GR-002', 'Budi Santoso, S.Kom.', 'Produktif RPL', True),
            ('GR-003', 'Citra Dewi, S.Pd.', 'Bahasa Indonesia', True),
            ('GR-004', 'Dedi Kurniawan, M.Pd.', 'PPKn', True),
            ('GR-005', 'Eka Lestari, S.Pd.', 'Bahasa Inggris', True),
            ('GR-006', 'Fajar Nugroho, S.T.', 'Produktif TKJ', True),
            ('GR-007', 'Gita Permata, S.Pd.', 'Sejarah Indonesia', True),
            ('GR-008', 'Hendra Wijaya, S.Pd.', 'PJOK', True),
            ('GR-009', 'Indah Rahmawati, S.Pd.', 'Seni Budaya', True),
            ('GR-010', 'Joko Prasetyo, S.Kom.', 'Basis Data', True),
            ('GR-011', 'Kartika Sari, S.Pd.', 'BK / Konseling', True),
            ('GR-012', 'Lukman Hakim, S.Pd.', 'Fisika', False),
        ]
        teachers = []
        for code, name, subj, active in teachers_data:
            t, _ = Teacher.objects.get_or_create(
                teacher_code=code,
                defaults={
                    'full_name': name,
                    'subject_area': subj,
                    'status_active': active,
                },
            )
            teachers.append(t)

        # 4. Teaching schedules (some conflicts on specific days)
        if TeachingSchedule.objects.count() == 0:
            schedules = [
                (teachers[0], 0, time(7, 0), time(10, 0), 'Matematika', 'X RPL 1'),
                (teachers[1], 1, time(8, 0), time(11, 30), 'Pemrograman Web', 'XI RPL 1'),
                (teachers[2], 2, time(7, 0), time(9, 30), 'Bahasa Indonesia', 'XII TKJ 2'),
                (teachers[3], 3, time(9, 0), time(12, 0), 'PPKn', 'XI AKL 1'),
                (teachers[4], 4, time(7, 30), time(10, 0), 'Bahasa Inggris', 'X TKJ 1'),
            ]
            for t, wd, st, et, subj, cls in schedules:
                TeachingSchedule.objects.create(
                    teacher=t, weekday=wd, start_time=st, end_time=et, subject=subj, classroom=cls
                )

        # 5. Availability
        if TeacherAvailability.objects.count() == 0:
            TeacherAvailability.objects.create(
                teacher=teachers[5],
                weekday=0,
                available_status='unavailable',
                notes='Tugas koordinasi lab setiap Senin',
            )
            TeacherAvailability.objects.create(
                teacher=teachers[6],
                weekday=4,
                available_status='unavailable',
                notes='MGMP setiap Jumat',
            )

        # 6. Historical FinalDutyRecord (4 minggu terakhir)
        if FinalDutyRecord.objects.count() == 0:
            today = date.today()
            sample_history = [
                (teachers[0], today - timedelta(days=21)),
                (teachers[0], today - timedelta(days=7)),
                (teachers[1], today - timedelta(days=14)),
                (teachers[2], today - timedelta(days=10)),
                (teachers[3], today - timedelta(days=18)),
            ]
            for t, d in sample_history:
                FinalDutyRecord.objects.create(
                    teacher=t,
                    teacher_name_snapshot=t.full_name,
                    duty_date=d,
                    weekday=d.weekday(),
                    source='historical_import',
                )

        # 7. Training Dataset (60 rows)
        if TrainingDatasetRecord.objects.count() == 0:
            days = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat']
            rows = []
            # Layak cases: aktif, tersedia, tidak bentrok, piket <= 3
            for i in range(30):
                rows.append(TrainingDatasetRecord(
                    weekday_name=days[i % 5],
                    availability_status='Tersedia',
                    teaching_conflict='Tidak Bentrok',
                    duty_count_4weeks=i % 4,
                    teacher_active='Aktif',
                    target_label='Layak',
                    source_file='Seed Awal',
                ))
            # Tidak Layak cases: tidak tersedia / bentrok / nonaktif / beban tinggi
            for i in range(10):
                rows.append(TrainingDatasetRecord(
                    weekday_name=days[i % 5],
                    availability_status='Tidak Tersedia',
                    teaching_conflict='Tidak Bentrok',
                    duty_count_4weeks=i % 3,
                    teacher_active='Aktif',
                    target_label='Tidak Layak',
                    source_file='Seed Awal',
                ))
            for i in range(10):
                rows.append(TrainingDatasetRecord(
                    weekday_name=days[i % 5],
                    availability_status='Tersedia',
                    teaching_conflict='Bentrok',
                    duty_count_4weeks=i % 3,
                    teacher_active='Aktif',
                    target_label='Tidak Layak',
                    source_file='Seed Awal',
                ))
            for i in range(5):
                rows.append(TrainingDatasetRecord(
                    weekday_name=days[i % 5],
                    availability_status='Tersedia',
                    teaching_conflict='Tidak Bentrok',
                    duty_count_4weeks=5 + (i % 2),
                    teacher_active='Aktif',
                    target_label='Tidak Layak',
                    source_file='Seed Awal',
                ))
            for i in range(5):
                rows.append(TrainingDatasetRecord(
                    weekday_name=days[i % 5],
                    availability_status='Tersedia',
                    teaching_conflict='Tidak Bentrok',
                    duty_count_4weeks=0,
                    teacher_active='Nonaktif',
                    target_label='Tidak Layak',
                    source_file='Seed Awal',
                ))
            TrainingDatasetRecord.objects.bulk_create(rows)

        # 8. Train initial C4.5 model
        run, _ = train_and_evaluate_c45()
        if run:
            self.stdout.write(self.style.SUCCESS(
                f'Model C4.5 {run.version} dilatih (Accuracy={run.accuracy:.2%}).'
            ))
        self.stdout.write(self.style.SUCCESS('Seed sample data selesai.'))
