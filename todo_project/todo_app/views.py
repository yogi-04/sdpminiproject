from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Q
from .models import Task, Category

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        
        if password1 != password2:
            return render(request, 'todo_app/register.html', {'error': 'Passwords do not match'})
        
        if User.objects.filter(username=username).exists():
            return render(request, 'todo_app/register.html', {'error': 'Username already exists'})
        
        user = User.objects.create_user(username=username, password=password1)
        login(request, user)
        return redirect('home')
    
    return render(request, 'todo_app/register.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            return render(request, 'todo_app/login.html', {'error': 'Invalid credentials'})
    
    return render(request, 'todo_app/login.html')

def user_logout(request):
    logout(request)
    return redirect('login')

@login_required(login_url='login')
def home(request):
    # Handle POST requests (add, update, delete tasks)
    if request.method == 'POST':
        # Add new task
        title = request.POST.get('title')
        if title:
            priority = request.POST.get('priority', 'medium')
            due_date = request.POST.get('due_date')
            category_id = request.POST.get('category')
            description = request.POST.get('description', '')
            
            category = None
            if category_id:
                category = Category.objects.get(id=category_id, user=request.user)
            
            Task.objects.create(
                title=title,
                user=request.user,
                priority=priority,
                due_date=due_date if due_date else None,
                category=category,
                description=description
            )

        # Update task completion
        task_id = request.POST.get('task_id')
        if task_id:
            task = Task.objects.get(id=task_id, user=request.user)
            task.completed = not task.completed
            task.save()

        # Delete task
        delete_task_id = request.POST.get('delete_task_id')
        if delete_task_id:
            Task.objects.get(id=delete_task_id, user=request.user).delete()
        
        # Add new category
        new_category = request.POST.get('new_category')
        if new_category:
            Category.objects.create(name=new_category, user=request.user)

        # Delete category
        delete_category_id = request.POST.get('delete_category_id')
        if delete_category_id:
            try:
                Category.objects.get(id=delete_category_id, user=request.user).delete()
            except Category.DoesNotExist:
                pass

        return redirect('home')  # Refresh page after POST
    # Filter and search tasks
    tasks = Task.objects.filter(user=request.user)
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        tasks = tasks.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        tasks = tasks.filter(category_id=category_filter)
    
    # Filter by priority
    priority_filter = request.GET.get('priority', '')
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'completed':
        tasks = tasks.filter(completed=True)
    elif status_filter == 'pending':
        tasks = tasks.filter(completed=False)
    
    # Get statistics
    all_tasks = Task.objects.filter(user=request.user)
    stats = {
        'total': all_tasks.count(),
        'completed': all_tasks.filter(completed=True).count(),
        'pending': all_tasks.filter(completed=False).count(),
        'overdue': sum(1 for task in all_tasks.filter(completed=False) if task.is_overdue()),
    }
    
    # Get user's categories
    categories = Category.objects.filter(user=request.user)
    
    context = {
        'tasks': tasks,
        'categories': categories,
        'stats': stats,
        'search_query': search_query,
        'selected_category': category_filter,
        'selected_priority': priority_filter,
        'selected_status': status_filter,
    }
    
    return render(request, 'todo_app/home.html', context)



