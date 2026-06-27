from django.contrib import admin
from .models import Post, Category, Tag, Comment


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ('name', 'email', 'body', 'created')
    can_delete = False


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display   = ('title', 'author', 'category', 'status', 'publish')
    list_filter    = ('status', 'category', 'publish')
    list_editable  = ('status',)
    search_fields  = ('title', 'body')
    prepopulated_fields = {'slug': ('title',)}
    raw_id_fields  = ('author',)
    date_hierarchy = 'publish'
    ordering       = ('-publish',)
    filter_horizontal = ('tags',)
    inlines        = [CommentInline]

    fieldsets = (
        ('Post Info', {
            'fields': ('title', 'slug', 'author', 'category', 'tags', 'status')
        }),
        ('Content', {
            'fields': ('image', 'body', 'excerpt')
        }),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display  = ('name', 'email', 'post', 'created', 'active')
    list_filter   = ('active', 'created')
    list_editable = ('active',)
    search_fields = ('name', 'email', 'body')
    readonly_fields = ('created', 'updated')