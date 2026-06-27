from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q
from .models import Post, Comment, Category, Tag
from .forms import CommentForm, PostForm


def is_staff(user):
    return user.is_staff


# ─── Post List ───────────────────────────────────────────────────────────────

def post_list(request):
    posts = Post.objects.filter(status="published")
    categories = Category.objects.all()
    tags = Tag.objects.all()

    # Search
    query = request.GET.get("q")
    if query:
        posts = posts.filter(
            Q(title__icontains=query) | Q(body__icontains=query) | Q(excerpt__icontains=query)
        )

    paginator = Paginator(posts, 6)
    page_number = request.GET.get("page")
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "blog/post_list.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "tags": tags,
            "query": query or "",
        },
    )


def post_list_by_category(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug)
    posts = Post.objects.filter(status="published", category=category)
    categories = Category.objects.all()
    tags = Tag.objects.all()

    paginator = Paginator(posts, 6)
    page_number = request.GET.get("page")
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "blog/post_list.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "tags": tags,
            "active_category": category,
        },
    )


def post_list_by_tag(request, tag_slug):
    tag = get_object_or_404(Tag, slug=tag_slug)
    posts = Post.objects.filter(status="published", tags=tag)
    categories = Category.objects.all()
    tags = Tag.objects.all()

    paginator = Paginator(posts, 6)
    page_number = request.GET.get("page")
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "blog/post_list.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "tags": tags,
            "active_tag": tag,
        },
    )


# ─── Post Detail ─────────────────────────────────────────────────────────────

def post_detail(request, year, month, day, post_slug):
    post = get_object_or_404(
        Post,
        status="published",
        slug=post_slug,
        publish__year=year,
        publish__month=month,
        publish__day=day,
    )
    comments = post.comments.filter(active=True)
    comment_form = CommentForm()

    if request.method == "POST":
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = post
            if request.user.is_authenticated:
                comment.author = request.user
                comment.name = request.user.get_full_name() or request.user.username
                comment.email = request.user.email
            comment.save()
            messages.success(request, "Your comment has been added.")
            return redirect(post.get_absolute_url())

    # Similar posts (same category or tags)
    similar_posts = Post.objects.filter(status="published").exclude(id=post.id)
    if post.category:
        similar_posts = similar_posts.filter(category=post.category)
    similar_posts = similar_posts[:3]

    return render(
        request,
        "blog/post_detail.html",
        {
            "post": post,
            "comments": comments,
            "comment_form": comment_form,
            "similar_posts": similar_posts,
        },
    )


# ─── Post Create / Edit / Delete ─────────────────────────────────────────────

@login_required
@user_passes_test(is_staff)
def post_create(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            messages.success(request, "Post created successfully.")
            return redirect(post.get_absolute_url())
    else:
        form = PostForm()
    return render(request, "blog/post_form.html", {"form": form, "action": "Create"})


@login_required
@user_passes_test(is_staff)
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, "Post updated successfully.")
            return redirect(post.get_absolute_url())
    else:
        form = PostForm(instance=post)
    return render(request, "blog/post_form.html", {"form": form, "action": "Edit", "post": post})


@login_required
@user_passes_test(is_staff)
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        post.delete()
        messages.success(request, "Post deleted successfully.")
        return redirect("blog:post_list")
    return render(request, "blog/post_confirm_delete.html", {"post": post})