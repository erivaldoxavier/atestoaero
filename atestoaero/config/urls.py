from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from django.urls import path

from atestoaero.core import views


urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("consulta/", views.public_consultation, name="public_consultation"),
    path("", views.dashboard, name="dashboard"),
    path("dashboard/rows/", views.dashboard_rows, name="dashboard_rows"),
    path("upload/", views.upload, name="upload"),
    path("documents/", views.documents, name="documents"),
    path("documents/new/", views.document_create, name="document_create"),
    path("documents/<int:pk>/edit/", views.document_edit, name="document_edit"),
    path("documents/<int:pk>/download/", views.document_download, name="document_download"),
    path("flights/<str:verification_id>/", views.flight_detail, name="flight_detail"),
    path("flights/<str:verification_id>/dossier/", views.flight_dossier, name="flight_dossier"),
    path("flights/<str:verification_id>/dossier.pdf", views.flight_dossier_pdf, name="flight_dossier_pdf"),
    path("flights/<str:verification_id>/status/", views.flight_processing_status, name="flight_processing_status"),
    path("flights/<str:verification_id>/publish/", views.publish_flight, name="publish_flight"),
    path("flights/<str:verification_id>/revoke/", views.revoke_flight, name="revoke_flight"),
    path("flights/<str:verification_id>/regulatory-report.json", views.regulatory_report, name="regulatory_report"),
    path("flights/<str:verification_id>/regulatory-package.zip", views.regulatory_package, name="regulatory_package"),
    path("verify/<str:verification_id>/", views.verify, name="verify"),
    path("verify/<str:verification_id>/certificate.pdf", views.certificate_pdf, name="certificate_pdf"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
