from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Case, When, Value, IntegerField
from .models import Task
from .form import TaskForm

# Create your views here.
def index(request):
    return render(request, '/')

@login_required
def task_list(request):
    tasks = Task.objects.filter(owner=request.user).annotate(
        priority_order=Case(
            When(priority='high', then=Value(1)),
            When(priority='normal', then=Value(2)),
            When(priority='low', then=Value(3)),
            default=Value(4),
            output_field=IntegerField(),
        )
    ).order_by('completed', 'priority_order', 'due_date')
    return render(request, 'task_managements/task_list.html', {'tasks': tasks})

@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.owner = request.user
            task.save()
            return redirect('task_list')
    else:
        form = TaskForm()
    return render(request, 'task_managements/task_form.html', {'form': form})

@login_required
def task_edit(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner = request.user)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save
            return redirect('task_list')
    else:
        form = TaskForm(instance=task)
    return render(request, 'task_managements/task_form.html', {'form': form})

@login_required
def task_delete(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    if request.method == 'POST':
        task.delete()
        return redirect('task_list')
    return render(request, 'task_managements/task_confirm_delete.html', {'task': task})

@login_required
def task_toggle(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    if request.method == 'POST':
        task.completed = not task.completed
        task.save()
        return redirect('task_list')
    return redirect('task_list')