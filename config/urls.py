from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Campus Hub System Administration"
admin.site.site_title = "Campus Hub Admin"
admin.site.index_title = "Protected system administration"

urlpatterns = [
    path("system-admin/", admin.site.urls),
    path("", include("hub.urls")),
]
