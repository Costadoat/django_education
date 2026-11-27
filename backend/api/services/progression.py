"""Calcul du planning annuel (progression) à partir des séances et des réglages de dates."""
from datetime import date, timedelta

from django_education.models import reglage_date, seance

try:  # dépendance optionnelle : permet d'afficher les semaines de vacances
    from vacances_scolaires_france import SchoolHolidayDates
except Exception:  # pragma: no cover
    SchoolHolidayDates = None

ZONE_VACANCES = 'C'  # Paris


def _reglage(nom):
    obj = reglage_date.objects.filter(nom=nom).first()
    return obj.jour if obj else None


def _lundi(jour):
    return jour - timedelta(days=jour.weekday())


def _est_en_vacances(holidays, jour):
    if holidays is None:
        return False
    try:
        return (holidays.is_holiday_for_zone(jour, ZONE_VACANCES)
                and holidays.is_holiday_for_zone(jour + timedelta(days=1), ZONE_VACANCES)
                and jour.month != 8)
    except Exception:  # données de vacances indisponibles pour cette année
        return False


def _seance_dict(sean):
    res = sean.ressource
    nom_type, code = res.type_de_ressource()
    return {
        'id': sean.id,
        'ressource_id': res.id,
        'label': str(res).strip(),
        'sequence_numero': res.sequence.numero,
        'type': nom_type,
        'url_pdf': getattr(res, 'url_pdf', lambda: None)() if nom_type != 'ressource' else None,
    }


def construire_progression(aujourdhui=None):
    """Retourne {'semaines': [...], 'configuration_complete': bool}.

    Chaque séance de durée ``0`` est rattachée à la séance précédente du même
    type (séance « complémentaire ») ; sinon elle occupe ``duree_seance`` semaines.
    """
    aujourdhui = aujourdhui or date.today()
    rentree = _reglage('Rentrée')
    if rentree is None:
        return {'semaines': [], 'configuration_complete': False}
    concours_blancs = {d for d in (_reglage('Lundi concours blanc 1'), _reglage('Lundi concours blanc 2')) if d}

    colonnes = {'cours': [], 'td': [], 'tp': []}
    qs = seance.objects.select_related('ressource__sequence')
    for sean in qs:
        nom_type = sean.ressource.type_de_ressource()[0]
        if nom_type not in colonnes:
            continue
        liste = colonnes[nom_type]
        item = _seance_dict(sean)
        if sean.duree_seance == 0:
            if liste:
                liste[-1].append(item)
            else:
                liste.append([item])
        else:
            for _ in range(sean.duree_seance):
                liste.append([item])

    nb_creneaux = max((len(v) for v in colonnes.values()), default=0)
    for v in colonnes.values():
        v.extend([] for _ in range(nb_creneaux - len(v)))

    holidays = SchoolHolidayDates() if SchoolHolidayDates else None
    semaines, i, j = [], 0, 0
    debut = _lundi(rentree)
    while j < nb_creneaux and i < 80:  # garde-fou : une année ne dépasse pas 80 semaines
        lundi = debut + timedelta(days=7 * i)
        if lundi + timedelta(days=6) < aujourdhui:
            statut = 'past'
        elif lundi <= aujourdhui:
            statut = 'current'
        else:
            statut = 'future'
        semaine = {'index': i + 1, 'date': lundi.isoformat(), 'statut': statut,
                   'vacances': False, 'concours_blanc': False,
                   'cours': [], 'tds': [], 'tps': []}
        if _est_en_vacances(holidays, lundi):
            semaine['vacances'] = True
        elif lundi in concours_blancs:
            semaine['concours_blanc'] = True
        else:
            semaine['cours'] = colonnes['cours'][j]
            semaine['tds'] = colonnes['td'][j]
            semaine['tps'] = colonnes['tp'][j]
            j += 1
        semaines.append(semaine)
        i += 1
    return {'semaines': semaines, 'configuration_complete': True}
