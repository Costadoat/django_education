from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from django_education.models import fiche_synthese, item_synthese
from django_quiz.multichoice.models import Answer, MCQuestion
from django_quiz.quiz.models import Progress, Quiz

from .factories import PWD, creer_catalogue, creer_eleve, creer_notes, creer_prof

API = '/api/v1/'


def client_connecte(user):
    c = APIClient()
    assert c.login(username=user.username, password=PWD)
    return c


class AuthTests(TestCase):
    def setUp(self):
        self.eleve = creer_eleve()

    def test_login_logout_me(self):
        c = APIClient()
        self.assertIsNone(c.get(API + 'auth/me/').json()['user'])
        r = c.post(API + 'auth/login/', {'username': 'eleve1', 'password': PWD})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['user']['role'], 'student')
        self.assertEqual(c.get(API + 'auth/me/').json()['user']['username'], 'eleve1')
        self.assertEqual(c.post(API + 'auth/logout/').status_code, 204)
        self.assertIsNone(c.get(API + 'auth/me/').json()['user'])

    def test_mauvais_mot_de_passe_format_erreur(self):
        r = APIClient().post(API + 'auth/login/', {'username': 'eleve1', 'password': 'x'})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()['error']['code'], 'invalid_credentials')

    def test_non_authentifie_renvoie_401(self):
        r = APIClient().get(API + 'fiches/')
        self.assertEqual(r.status_code, 401)
        self.assertIn('error', r.json())

    def test_csrf_exige_pour_utilisateur_connecte(self):
        c = APIClient(enforce_csrf_checks=True)
        c.force_login(self.eleve)
        self.assertEqual(c.post(API + 'auth/password-change/', {}).status_code, 403)

    def test_changement_mot_de_passe(self):
        c = client_connecte(self.eleve)
        r = c.post(API + 'auth/password-change/', {'old_password': PWD, 'new_password': 'Autre-mdp-très-long-91'})
        self.assertEqual(r.status_code, 204)
        self.assertEqual(c.get(API + 'auth/me/').json()['user']['username'], 'eleve1')  # reste connecté
        r = c.post(API + 'auth/password-change/', {'old_password': 'faux', 'new_password': 'Autre-mdp-très-long-91'})
        self.assertEqual(r.status_code, 400)


class CatalogueTests(TestCase):
    def setUp(self):
        self.seq, self.cours, self.fam, self.comp = creer_catalogue()
        Quiz.objects.create(title='Publié', url='SI-S01-pub', draft=False)
        Quiz.objects.create(title='Brouillon', url='SI-S01-brouillon', draft=True)

    def test_sequence_detail_public(self):
        r = APIClient().get(API + 'sequences/%d/' % self.seq.id)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data['cours'][0]['nom'], 'Cours un')
        self.assertEqual(data['cours'][0]['str_numero'], '01')

    def test_sequence_inconnue_404(self):
        self.assertEqual(APIClient().get(API + 'sequences/999/').status_code, 404)

    def test_liste_quiz_exclut_brouillons(self):
        titres = [q['title'] for q in APIClient().get(API + 'quiz/').json()]
        self.assertEqual(titres, ['Publié'])

    def test_famille_et_competence(self):
        r = APIClient().get(API + 'familles-competences/%d/' % self.fam.id).json()
        self.assertEqual(r['image'], 'analyser')
        self.assertEqual(r['competences'][0]['reference'], 'A1')
        self.assertEqual(APIClient().get(API + 'competences/%d/' % self.comp.id).json()['mes_notes'], None)

    def test_progression_non_configuree(self):
        r = APIClient().get(API + 'progression/').json()
        self.assertFalse(r['configuration_complete'])


