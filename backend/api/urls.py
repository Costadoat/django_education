"""Routes de l'API REST — préfixe /api/v1/.

Conventions : ressources au pluriel, kebab-case, identifiants = clé primaire,
JSON en snake_case, erreurs au format {"error": {...}} (voir api/exceptions.py).
"""
from django.urls import path
from rest_framework.routers import SimpleRouter

from api.views import auth, catalogue, comptes_rendus, divers, etudiants, fiches, quiz


router = SimpleRouter()
router.register('sequences', catalogue.SequenceViewSet, basename='sequence')
router.register('familles-competences', catalogue.FamilleCompetenceViewSet, basename='famille-competence')
router.register('competences', catalogue.CompetenceViewSet, basename='competence')
router.register('systemes', catalogue.SystemeViewSet, basename='systeme')
router.register('ds', catalogue.DSViewSet, basename='ds')

urlpatterns = [
    # Authentification
    path('auth/csrf/', auth.CsrfView.as_view()),
    path('auth/login/', auth.LoginView.as_view()),
    path('auth/logout/', auth.LogoutView.as_view()),
    path('auth/me/', auth.MeView.as_view()),
    path('auth/password-change/', auth.PasswordChangeView.as_view()),
    path('auth/password-reset/', auth.PasswordResetView.as_view()),
    path('auth/password-reset/confirm/', auth.PasswordResetConfirmView.as_view()),
    path('config/', divers.ConfigView.as_view()),

    # Catalogue public
    path('informatique/', catalogue.InformatiqueView.as_view()),
    path('types-fichiers/', catalogue.TypeFichierView.as_view()),
    path('ressources/<int:pk>/videos/', catalogue.RessourceVideosView.as_view()),
    path('progression/', catalogue.ProgressionView.as_view()),
    path('contact/', divers.ContactView.as_view()),

    # Élèves
    path('etudiants/', etudiants.EtudiantListView.as_view()),
    path('etudiants/<int:etudiant_id>/resultats/general/', etudiants.ResultatsGeneralView.as_view()),
    path('etudiants/<int:etudiant_id>/resultats/competences/', etudiants.ResultatsCompetencesView.as_view()),
    path('etudiants/<int:etudiant_id>/resultats/ds/', etudiants.ResultatsDSView.as_view()),
    path('etudiants/<int:etudiant_id>/autoevaluation/', etudiants.AutoevaluationView.as_view()),
    path('etudiants/<int:etudiant_id>/autoevaluation/<int:competence_id>/',
         etudiants.AutoevaluationCompetenceView.as_view()),
    path('etudiants/<int:etudiant_id>/suivi/', etudiants.SuiviView.as_view()),
    path('etudiants/<int:etudiant_id>/reinitialiser-mot-de-passe/', etudiants.ReinitialiserMotDePasseView.as_view()),

    # Fiches de synthèse
    path('fiches/', fiches.FicheListView.as_view()),
    path('fiches/suivi/', fiches.FicheSuiviView.as_view()),
    path('fiches/<int:pk>/', fiches.FicheDetailView.as_view()),
    path('fiches/<int:pk>/reponses/', fiches.FicheReponsesView.as_view()),
    path('fiches/<int:pk>/pdf/', fiches.FichePdfView.as_view()),

    # Quiz (les chemins fixes avant <url>)
    path('quiz/', quiz.QuizListView.as_view()),
    path('quiz/categories/', quiz.CategoryListView.as_view()),
    path('quiz/progress/', quiz.QuizProgressView.as_view()),
    path('quiz/results/', quiz.QuizResultsClasseView.as_view()),
    path('quiz/results/me/', quiz.QuizResultsMoiView.as_view()),
    path('quiz/marking/', quiz.MarkingListView.as_view()),
    path('quiz/marking/<int:pk>/', quiz.MarkingDetailView.as_view()),
    path('quiz/<str:url>/', quiz.QuizDetailView.as_view()),
    path('quiz/<str:url>/sitting/', quiz.QuizSittingView.as_view()),
    path('quiz/<str:url>/answer/', quiz.QuizAnswerView.as_view()),


    # Comptes rendus de TP
    path('comptes-rendus/', comptes_rendus.ListeEtDepotView.as_view()),
    path('comptes-rendus/mes/', comptes_rendus.MesComptesRendusView.as_view()),
    path('comptes-rendus/manquants/', comptes_rendus.ManquantsView.as_view()),
    path('comptes-rendus/<int:pk>/', comptes_rendus.DetailView.as_view()),
    path('comptes-rendus/<int:pk>/fichier/', comptes_rendus.FichierView.as_view()),
    path('comptes-rendus/<int:pk>/correction/', comptes_rendus.CorrectionView.as_view()),
    path('comptes-rendus/<int:pk>/annotations/', comptes_rendus.AnnotationsView.as_view()),
    path('comptes-rendus/<int:pk>/verrou/', comptes_rendus.VerrouView.as_view()),
    path('systemes/<int:pk>/comptes-rendus/', comptes_rendus.SystemeComptesRendusView.as_view()),

    # Outils enseignants
    path('admin-tools/import-eleves/', divers.ImportElevesView.as_view()),
] + router.urls
