from django.urls import path

from .views import DownloadLogView, DownloadNoticeDemoView, NoticeStatusView, PreviewNoticeView, SendNoticeView


urlpatterns = [
    path("preview/", PreviewNoticeView.as_view(), name="preview-notice"),
    path("demo/", DownloadNoticeDemoView.as_view(), name="notice-demo"),
    path("send/", SendNoticeView.as_view(), name="send-notice"),
    path("<int:batch_id>/status/", NoticeStatusView.as_view(), name="notice-status"),
    path("<int:batch_id>/download-log/", DownloadLogView.as_view(), name="download-log"),
]
