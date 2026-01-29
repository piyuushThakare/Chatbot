"""
URL Configuration for Neuro AI Chatbot
File location: neuro/urls.py (inside your app folder)
"""

from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("logout/", views.logout_view, name="logout"),
    
    # Chat
    path("chat/", views.chat_page, name="chat"),
    path("chat_api/", views.chat_api, name="chat_api"),
]