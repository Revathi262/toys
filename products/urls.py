from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('',                        views.product_list,     name='list'),
    path('search/',                 views.product_search,   name='search'),
    path('compare/',                views.product_compare,  name='compare'),
    path('category/<slug:slug>/',   views.category_detail,  name='category'),

    # ── Video Upload & Delete ── ✅
    path('video/upload/<int:product_id>/', views.upload_product_video, name='upload_video'),
    path('video/delete/<int:video_id>/',   views.delete_product_video, name='delete_video'),
    
    path('quiz/',           views.toy_quiz,        name='toy_quiz'),
    path('quiz-results/',   views.quiz_results,    name='quiz_results'),
    path('age-calculator/', views.age_calculator,  name='age_calculator'),
    path('by-age/',         views.products_by_age, name='products_by_age'),
    path('<slug:slug>/unbox/', views.product_unboxing, name='unbox'),

    # ── Product Detail (last-ல் வையுங்க — slug conflict வராம) ──
    path('<slug:slug>/',            views.product_detail,   name='detail'),
]