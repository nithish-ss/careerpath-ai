from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "CareerPath AI Administration"
admin.site.site_title = "CareerPath AI Admin"
admin.site.index_title = "Manage Student Records"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("students.urls")),
]

# Serve uploaded media files while DEBUG = True (development only).
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
