import re

from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from rest_framework.test import APIClient

from django_education.models import Utilisateur

from .factories import PWD, creer_eleve, creer_prof

API = '/api/v1/'
NOUVEAU = 'Un-nouveau-mot-de-passe-91!'


def connecte(user):
    c = APIClient()
    assert c.login(username=user.username, password=PWD)
    return c


def peut_se_connecter(identifiant, mdp):
    return APIClient().post(API + 'auth/login/', {'username': identifiant, 'password': mdp}).status_code == 200


def extraire_lien(message):
    m = re.search(r'/mot-de-passe/reinitialiser/([^/\s]+)/([^/\s]+)', message.body)
    assert m, message.body
    return m.group(1), m.group(2)


@override_settings(SITE_URL='https://exemple.fr')
class ReinitialisationParEmailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.eleve = creer_eleve('a')
        self.eleve.email = 'a@ex.fr'
        self.eleve.save()

    def demander(self, email='a@ex.fr'):
        return APIClient().post(API + 'auth/password-reset/', {'email': email})

    def test_parcours_complet(self):
        self.assertEqual(self.demander().status_code, 204)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['a@ex.fr'])
        self.assertIn('https://exemple.fr/mot-de-passe/reinitialiser/', mail.outbox[0].body)
        self.assertIn('identifiant : a', mail.outbox[0].body)
        uid, token = extraire_lien(mail.outbox[0])
        r = APIClient().post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': NOUVEAU})
        self.assertEqual(r.status_code, 204, r.content)
        self.assertTrue(peut_se_connecter('a@ex.fr', NOUVEAU))
        self.assertFalse(peut_se_connecter('a@ex.fr', PWD))

    def test_lien_a_usage_unique(self):
        self.demander()
        uid, token = extraire_lien(mail.outbox[0])
        c = APIClient()
        self.assertEqual(c.post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': NOUVEAU}).status_code, 204)
        r = c.post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': 'Encore-un-autre-72?'})
        self.assertEqual((r.status_code, r.json()['error']['code']), (400, 'invalid_token'))
        self.assertTrue(peut_se_connecter('a@ex.fr', NOUVEAU))

    def test_lien_expire(self):
        self.demander()
        uid, token = extraire_lien(mail.outbox[0])
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            r = APIClient().post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': NOUVEAU})
        self.assertEqual(r.json()['error']['code'], 'invalid_token')
        self.assertTrue(peut_se_connecter('a@ex.fr', PWD))

    def test_lien_falsifie(self):
        self.demander()
        uid, token = extraire_lien(mail.outbox[0])
        c = APIClient()
        for corps in ({'uid': uid, 'token': token[:-3] + 'abc'}, {'uid': 'zz', 'token': token}, {'uid': uid, 'token': 'x'}):
            r = c.post(API + 'auth/password-reset/confirm/', {**corps, 'new_password': NOUVEAU})
            self.assertEqual(r.status_code, 400)
        self.assertTrue(peut_se_connecter('a@ex.fr', PWD))

    def test_mot_de_passe_trop_faible_refuse_sans_consommer_le_lien(self):
        self.demander()
        uid, token = extraire_lien(mail.outbox[0])
        c = APIClient()
        r = c.post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': '12345678'})
        self.assertEqual(r.status_code, 400)
        self.assertIn('new_password', r.json()['error']['details'])
        self.assertEqual(c.post(API + 'auth/password-reset/confirm/', {'uid': uid, 'token': token, 'new_password': NOUVEAU}).status_code, 204)

    def test_meme_reponse_si_le_compte_n_existe_pas(self):
        inconnu = self.demander('personne@ex.fr')
        connu = self.demander()
        self.assertEqual((inconnu.status_code, inconnu.content), (connu.status_code, connu.content))
        self.assertEqual(len(mail.outbox), 1)  # un seul mail : celui du compte existant

    def test_adresse_mal_formee(self):
        self.assertEqual(self.demander('pas-un-mail').status_code, 400)

    def test_compte_inactif_ne_recoit_rien(self):
        self.eleve.is_active = False
        self.eleve.save()
        self.assertEqual(self.demander().status_code, 204)
        self.assertEqual(mail.outbox, [])

    def test_quota_par_adresse(self):
        for _ in range(5):
            self.demander()
        self.assertEqual(len(mail.outbox), 3)

    def test_panne_smtp_ne_change_pas_la_reponse(self):
        from unittest import mock
        with mock.patch('api.services.mot_de_passe.mail.get_connection', side_effect=OSError('SMTP down')):
            self.assertEqual(self.demander().status_code, 204)

    def test_limitation_par_visiteur(self):
        c = APIClient()
        codes = [c.post(API + 'auth/password-reset/', {'email': 'x%d@ex.fr' % i}).status_code for i in range(7)]
        self.assertEqual(codes[:5], [204] * 5)
        self.assertEqual(codes[5], 429)


class ReinitialisationParEnseignantTests(TestCase):
    def setUp(self):
        cache.clear()
        self.prof, self.eleve, self.autre = creer_prof(), creer_eleve('a'), creer_eleve('b')

    def url(self, user):
        return API + 'etudiants/%d/reinitialiser-mot-de-passe/' % user.pk

    def test_l_enseignant_obtient_un_nouveau_mot_de_passe(self):
        r = connecte(self.prof).post(self.url(self.eleve))
        self.assertEqual(r.status_code, 200)
        nouveau = r.json()['mot_de_passe']
        self.assertGreaterEqual(len(nouveau), 10)
        self.assertEqual(r['Cache-Control'], 'no-store')
        self.assertTrue(peut_se_connecter('a', nouveau))
        self.assertFalse(peut_se_connecter('a', PWD))
        self.assertTrue(peut_se_connecter('b', PWD))  # les autres comptes ne bougent pas

    def test_deux_reinitialisations_donnent_deux_mots_de_passe_differents(self):
        c = connecte(self.prof)
        self.assertNotEqual(c.post(self.url(self.eleve)).json()['mot_de_passe'], c.post(self.url(self.eleve)).json()['mot_de_passe'])

    def test_reserve_aux_enseignants(self):
        self.assertEqual(connecte(self.eleve).post(self.url(self.autre)).status_code, 403)
        self.assertEqual(connecte(self.eleve).post(self.url(self.eleve)).status_code, 403)
        self.assertEqual(APIClient().post(self.url(self.eleve)).status_code, 401)
        self.assertTrue(peut_se_connecter('b', PWD))

    def test_ne_vise_que_des_eleves(self):
        self.assertEqual(connecte(self.prof).post(self.url(self.prof)).status_code, 404)

    def test_le_mot_de_passe_n_est_pas_journalise(self):
        with self.assertLogs('api.views.etudiants', level='INFO') as logs:
            nouveau = connecte(self.prof).post(self.url(self.eleve)).json()['mot_de_passe']
        self.assertNotIn(nouveau, '\n'.join(logs.output))


class AdministrationUtilisateursTests(TestCase):
    def setUp(self):
        self.admin = Utilisateur.objects.create_superuser('admin', 'admin@ex.fr', PWD)
        self.eleve = creer_eleve('a')
        self.c = Client()
        self.c.force_login(self.admin)

    def test_pages_d_administration(self):
        for url in ('/admin/django_education/utilisateur/', '/admin/django_education/utilisateur/add/',
                    '/admin/django_education/utilisateur/%d/change/' % self.eleve.pk,
                    '/admin/django_education/utilisateur/%d/password/' % self.eleve.pk):
            self.assertEqual(self.c.get(url).status_code, 200, url)

    def test_le_mot_de_passe_est_modifiable_et_haché(self):
        r = self.c.post('/admin/django_education/utilisateur/%d/password/' % self.eleve.pk,
                        {'password1': NOUVEAU, 'password2': NOUVEAU})
        self.assertEqual(r.status_code, 302, r.content[:300])
        self.eleve.refresh_from_db()
        self.assertTrue(self.eleve.password.startswith(('pbkdf2_', 'md5$')))
        self.assertTrue(peut_se_connecter('a', NOUVEAU))

    def test_creation_d_un_utilisateur_avec_roles(self):
        r = self.c.post('/admin/django_education/utilisateur/add/', {
            'username': 'nouveau@ex.fr', 'password1': NOUVEAU, 'password2': NOUVEAU})
        self.assertEqual(r.status_code, 302, r.content[:400])
        self.assertTrue(peut_se_connecter('nouveau@ex.fr', NOUVEAU))
        self.assertIn('is_student', self.c.get('/admin/django_education/utilisateur/%d/change/' % Utilisateur.objects.get(username='nouveau@ex.fr').pk).content.decode())
