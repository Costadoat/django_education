"""Moteur de quiz : passage d'un quiz (élève connecté ou visiteur anonyme) et scores.

La logique reprend celle de l'ancienne application `django_quiz` mais sans rendu HTML :
les méthodes renvoient des dictionnaires prêts à être sérialisés en JSON.
"""
import random

from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404

from django_quiz.essay.models import Essay_Question
from django_quiz.multichoice.models import Answer, MCQuestion
from django_quiz.quiz.models import Category, Progress, Question, Quiz, Sitting
from django_quiz.true_false.models import TF_Question

DUREE_SESSION_ANONYME = 3 * 24 * 3600


class QuizError(Exception):
    """Erreur métier convertie en réponse HTTP par la vue."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


# ── Sérialisation d'une question ───────────────────────────────────────────
def type_question(question):
    if isinstance(question, MCQuestion):
        return 'mc'
    if isinstance(question, TF_Question):
        return 'tf'
    if isinstance(question, Essay_Question):
        return 'essay'
    return 'unknown'


def question_publique(question):
    """Question telle qu'envoyée au client : jamais la bonne réponse."""
    kind = type_question(question)
    if kind == 'mc':
        answers = [{'id': str(a_id), 'content': content} for a_id, content in question.get_answers_list()]
    elif kind == 'tf':
        answers = [{'id': 'True', 'content': 'Vrai'}, {'id': 'False', 'content': 'Faux'}]
    else:
        answers = []
    return {
        'id': question.id,
        'type': kind,
        'content': question.content,
        'figure': question.figure.url if question.figure else None,
        'category': str(question.category) if question.category_id else None,
        'answers': answers,
    }


def correction(question, guess, is_correct):
    """Retour immédiat après une réponse (si le quiz n'est pas en « corrigé à la fin »)."""
    kind = type_question(question)
    if kind == 'mc':
        answers = [{'id': str(a.id), 'content': a.content, 'correct': a.correct} for a in question.get_answers()]
    elif kind == 'tf':
        answers = [{'id': 'True', 'content': 'Vrai', 'correct': question.correct is True},
                   {'id': 'False', 'content': 'Faux', 'correct': question.correct is False}]
    else:
        answers = []
    return {
        'question_id': question.id,
        'content': question.content,
        'type': kind,
        'your_answer': str(guess),
        'is_correct': bool(is_correct),
        'answers': answers,
        'explanation': question.explanation,
    }


def verifier_reponse(question, guess):
    """Valide la forme de la réponse et dit si elle est correcte.

    Rejette une réponse qui ne correspond pas à la question (ex. identifiant
    de réponse appartenant à une autre question).
    """
    kind = type_question(question)
    if kind == 'mc':
        if not Answer.objects.filter(pk=guess if str(guess).isdigit() else 0, question=question).exists():
            raise QuizError('invalid_answer', "Réponse invalide pour cette question.")
    elif kind == 'tf':
        if str(guess) not in ('True', 'False'):
            raise QuizError('invalid_answer', "Réponse invalide pour cette question.")
    elif kind == 'essay':
        guess = str(guess)
    else:
        raise QuizError('unsupported_question', "Type de question non géré.", 500)
    return bool(question.check_if_correct(guess))


# ── Passage du quiz ────────────────────────────────────────────────────────
def charger_quiz(user, url):
    quiz = get_object_or_404(Quiz, url=url)
    if quiz.draft and not user.has_perm('quiz.change_quiz'):
        raise QuizError('forbidden', "Ce quiz n'est pas encore publié.", 403)
    return quiz


def _etat(quiz, question, progress, previous=None, result=None):
    return {
        'quiz': {'id': quiz.id, 'title': quiz.title, 'url': quiz.url,
                 'answers_at_end': quiz.answers_at_end},
        'status': 'complete' if result is not None else 'in_progress',
        'progress': {'answered': progress[0], 'total': progress[1]},
        'question': question_publique(question) if question else None,
        'previous': previous,
        'result': result,
    }


