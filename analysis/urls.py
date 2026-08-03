from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    path("crawl/", views.crawl, name="crawl"),

    path(
        "analyse/<int:report_id>/",
        views.analyse,
        name="analyse",
    ),

    path(
        "report/<int:report_id>/",
        views.report,
        name="report",
    ),

    path(
        "result/<int:id>/",
        views.result,
        name="result",
    ),

    path(
        "download/<int:report_id>/<str:filename>/",
        views.download,
        name="download",
    ),
]