class ResultatsTests(TestCase):
    def setUp(self):
        _, _, _, self.comp = creer_catalogue()
        self.a, self.b, self.prof = creer_eleve('a'), creer_eleve('b', 'Martin', 'Tom'), creer_prof()
        creer_notes(self.a, self.comp, [4, 2, 9])  # 9 = non traité, exclu des moyennes

    def test_radar_exclut_non_traite(self):
        r = client_connecte(self.a).get(API + 'etudiants/%d/resultats/general/' % self.a.pk).json()
        self.assertEqual(r['labels'], ['Analyser'])
        self.assertEqual(r['eleve'], [3.0])

    def test_eleve_ne_voit_pas_un_autre_eleve(self):
        r = client_connecte(self.b).get(API + 'etudiants/%d/resultats/general/' % self.a.pk)
        self.assertEqual(r.status_code, 403)

    def test_prof_voit_tout_anonyme_rien(self):
        url = API + 'etudiants/%d/resultats/competences/' % self.a.pk
        self.assertEqual(client_connecte(self.prof).get(url).status_code, 200)
        self.assertEqual(APIClient().get(url).status_code, 401)

    def test_resultats_ds_sans_parametrage_ne_plante_pas(self):
        r = client_connecte(self.a).get(API + 'etudiants/%d/resultats/ds/' % self.a.pk)
        self.assertEqual(r.status_code, 200)
        ds = r.json()['ds'][0]
        self.assertEqual(ds['notes'], [4.0, 2.0, None])
        self.assertIsNone(ds['note'])

    def test_liste_eleves_reservee_aux_profs(self):
        self.assertEqual(client_connecte(self.a).get(API + 'etudiants/').status_code, 403)
        self.assertEqual(len(client_connecte(self.prof).get(API + 'etudiants/').json()), 2)

    def test_suivi_interdit_aux_eleves(self):
        url = API + 'etudiants/%d/suivi/' % self.a.pk
        self.assertEqual(client_connecte(self.a).get(url).status_code, 403)
        c = client_connecte(self.prof)
        self.assertEqual(c.post(url, {'date': '2025-01-02', 'note': 'RAS'}).status_code, 201)
        self.assertEqual(len(c.get(url).json()['notes']), 1)

    def test_autoevaluation(self):
        url = API + 'etudiants/%d/autoevaluation/%d/' % (self.a.pk, self.comp.id)
        c = client_connecte(self.a)
        self.assertEqual(c.put(url, {'note': 3.5}).status_code, 200)
        self.assertEqual(c.put(url, {'note': 7}).status_code, 400)
        self.assertEqual(client_connecte(self.prof).put(url, {'note': 1}).status_code, 403)
        self.assertEqual(client_connecte(self.b).put(url, {'note': 1}).status_code, 403)
        self.assertEqual(APIClient().put(url, {'note': 1}).status_code, 401)


class FichesTests(TestCase):
    def setUp(self):
        seq, self.cours, _, _ = creer_catalogue()
        self.fiche = fiche_synthese.objects.create(ressource=self.cours)
        self.item = item_synthese.objects.create(fiche_synthese=self.fiche, numero=1, question='Q ?', reponse='CORRIGÉ')
        self.a, self.b, self.prof = creer_eleve('a'), creer_eleve('b'), creer_prof()

    def test_corrige_jamais_envoye_a_un_eleve(self):
        r = client_connecte(self.a).get(API + 'fiches/%d/' % self.fiche.id)
        self.assertNotIn('CORRIGÉ', r.content.decode())
        r = client_connecte(self.prof).get(API + 'fiches/%d/' % self.fiche.id)
        self.assertEqual(r.json()['items'][0]['reponse_modele'], 'CORRIGÉ')

    def test_saisie_reponses(self):
        c, url = client_connecte(self.a), API + 'fiches/%d/reponses/' % self.fiche.id
        self.assertEqual(c.put(url, {'reponses': {str(self.item.id): 'ma réponse'}}).status_code, 204)
        self.assertEqual(c.get(API + 'fiches/%d/' % self.fiche.id).json()['items'][0]['reponse'], 'ma réponse')
        self.assertEqual(c.put(url, {'reponses': {'9999': 'x'}}).status_code, 400)

    def test_eleve_ne_peut_pas_cibler_un_autre(self):
        r = client_connecte(self.a).get(API + 'fiches/%d/?etudiant=%d' % (self.fiche.id, self.b.pk))
        self.assertEqual(r.status_code, 403)

    def test_matrice_de_suivi_reservee_aux_profs(self):
        self.assertEqual(client_connecte(self.a).get(API + 'fiches/suivi/').status_code, 403)
        self.assertEqual(client_connecte(self.prof).get(API + 'fiches/suivi/').status_code, 200)