class SessionUtilisateur:
    """Quiz passé par un utilisateur connecté : état stocké dans `Sitting`."""

    def __init__(self, request, quiz):
        self.request, self.quiz, self.user = request, quiz, request.user
        try:
            sitting = Sitting.objects.user_sitting(self.user, quiz)
        except ImproperlyConfigured as exc:
            raise QuizError('empty_quiz', str(exc), 409)
        if sitting is False:
            raise QuizError('single_attempt', "Ce quiz n'autorise qu'une seule tentative.", 403)
        self.sitting = sitting

    def etat(self, previous=None):
        question = self.sitting.get_first_question()
        return _etat(self.quiz, question or None, self.sitting.progress(), previous)

    def repondre(self, question_id, guess):
        question = self.sitting.get_first_question()
        if question is False or question.id != question_id:
            raise QuizError('out_of_sync', "Cette question n'est plus la question en cours.", 409)
        correct = verifier_reponse(question, guess)
        progress, _ = Progress.objects.get_or_create(user=self.user)
        if correct:
            self.sitting.add_to_score(1)
            progress.update_score(question, 1, 1)
        else:
            self.sitting.add_incorrect_question(question)
            progress.update_score(question, 0, 1)
        previous = None if self.quiz.answers_at_end else correction(question, guess, correct)
        self.sitting.add_user_answer(question, guess)
        self.sitting.remove_first_question()

        if self.sitting.get_first_question() is False:
            return self._terminer(previous)
        return self.etat(previous)

    def _terminer(self, previous):
        sitting, quiz = self.sitting, self.quiz
        resultat = {
            'score': sitting.get_current_score,
            'max_score': sitting.get_max_score,
            'percent': sitting.get_percent_correct,
            'passed': sitting.check_if_passed,
            'message': sitting.result_message,
            'sitting_id': sitting.id if quiz.exam_paper else None,
        }
        sitting.mark_quiz_complete()
        if quiz.answers_at_end:
            incorrect = sitting.get_incorrect_questions
            resultat['incorrect_question_ids'] = incorrect
            resultat['questions'] = [
                {**question_publique(q), 'your_answer': str(q.user_answer),
                 'is_correct': q.id not in incorrect,
                 'answers': correction(q, q.user_answer, q.id not in incorrect)['answers'],
                 'explanation': q.explanation}
                for q in sitting.get_questions(with_answers=True)]
        if not quiz.exam_paper:
            sitting.delete()
        return _etat(quiz, None, (resultat['max_score'], resultat['max_score']), previous, resultat)


