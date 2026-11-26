from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from decision_tree.models import ModelTrainingRun
from decision_tree.services import train_and_evaluate_c45, validate_training_dataset


@login_required
def model_index(request):
    validation = validate_training_dataset()
    latest_run = ModelTrainingRun.objects.order_by('-trained_at', '-id').first()
    history_runs = ModelTrainingRun.objects.order_by('-trained_at', '-id')[:10]
    rules_list = latest_run.rules_text.splitlines() if (latest_run and latest_run.rules_text) else []

    return render(request, 'decision_tree/index.html', {
        'validation': validation,
        'latest_run': latest_run,
        'history_runs': history_runs,
        'rules_list': rules_list,
    })


@login_required
def model_train(request):
    if request.method == 'POST':
        run, validation = train_and_evaluate_c45()
        if run:
            messages.success(
                request,
                f'Training C4.5 ({run.version}) selesai! Accuracy: {run.accuracy:.2%}, F1-Score: {run.f1_score:.2%}.',
            )
        else:
            for err in validation.errors:
                messages.error(request, err)
    return redirect('decision_tree:index')
