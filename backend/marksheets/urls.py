from django.urls import path

from .views import (
    DownloadMarksheetDemoView,
    DownloadMarksheetLogView,
    DownloadMarksheetPdfsView,
    MarksheetStatusView,
    PrepareMarksheetView,
    PreviewMarksheetView,
    SendMarksheetView,
    SendPreparedMarksheetView,
)


urlpatterns = [
    path("preview/", PreviewMarksheetView.as_view(), name="preview-marksheets"),
    path("prepare/", PrepareMarksheetView.as_view(), name="prepare-marksheets"),
    path("send/", SendMarksheetView.as_view(), name="send-marksheets"),
    path("send-prepared/", SendPreparedMarksheetView.as_view(), name="send-prepared-marksheets"),
    path("demo/", DownloadMarksheetDemoView.as_view(), name="marksheet-demo"),
    path("<int:batch_id>/status/", MarksheetStatusView.as_view(), name="marksheet-status"),
    path("<int:batch_id>/download-log/", DownloadMarksheetLogView.as_view(), name="marksheet-download-log"),
    path("<int:batch_id>/download-pdfs/", DownloadMarksheetPdfsView.as_view(), name="marksheet-download-pdfs"),
]
