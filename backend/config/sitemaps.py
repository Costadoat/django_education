from django.contrib.sitemaps import Sitemap

from django_education.models import competence, sequence, systeme


class StaticSitemap(Sitemap):
    def items(self):
        return ['/', '/si/', '/info/', '/competences/', '/systemes/', '/si/ds/', '/contact/']

    def location(self, item):
        return item


class SequenceSitemap(Sitemap):
    def items(self):
        return sequence.objects.all()

    def location(self, obj):
        return '/si/%d/' % obj.numero


class SystemeSitemap(Sitemap):
    def items(self):
        return systeme.objects.all()

    def location(self, obj):
        return '/systeme/%d/' % obj.id


class CompetenceSitemap(Sitemap):
    def items(self):
        return competence.objects.all()

    def location(self, obj):
        return '/competence/%d/%d/' % (obj.famille_id, obj.id)
