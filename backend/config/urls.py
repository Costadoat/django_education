from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.generic import RedirectView

from config import legacy
from config.sitemaps import CompetenceSitemap, SequenceSitemap, StaticSitemap, SystemeSitemap

sitemaps = {'static': StaticSitemap, 'sequences': SequenceSitemap,
            'systemes': SystemeSitemap, 'competences': CompetenceSitemap}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('api.urls')),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    # Lecteur SysML (ExtJS) : rendu côté serveur, intégré dans React via <iframe>
    path('legacy/systeme/<int:id_systeme>/sysml', legacy.sysml),
    path('legacy/systeme/<int:id_systeme>/images/<str:nom>', legacy.sysml_image),
    path('legacy/systeme/<int:id_systeme>/app/view/<str:fichier>', legacy.sysml_app),
    path('legacy/systeme/<int:id_systeme>/<str:dossier>/<str:nom>', legacy.sysml_donnee),
    # Anciennes URLs de fichiers téléversés (avant MEDIA_URL)
    path('uploads/<path:chemin>', RedirectView.as_view(url='/media/uploads/%(chemin)s')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns += [
    # Toute autre URL est gérée par React Router
    re_path(r'^(?!api/|admin/|static/|media/|legacy/|sitemap\.xml).*$', legacy.SpaView.as_view()),
]
