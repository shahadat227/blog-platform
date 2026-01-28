from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.http import Http404
from .models import Post, Category, Tag, Comment
from .form import PostForm, CommentForm, CustomUserCreationForm
from django.db.models import Q
from django.core.paginator import Paginator

# Home/Blog List View
def post_list(request):
    categoryQ = request.GET.get('category')
    tagQ = request.GET.get('tag')
    searchQ = request.GET.get('q')

    posts = Post.objects.all().order_by('-created_at')

    if categoryQ:
        posts = posts.filter(category__name=categoryQ)
    if tagQ:
        posts = posts.filter(tag__name=tagQ)
    if searchQ:
        posts = posts.filter(
            Q(title__icontains=searchQ)
            | Q(content__icontains=searchQ)
            | Q(tag__name__icontains=searchQ)
            | Q(category__name__icontains=searchQ)
        ).distinct()

    # Pagination
    paginator = Paginator(posts, 5)  # Show 5 posts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'search_query': searchQ,
        'category_query': categoryQ,
        'tag_query': tagQ,
    }
    return render(request, 'blog/post_list.html', context)

# Post Detail View
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    is_author = request.user == post.author
    
    if request.method == 'POST' and request.user.is_authenticated:
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('post_detail', post_id=post.id)
    else:
        comment_form = CommentForm() if request.user.is_authenticated else None
    
    comments = post.comments.all().order_by('-created_at')
    is_liked = post.liked_users.filter(id=request.user.id).exists() if request.user.is_authenticated else False
    like_count = post.liked_users.count()

    # Increment view count
    post.view_count += 1
    post.save()

    context = {
        'post': post,
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'comments': comments,
        'comment_form': comment_form,
        'is_liked': is_liked,
        'like_count': like_count,
        'is_author': is_author,
    }

    return render(request, 'blog/post_detail.html', context)

# Like Post View
@login_required(login_url='login')
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if post.liked_users.filter(id=request.user.id).exists():
        post.liked_users.remove(request.user)
    else:
        post.liked_users.add(request.user)
    
    return redirect('post_detail', post_id=post.id)

# Create Post View
@login_required(login_url='login')
def post_create(request):
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            messages.success(request, 'Blog post created successfully!')
            return redirect('post_detail', post_id=post.id)
    else:
        form = PostForm()
    return render(request, 'blog/post_form.html', {'form': form, 'title': 'Create Post'})

# Update Post View
@login_required(login_url='login')
def post_update(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    # Check if user is the author
    if request.user != post.author:
        messages.error(request, 'You can only edit your own posts!')
        return redirect('post_detail', post_id=post.id)
    
    if request.method == 'POST':
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Blog post updated successfully!')
            return redirect('post_detail', post_id=post.id)
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/post_form.html', {'form': form, 'title': 'Update Post'})

# Delete Post View
@login_required(login_url='login')
def post_delete(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    
    # Check if user is the author
    if request.user != post.author:
        messages.error(request, 'You can only delete your own posts!')
        return redirect('post_detail', post_id=post.id)
    
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Blog post deleted successfully!')
        return redirect('post_list')
    
    return render(request, 'blog/post_confirm_delete.html', {'post': post})

# User Registration View
def register(request):
    if request.user.is_authenticated:
        return redirect('post_list')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('post_list')
    else:
        form = CustomUserCreationForm()
    return render(request, 'user/register.html', {'form': form})

# User Login View
def user_login(request):
    if request.user.is_authenticated:
        return redirect('post_list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            return redirect('post_list')
        else:
            messages.error(request, 'Invalid username or password!')
    
    return render(request, 'user/login.html')

# User Logout View
@login_required(login_url='login')
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('post_list')