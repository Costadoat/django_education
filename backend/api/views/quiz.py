"""Quiz : catalogue, passage, progression, résultats et correction."""
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from api.permissions import IsTeacher
from api.services import quiz as svc
from django_quiz.quiz.models import Category, Progress, Question, Quiz, Sitting


def _quiz_dict(q):
    return {'id': q.id, 'title': q.title, 'url': q.url, 'description': q.description,
            'category': q.category.category if q.category_id else None,
            'max_questions': q.max_questions, 'answers_at_end': q.answers_at_end,
            'exam_paper': q.exam_paper, 'single_attempt': q.single_attempt, 'pass_mark': q.pass_mark}


def _erreur(exc):
    return Response({'error': {'code': exc.code, 'message': exc.message, 'details': None}}, status=exc.status)


class QuizListView(APIView):
    """GET /quiz/?category=<nom>"""
    permission_classes = [AllowAny]

    def get(self, request):
        qs = Quiz.objects.filter(draft=False).select_related('category').order_by('title')
        cat = request.query_params.get('category')
        if cat:
            qs = qs.filter(category__category=cat)
        return Response([_quiz_dict(q) for q in qs])


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response([{'id': c.id, 'category': c.category} for c in Category.objects.order_by('category') if c.category])


class QuizDetailView(APIView):
    """GET /quiz/{url}/"""
    permission_classes = [AllowAny]

    def get(self, request, url):
        try:
            quiz = svc.charger_quiz(request.user, url)
        except svc.QuizError as exc:
            return _erreur(exc)
        return Response({**_quiz_dict(quiz), 'questions_count': quiz.get_max_score})


class _TakeView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'quiz'


class QuizSittingView(_TakeView):
    """POST /quiz/{url}/sitting/ — démarre ou reprend un passage."""

    def post(self, request, url):
        try:
            quiz = svc.charger_quiz(request.user, url)
            return Response(svc.ouvrir_session(request, quiz).etat())
        except svc.QuizError as exc:
            return _erreur(exc)


class QuizAnswerView(_TakeView):
    """POST /quiz/{url}/answer/ {question_id, answer}"""

    def post(self, request, url):
        qid, guess = request.data.get('question_id'), request.data.get('answer')
        if not str(qid).isdigit() or guess in (None, ''):
            return Response({'error': {'code': 'validation_error', 'message': 'question_id et answer sont requis.',
                                       'details': None}}, status=400)
        try:
            quiz = svc.charger_quiz(request.user, url)
            return Response(svc.ouvrir_session(request, quiz).repondre(int(qid), guess))
        except svc.QuizError as exc:
            return _erreur(exc)


class QuizProgressView(APIView):
    """GET /quiz/progress/ — scores par catégorie et examens passés."""

    def get(self, request):
        progress, _ = Progress.objects.get_or_create(user=request.user)
        scores = progress.list_all_cat_scores
        exams = Sitting.objects.filter(user=request.user, complete=True).select_related('quiz').order_by('-end')
        return Response({
            'categories': [{'category': c, 'score': v[0], 'possible': v[1],
                            'percent': v[2] if len(v) > 2 else 0} for c, v in scores.items()],
            'exams': [{'id': s.id, 'quiz': s.quiz.title, 'percent': s.get_percent_correct,
                       'score': s.current_score, 'max_score': s.get_max_score, 'end': s.end} for s in exams],
        })


class QuizResultsClasseView(APIView):
    """GET /quiz/results/ — matrice élèves × catégories (enseignants)."""
    permission_classes = [IsTeacher]

    def get(self, request):
        return Response(svc.resultats_classe())


class QuizResultsMoiView(APIView):
    """GET /quiz/results/me/"""

    def get(self, request):
        return Response(svc.resultats_utilisateur(request.user))


# ── Correction des examens (enseignants) ───────────────────────────────────
def _sitting_dict(s):
    return {'id': s.id, 'quiz': {'id': s.quiz_id, 'title': s.quiz.title},
            'user': {'id': s.user_id, 'username': s.user.username,
                     'nom': s.user.last_name, 'prenom': s.user.first_name},
            'score': s.current_score, 'max_score': s.get_max_score,
            'percent': s.get_percent_correct, 'start': s.start, 'end': s.end}


class MarkingListView(APIView):
    """GET /quiz/marking/?quiz_filter=&user_filter="""
    permission_classes = [IsTeacher]

    def get(self, request):
        qs = Sitting.objects.filter(complete=True).select_related('quiz', 'user').order_by('-end')
        if request.query_params.get('quiz_filter'):
            qs = qs.filter(quiz__title__icontains=request.query_params['quiz_filter'])
        if request.query_params.get('user_filter'):
            u = request.query_params['user_filter']
            qs = qs.filter(Q(user__username__icontains=u) | Q(user__last_name__icontains=u))
        return Response([_sitting_dict(s) for s in qs[:500]])


class MarkingDetailView(APIView):
    """GET /quiz/marking/{id}/ ; POST {question_id} bascule correct/incorrect."""
    permission_classes = [IsTeacher]

    def _detail(self, sitting):
        import json
        answers = json.loads(sitting.user_answers or '{}')
        incorrect = sitting.get_incorrect_questions
        questions = []
        for q in sitting.get_questions():
            questions.append({**svc.question_publique(q), 'your_answer': str(answers.get(str(q.id), '')),
                              'is_correct': q.id not in incorrect, 'explanation': q.explanation})
        return {**_sitting_dict(sitting), 'questions': questions}

    def get(self, request, pk):
        s = get_object_or_404(Sitting.objects.select_related('quiz', 'user'), pk=pk, complete=True)
        return Response(self._detail(s))

    def post(self, request, pk):
        s = get_object_or_404(Sitting.objects.select_related('quiz', 'user'), pk=pk, complete=True)
        qid = request.data.get('question_id')
        if not str(qid).isdigit():
            return Response({'error': {'code': 'validation_error', 'message': 'question_id requis.', 'details': None}}, status=400)
        q = get_object_or_404(Question, pk=int(qid))
        if q.id in s.get_incorrect_questions:
            s.remove_incorrect_question(q)
        else:
            s.add_incorrect_question(q)
        s.refresh_from_db()
        return Response(self._detail(s))
