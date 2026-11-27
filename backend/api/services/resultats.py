"""Statistiques de résultats d'un élève (radar général, détail par compétence, DS)."""
from collections import defaultdict
from decimal import Decimal

from django.db.models import Avg

from django_education.models import AutoEvaluation, DS, Note, competence, sequence

#: Valeur sentinelle stockée dans `Note.value` pour « question non traitée ».
NON_TRAITE = Decimal('9')
ANNEE_COURANTE = 'PTSI'


def _float(valeur):
    return None if valeur is None else round(float(valeur), 2)


def _notes_valides():
    return Note.objects.exclude(value=NON_TRAITE)


def radar_general(etudiant):
    """Moyenne par famille de compétences : élève vs classe."""
    cle = 'competence__famille__nom'
    classe = dict(_notes_valides().filter(etudiant__annee=ANNEE_COURANTE)
                  .values_list(cle).annotate(m=Avg('value')))
    eleve = dict(_notes_valides().filter(etudiant=etudiant).values_list(cle).annotate(m=Avg('value')))
    labels = sorted(classe)
    return {
        'labels': labels,
        'eleve': [_float(eleve.get(label)) for label in labels],
        'classe': [_float(classe.get(label)) for label in labels],
    }


def niveau(moyenne):
    """Couleur Bootstrap associée à une moyenne (0–5) ; None si pas de note."""
    if moyenne is None:
        return None
    if moyenne > 3.5:
        return 'success'
    if moyenne > 1.5:
        return 'warning'
    return 'danger'


def detail_competences(etudiant):
    """Moyenne par compétence : élève vs classe."""
    classe = list(_notes_valides().filter(etudiant__annee=ANNEE_COURANTE)
                  .values('competence_id', 'competence__famille_id', 'competence__reference', 'competence__nom')
                  .annotate(m=Avg('value')).order_by('competence_id'))
    eleve = {r['competence_id']: r['m'] for r in
             _notes_valides().filter(etudiant=etudiant).values('competence_id').annotate(m=Avg('value'))}
    lignes = []
    for row in classe:
        moyenne = _float(eleve.get(row['competence_id']))
        lignes.append({
            'id': row['competence_id'],
            'famille_id': row['competence__famille_id'],
            'reference': row['competence__reference'],
            'nom': row['competence__nom'],
            'moyenne': moyenne,
            'classe': _float(row['m']),
            'niveau': niveau(moyenne),
        })
    return {
        'labels': [l['reference'] for l in lignes],
        'eleve': [l['moyenne'] for l in lignes],
        'classe': [l['classe'] for l in lignes],
        'competences': lignes,
    }


def _parametres_note(ds):
    """Paramètres de calcul de la note d'un DS, ou None si le DS n'est pas (bien) paramétré."""
    try:
        return (ds.coefficients_liste(), ds.ajustement, ds.question_parties_liste(), ds.points_parties_liste())
    except (TypeError, ValueError, IndexError, AttributeError):
        return None


def _valeurs(valeurs_db):
    return [None if v is None or v == NON_TRAITE else float(v) for v in valeurs_db]


def _calculer_note(ds, params, notes):
    if params is None:
        return None
    coefficients, ajustement, question_parties, points_parties = params
    lisibles = ['X' if n is None else n for n in notes]
    try:
        return ds.calcul_note(coefficients, lisibles, ajustement, question_parties, points_parties)
    except (TypeError, ValueError, IndexError, ZeroDivisionError, AttributeError):
        return None


def classement_ds(ds, etudiant, params=None):
    """Rang de l'élève et moyenne de la classe pour un DS.

    Ne renvoie QUE des agrégats (jamais les notes ni le rang des autres élèves). Les ex æquo
    partagent le même rang ; les élèves dont la note n'est pas calculable sont ignorés."""
    params = params if params is not None else _parametres_note(ds)
    if params is None:
        return None
    par_eleve = defaultdict(list)
    for eleve_id, valeur in Note.objects.filter(ds=ds).order_by('etudiant_id', 'id') \
            .values_list('etudiant_id', 'value'):
        par_eleve[eleve_id].append(valeur)
    finales = {}
    for eleve_id, valeurs in par_eleve.items():
        note = _calculer_note(ds, params, _valeurs(valeurs))
        if note is not None:
            finales[eleve_id] = round(note, 2)
    if etudiant.pk not in finales:
        return None
    ma_note = finales[etudiant.pk]
    return {
        'rang': 1 + sum(1 for n in finales.values() if n > ma_note),
        'effectif': len(finales),
        'moyenne_classe': round(sum(finales.values()) / len(finales), 2),
    }


def resultats_ds(etudiant, avec_classement=False):
    """Notes détaillées de l'élève dans chaque DS, avec la note finale recalculée.

    `avec_classement` : ajoute le rang et la moyenne de la classe (réservé à l'élève lui-même)."""
    ds_ids = Note.objects.filter(etudiant=etudiant).values_list('ds_id', flat=True).distinct()
    sortie = []
    for ds in DS.objects.filter(id__in=list(ds_ids)).order_by('-date'):
        valeurs = list(Note.objects.filter(etudiant=etudiant, ds=ds).order_by('id')
                       .values_list('value', flat=True))
        notes = _valeurs(valeurs)
        params = _parametres_note(ds)
        note = _calculer_note(ds, params, notes)
        try:
            coefficients = ds.coefficients_liste() if note is not None else []
            parties = [{'numero': p[0], 'nb_questions': p[1], 'points': p[2]}
                       for p in ds.parties_liste()] if note is not None else []
        except (TypeError, ValueError, IndexError, AttributeError):
            coefficients, parties = [], []
        traitees = sum(1 for n in notes if n is not None)
        ligne = {
            'ds': {'id': ds.id, 'label': str(ds), 'date': ds.date.isoformat(), 'type': ds.type_de_ds,
                   'numero': ds.numero, 'ajustement': ds.ajustement, 'moyenne': ds.moyenne,
                   'ecart_type': ds.ecart_type},
            'notes': notes,
            'coefficients': coefficients,
            'parties': parties,
            'note': note,
            'taux_traitement': round(100 * traitees / len(notes), 1) if notes else 0.0,
        }
        if avec_classement:
            ligne['classement'] = classement_ds(ds, etudiant, params) if note is not None else None
        sortie.append(ligne)
    return sortie


def autoevaluation(etudiant, sequence_id=None):
    """Compétences travaillées dans une séquence, avec la note d'auto-évaluation de l'élève."""
    sequences = list(sequence.objects.all())
    if sequence_id is None and sequences:
        sequence_id = sequences[0].id
    comps = competence.objects.filter(ressource__sequence_id=sequence_id).distinct().order_by('id')
    notes = dict(AutoEvaluation.objects.filter(etudiant=etudiant, competence__in=comps)
                 .values_list('competence_id', 'note'))
    return {
        'sequence_id': sequence_id,
        'sequences': [{'id': s.id, 'numero': s.numero, 'nom': s.nom} for s in sequences],
        'competences': [{
            'id': c.id, 'famille_id': c.famille_id, 'reference': c.reference, 'nom': c.nom,
            'description': c.description, 'note': notes.get(c.id),
        } for c in comps],
    }
