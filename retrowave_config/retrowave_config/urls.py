"""
URL configuration for retrowave_config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from video_store.views import (home_view, customers_view, add_to_cart, cart_view, checkout_view, analytics_view, remove_from_cart_view, ai_chat_api)

urlpatterns = [
    path('admin/', admin.site.path if hasattr(admin.site, 'path') else admin.site.urls), # standard fallback
    path('', home_view, name='home'), 
    path('customers/', customers_view, name='customers'),
    path('add-to-cart/<int:movie_id>/', add_to_cart, name='add_to_cart'),
    path('cart/', cart_view, name='cart_view'),
    path('checkout/', checkout_view, name='checkout'), 
    path('analytics/', analytics_view, name='analytics'),
    path('cart/remove/<int:movie_id>/', remove_from_cart_view, name='remove_from_cart'),

    path('api/chat/', ai_chat_api, name='ai_chat_api'),
]