class SessionAnonyme:
    """Quiz passé sans compte : état stocké dans la session Django."""

    def __init__(self, request, quiz):
        if quiz.single_attempt:
            raise QuizError('login_required', "Ce quiz est réservé aux utilisateurs connectés.", 403)
        self.session, self.quiz = request.session, quiz
        self.k_list, self.k_score, self.k_data = quiz.anon_q_list(), quiz.anon_score_id(), quiz.anon_q_data()
        if self.k_list not in self.session:
            self._nouvelle_session()

    def _nouvelle_session(self):
        ids = [q.id for q in self.quiz.get_questions()]
        if not ids:
            raise QuizError('empty_quiz', "Ce quiz ne contient aucune question.", 409)
        if self.quiz.random_order:
            random.shuffle(ids)
        if self.quiz.max_questions and self.quiz.max_questions < len(ids):
            ids = ids[:self.quiz.max_questions]
        self.session.set_expiry(DUREE_SESSION_ANONYME)
        self.session[self.k_score] = 0
        self.session[self.k_list] = ids
        self.session[self.k_data] = {'incorrect_questions': [], 'order': ids}

    def _progress(self):
        total = len(self.session[self.k_data]['order'])
        return total - len(self.session[self.k_list]), total

    def etat(self, previous=None):
        ids = self.session[self.k_list]
        question = Question.objects.get_subclass(id=ids[0]) if ids else None
        return _etat(self.quiz, question, self._progress(), previous)

    def repondre(self, question_id, guess):
        ids = self.session[self.k_list]
        if not ids or ids[0] != question_id:
            raise QuizError('out_of_sync', "Cette question n'est plus la question en cours.", 409)
        question = Question.objects.get_subclass(id=question_id)
        correct = verifier_reponse(question, guess)
        data = self.session[self.k_data]
        if correct:
            self.session[self.k_score] += 1
        else:
            data['incorrect_questions'].append(question.id)
        self.session[self.k_data] = data  # force l'enregistrement de la session
        previous = None if self.quiz.answers_at_end else correction(question, guess, correct)
        self.session[self.k_list] = ids[1:]
        if not self.session[self.k_list]:
            return self._terminer(previous)
        return self.etat(previous)

    def _terminer(self, previous):
        score = self.session[self.k_score]
        ordre = self.session[self.k_data]['order']
        incorrect = self.session[self.k_data]['incorrect_questions']
        total = len(ordre)
        resultat = {
            'score': score, 'max_score': total,
            'percent': int(round(100.0 * score / total)) if total else 0,
            'passed': None, 'message': '', 'sitting_id': None,
        }
        if self.quiz.answers_at_end:
            questions = sorted(self.quiz.question_set.filter(id__in=ordre).select_subclasses(),
                               key=lambda q: ordre.index(q.id))
            resultat['incorrect_question_ids'] = incorrect
            resultat['questions'] = [
                {**question_publique(q), 'is_correct': q.id not in incorrect,
                 'answers': correction(q, '', q.id not in incorrect)['answers'],
                 'explanation': q.explanation} for q in questions]
        for cle in (self.k_list, self.k_data, self.k_score):
            self.session.pop(cle, None)
        return _etat(self.quiz, None, (total, total), previous, resultat)


def ouvrir_session(request, quiz):
    if request.user.is_authenticated:
        return SessionUtilisateur(request, quiz)
    return SessionAnonyme(request, quiz)


# ── Scores par catégorie (format CSV historique de Progress.score) ─────────
def lire_scores(score_csv):
    """'cat,3,5,cat2,1,2,' -> {'cat': (3, 5), 'cat2': (1, 2)}"""
    morceaux = (score_csv or '').split(',')[:-1]
    scores = {}
    for i in range(0, len(morceaux) - 2, 3):
        try:
            scores[morceaux[i]] = (int(morceaux[i + 1]), int(morceaux[i + 2]))
        except ValueError:
            continue  # donnée corrompue : on ignore ce triplet
    return scores


def niveau_ratio(score, possible):
    if not possible:
        return None
    ratio = score / possible
    return 'danger' if ratio < 0.3 else 'warning' if ratio < 0.7 else 'success'


def ligne_resultats(user, categories, progress):
    scores = lire_scores(progress.score) if progress else {}
    return {
        'id': user.id,
        'nom': user.last_name.replace('"', '').strip(),
        'prenom': user.first_name.replace('"', '').strip(),
        'scores': [
            {'score': scores[c][0], 'possible': scores[c][1], 'niveau': niveau_ratio(*scores[c])}
            if c in scores else None
            for c in categories],
    }


def resultats_classe(annee='PTSI'):
    from django_education.models import Etudiant
    categories = [c.category for c in Category.objects.order_by('id') if c.category]
    progress = {p.user_id: p for p in Progress.objects.all()}
    eleves = Etudiant.objects.filter(annee=annee).select_related('user') \
        .order_by('user__last_name', 'user__first_name')
    return {'categories': categories,
            'eleves': [ligne_resultats(e.user, categories, progress.get(e.user_id)) for e in eleves]}


def resultats_utilisateur(user):
    categories = [c.category for c in Category.objects.order_by('id') if c.category]
    progress, _ = Progress.objects.get_or_create(user=user)
    return {'categories': categories, 'eleves': [ligne_resultats(user, categories, progress)]}
