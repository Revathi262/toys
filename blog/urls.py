from django.urls import path
from . import views

app_name = "blog"

urlpatterns = [
    # Post list
    path("", views.post_list, name="post_list"),
    path("category/<slug:category_slug>/", views.post_list_by_category, name="post_list_by_category"),
    path("tag/<slug:tag_slug>/", views.post_list_by_tag, name="post_list_by_tag"),

    # Post detail
    path(
        "<int:year>/<int:month>/<int:day>/<slug:post_slug>/",
        views.post_detail,
        name="post_detail",
    ),

    # Post CRUD (staff only)
    path("create/", views.post_create, name="post_create"),
    path("<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("<int:pk>/delete/", views.post_delete, name="post_delete"),
]