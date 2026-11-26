from django.test import TestCase

from decision_tree.c45 import build_c45_tree, entropy, extract_rules, predict_one
from decision_tree.services import train_and_evaluate_c45, validate_training_dataset
from historical_data.models import TrainingDatasetRecord


class C45AlgorithmTests(TestCase):
    def setUp(self):
        days = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat']
        rows = []
        for i in range(16):
            rows.append(TrainingDatasetRecord(
                weekday_name=days[i % 5],
                availability_status='Tersedia',
                teaching_conflict='Tidak Bentrok',
                duty_count_4weeks=i % 3,
                teacher_active='Aktif',
                target_label='Layak',
            ))
        for i in range(8):
            rows.append(TrainingDatasetRecord(
                weekday_name=days[i % 5],
                availability_status='Tidak Tersedia',
                teaching_conflict='Tidak Bentrok',
                duty_count_4weeks=1,
                teacher_active='Aktif',
                target_label='Tidak Layak',
            ))
        for i in range(6):
            rows.append(TrainingDatasetRecord(
                weekday_name=days[i % 5],
                availability_status='Tersedia',
                teaching_conflict='Bentrok',
                duty_count_4weeks=1,
                teacher_active='Aktif',
                target_label='Tidak Layak',
            ))
        TrainingDatasetRecord.objects.bulk_create(rows)

    def test_entropy_pure_and_balanced(self):
        self.assertEqual(entropy(['Layak', 'Layak']), 0.0)
        self.assertAlmostEqual(entropy(['Layak', 'Tidak Layak']), 1.0, places=5)

    def test_validate_and_train_c45(self):
        validation = validate_training_dataset()
        self.assertTrue(validation.is_valid)
        self.assertEqual(validation.total_count, 30)

        run, _ = train_and_evaluate_c45()
        self.assertIsNotNone(run)
        self.assertEqual(run.model_status, 'valid')
        self.assertGreaterEqual(run.accuracy, 0.8)
        self.assertIn('tp', run.confusion_matrix_json)

        pred_layak = predict_one(run.tree_json, {
            'weekday_name': 'Senin',
            'availability_status': 'Tersedia',
            'teaching_conflict': 'Tidak Bentrok',
            'duty_count_4weeks': 1,
            'teacher_active': 'Aktif',
        })
        self.assertEqual(pred_layak, 'Layak')

        pred_tidak = predict_one(run.tree_json, {
            'weekday_name': 'Senin',
            'availability_status': 'Tidak Tersedia',
            'teaching_conflict': 'Tidak Bentrok',
            'duty_count_4weeks': 1,
            'teacher_active': 'Aktif',
        })
        self.assertEqual(pred_tidak, 'Tidak Layak')

    def test_extract_rules(self):
        samples = [
            {
                'weekday_name': 'Senin',
                'availability_status': 'Tersedia',
                'teaching_conflict': 'Tidak Bentrok',
                'duty_count_4weeks': 0,
                'teacher_active': 'Aktif',
                'target_label': 'Layak',
            },
            {
                'weekday_name': 'Senin',
                'availability_status': 'Tidak Tersedia',
                'teaching_conflict': 'Tidak Bentrok',
                'duty_count_4weeks': 0,
                'teacher_active': 'Aktif',
                'target_label': 'Tidak Layak',
            },
        ]
        tree = build_c45_tree(samples)
        rules = extract_rules(tree)
        self.assertEqual(len(rules), 2)
