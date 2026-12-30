from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("add-funds/", views.add_funds, name="add_funds"),
    path("send/", views.send_money, name="send_money"),
    path("history/", views.history, name="history"),
    path("account/", views.account, name="account"),
    path("qr/", views.qr_pay, name="qr"),
]
