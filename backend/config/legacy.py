"""Pages qui restent rendues côté serveur : le lecteur SysML (application ExtJS).

React l'affiche dans une <iframe src="/legacy/systeme/<id>/sysml">. Les URLs relatives
utilisées par le lecteur (images/, app/view/, <dossier>/<fichier>) sont résolues ici.
"""
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView

from django_education.models import github_raw, remove_accents, systeme

CDN_DATA = 'https://cdn.jsdelivr.net/gh/Costadoat/Sciences-Ingenieur@master/Systemes/'


def sysml(request, id_systeme):
    sys_ = get_object_or_404(systeme, pk=id_systeme)
    url_data = remove_accents(CDN_DATA + str(sys_) + '/SysMl/data.js')
    return render(request, 'sysml.html', {'id_systeme': id_systeme, 'url_data_js': url_data})


def sysml_image(request, id_systeme, nom):
    return redirect('%ssysml_player/images/%s' % (settings.STATIC_URL, nom))


def sysml_app(request, id_systeme, fichier):
    # Sources du lecteur servies localement (plus de dépendance au CDN GitHub)
    return redirect('%ssysml_player/app/view/%s' % (settings.STATIC_URL, fichier))


def sysml_donnee(request, id_systeme, dossier, nom):
    sys_ = get_object_or_404(systeme, pk=id_systeme)
    return redirect(remove_accents(
        '%sSciences-Ingenieur/master/Systemes/%s/SysMl/%s/%s' % (github_raw, sys_, dossier, nom)))


class SpaView(TemplateView):
    """Sert l'application React compilée (frontend/dist/index.html) pour toute URL non API."""

    def get(self, request, *args, **kwargs):
        index = settings.FRONTEND_DIST / 'index.html'
        if index.exists():
            return FileResponse(open(index, 'rb'), content_type='text/html; charset=utf-8')
        return HttpResponse(
            "<h1>Front React non compilé</h1><p>Lancez <code>npm run build</code> dans <code>frontend/</code>"
            " ou <code>npm run dev</code> (http://localhost:5173).</p>", status=503)
