from django.contrib.auth import views as auth_views
from django.urls import path

from . import pages, views
from .forms import LoginForm

urlpatterns = [
    path("", pages.landing, name="home"),
    path(
        "login/",
        auth_views.LoginView.as_view(authentication_form=LoginForm, redirect_authenticated_user=True,
                                     template_name="registration/auth.html"),
        name="login",
    ),
    path("signup/", pages.signup, name="signup"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", pages.dashboard, name="dashboard"),
    path("history/", pages.history, name="history"),
    path("history/<int:search_id>/delete/", pages.delete_search, name="delete_search"),
    path("history/clear/", pages.clear_history, name="clear_history"),
    path("match/", views.photo_match, name="photo_match"),
    path("results/<uuid:match_id>/", views.results, name="results"),
]