class QuizTests(TestCase):
    def setUp(self):
        self.quiz = Quiz.objects.create(title='Q', url='q', draft=False, answers_at_end=False, pass_mark=50)
        self.q1 = MCQuestion.objects.create(content='1+1 ?')
        self.q2 = MCQuestion.objects.create(content='2+2 ?')
        for q, bonne in ((self.q1, '2'), (self.q2, '4')):
            q.quiz.add(self.quiz)
            Answer.objects.create(question=q, content=bonne, correct=True)
            Answer.objects.create(question=q, content='faux', correct=False)

    def _run(self, c):
        etat = c.post(API + 'quiz/q/sitting/').json()
        self.assertEqual(etat['status'], 'in_progress')
        self.assertNotIn('correct', str(etat['question']['answers']))  # pas de fuite de la solution
        resultats = []
        while etat['status'] == 'in_progress':
            q = etat['question']
            bonne = Answer.objects.get(question_id=q['id'], correct=True)
            etat = c.post(API + 'quiz/q/answer/', {'question_id': q['id'], 'answer': str(bonne.id)}).json()
            resultats.append(etat)
        return etat

    def test_anonyme_parcours_complet(self):
        final = self._run(APIClient())
        self.assertEqual(final['result']['score'], 2)
        self.assertEqual(final['result']['percent'], 100)

    def test_eleve_met_a_jour_sa_progression(self):
        eleve = creer_eleve()
        final = self._run(client_connecte(eleve))
        self.assertEqual(final['result']['score'], 2)
        self.assertTrue(Progress.objects.filter(user=eleve).exists())

    def test_reponse_d_une_autre_question_refusee(self):
        c = APIClient()
        etat = c.post(API + 'quiz/q/sitting/').json()
        courante = etat['question']['id']
        autre = self.q2 if courante == self.q1.id else self.q1
        intrus = Answer.objects.get(question=autre, correct=True)
        r = c.post(API + 'quiz/q/answer/', {'question_id': courante, 'answer': str(intrus.id)})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()['error']['code'], 'invalid_answer')

    def test_question_hors_sequence_409(self):
        c = APIClient()
        etat = c.post(API + 'quiz/q/sitting/').json()
        hors = self.q2.id if etat['question']['id'] == self.q1.id else self.q1.id
        r = c.post(API + 'quiz/q/answer/', {'question_id': hors, 'answer': '1'})
        self.assertEqual(r.status_code, 409)

    def test_brouillon_inaccessible(self):
        Quiz.objects.create(title='B', url='b', draft=True)
        self.assertEqual(APIClient().post(API + 'quiz/b/sitting/').status_code, 403)

    def test_matrice_classe_reservee_aux_profs(self):
        self.assertEqual(client_connecte(creer_eleve()).get(API + 'quiz/results/').status_code, 403)
        self.assertEqual(client_connecte(creer_prof()).get(API + 'quiz/results/').status_code, 200)


class OutilsTests(TestCase):
    def test_contact(self):
        c = APIClient()
        corps = {'sender': 'a@b.fr', 'subject': 'Hello', 'message': 'Bonjour', 'cc_myself': True}
        self.assertEqual(c.post(API + 'contact/', corps).status_code, 204)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ['a@b.fr'])
        self.assertNotEqual(mail.outbox[0].from_email, 'a@b.fr')
        self.assertEqual(c.post(API + 'contact/', {**corps, 'website': 'spam'}).status_code, 204)
        self.assertEqual(len(mail.outbox), 1)  # pot de miel : rien d'envoyé
        self.assertEqual(c.post(API + 'contact/', {'sender': 'pas-un-mail'}).status_code, 400)

