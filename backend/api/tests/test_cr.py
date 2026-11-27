import shutil
import tempfile
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.services.comptes_rendus import lundi_courant
from django_education.models import CompteRendu, DS, Note, RecapCR, competence, famille_competence

from .factories import PDF, PWD, creer_eleve, creer_groupe, creer_ilot, creer_prof

API = '/api/v1/'


def connecte(user):
    c = APIClient()
    assert c.login(username=user.username, password=PWD)
    return c


def pdf(nom='cr.pdf', contenu=PDF):
    return SimpleUploadedFile(nom, contenu, content_type='application/pdf')


class StockagePrive(TestCase):
    """Les PDF sont écrits dans un dossier temporaire, jamais dans le dépôt."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)
        self.enterContext(override_settings(CR_ROOT=Path(self._tmp), SITE_URL='https://exemple.fr'))


class ClassementTests(TestCase):
    def setUp(self):
        fam = famille_competence.objects.create(reference='A', nom='Analyser', description='d')
        self.comp = competence.objects.create(famille=fam, reference='A1', nom='n', description='d', semestre=1, active=True)
        self.ds = DS.objects.create(numero=1, date=date(2025, 1, 10), coefficients='[1,1]',
                                    question_parties='[2]', points_parties='[20]', ajustement=0)
        self.prof = creer_prof()
        self.eleves = {}
        for nom, notes in {'a': [5, 5], 'b': [4, 4], 'c': [4, 4], 'd': [2, 3]}.items():
            u = creer_eleve(nom, nom.upper(), 'Zoé')
            self.eleves[nom] = u
            for i, v in enumerate(notes, 1):
                Note.objects.create(etudiant=u.etudiant, numero=i, competence=self.comp, ds=self.ds, value=v)

    def _ds(self, user, eleve):
        return connecte(user).get(API + 'etudiants/%d/resultats/ds/' % eleve.pk).json()['ds'][0]

    def test_rang_et_moyenne_avec_ex_aequo(self):
        r = self._ds(self.eleves['b'], self.eleves['b'])
        self.assertEqual(r['note'], 16)
        self.assertEqual(r['classement'], {'rang': 2, 'effectif': 4, 'moyenne_classe': 15.5})
        self.assertEqual(self._ds(self.eleves['c'], self.eleves['c'])['classement']['rang'], 2)  # ex æquo
        self.assertEqual(self._ds(self.eleves['a'], self.eleves['a'])['classement']['rang'], 1)
        self.assertEqual(self._ds(self.eleves['d'], self.eleves['d'])['classement']['rang'], 4)

    def test_aucune_donnee_des_autres_eleves(self):
        brut = connecte(self.eleves['b']).get(API + 'etudiants/%d/resultats/ds/' % self.eleves['b'].pk).content.decode()
        for autre in ('"A"', '"C"', '"D"', 'last_name'):
            self.assertNotIn(autre, brut)
        r = connecte(self.eleves['b']).get(API + 'etudiants/%d/resultats/ds/' % self.eleves['a'].pk)
        self.assertEqual(r.status_code, 403)

    def test_pas_de_classement_pour_le_prof(self):
        self.assertNotIn('classement', self._ds(self.prof, self.eleves['b']))

    def test_ds_non_parametre_ne_plante_pas(self):
        self.ds.coefficients = None
        self.ds.save()
        self.assertIsNone(self._ds(self.eleves['b'], self.eleves['b'])['classement'])


class ConnexionParEmailTests(TestCase):
    def test_email_ou_identifiant(self):
        u = creer_eleve('ancien')
        u.email = 'lea@ex.fr'
        u.save()
        for ident in ('lea@ex.fr', 'LEA@EX.FR', 'ancien'):
            self.assertEqual(APIClient().post(API + 'auth/login/', {'username': ident, 'password': PWD}).status_code, 200)
        self.assertEqual(APIClient().post(API + 'auth/login/', {'username': 'lea@ex.fr', 'password': 'x'}).status_code, 400)

    def test_email_ambigu_refuse(self):
        for n in ('u1', 'u2'):
            u = creer_eleve(n)
            u.email = 'commun@ex.fr'
            u.save()
        self.assertEqual(APIClient().post(API + 'auth/login/', {'username': 'commun@ex.fr', 'password': PWD}).status_code, 400)


class ImportTests(TestCase):
    ENTETE = 'Id;Nom;Prénom;Mail;Groupe;Classe;IdGroupe\n'
    BON = ENTETE + ('101;dupont;lea;lea@ex.fr;A;PTSI;G-1\n102;martin;tom;tom@ex.fr;A;PTSI;G-1\n'
                    '103;durand;zoe;zoe@ex.fr;A;PTSI;G-1\n104;petit;max;max@ex.fr;B;PT;G-2\n')

    def setUp(self):
        self.prof = creer_prof()
        self.c = connecte(self.prof)

    def _post(self, texte, encodage='utf-8', **extra):
        f = SimpleUploadedFile('eleves.csv', texte.encode(encodage))
        return self.c.post(API + 'admin-tools/import-eleves/', {'file': f, **extra}, format='multipart')

    def test_import_complet(self):
        r = self._post(self.BON, date_effet='2025-09-15')
        self.assertEqual(r.status_code, 201, r.content)
        rapport = r.json()
        self.assertEqual(rapport['resume'], {'crees': 4, 'mis_a_jour': 0, 'inchanges': 0, 'erreurs': 0,
                                             'groupes_crees': 2, 'groupes_renommes': 0})
        from django_education.models import Etudiant, Groupe
        etu = Etudiant.objects.get(id_externe='101')
        self.assertEqual((etu.user.username, etu.user.last_name, etu.user.first_name, etu.annee),
                         ('lea@ex.fr', 'DUPONT', 'Lea', 'PTSI'))
        g = Groupe.objects.get(id_groupe='G-1')
        self.assertEqual((g.lettre, g.date, g.etudiants.count()), ('A', date(2025, 9, 15), 3))
        mdp = [i for i in rapport['identifiants'] if i['email'] == 'lea@ex.fr'][0]['mot_de_passe']
        self.assertEqual(APIClient().post(API + 'auth/login/', {'username': 'lea@ex.fr', 'password': mdp}).status_code, 200)

    def test_apercu_n_enregistre_rien(self):
        r = self._post(self.BON, apercu='1')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['apercu'])
        self.assertEqual(r.json()['resume']['crees'], 4)
        self.assertEqual(r.json()['identifiants'], [])  # aucun mot de passe en aperçu
        from django_education.models import Etudiant, Groupe
        self.assertEqual((Etudiant.objects.count(), Groupe.objects.count()), (0, 0))

    def test_reimport_idempotent_et_mots_de_passe_intacts(self):
        self._post(self.BON)
        r = self._post(self.BON).json()
        self.assertEqual((r['resume']['inchanges'], r['resume']['crees']), (4, 0))
        self.assertEqual(r['identifiants'], [])

    def test_compte_existant_rapproche_par_email(self):
        u = creer_eleve('ancien', 'Vieux', 'Nom')
        u.email = 'lea@ex.fr'
        u.save()
        r = self._post(self.BON).json()
        self.assertEqual(r['resume']['crees'], 3)
        self.assertEqual(r['resume']['mis_a_jour'], 1)
        u.refresh_from_db()
        self.assertEqual((u.username, u.last_name, u.etudiant.id_externe), ('ancien', 'DUPONT', '101'))
        self.assertTrue(u.check_password(PWD))  # mot de passe inchangé

    def test_changement_de_groupe_conserve_l_historique(self):
        from django_education.models import Etudiant, groupe_actuel
        self._post(self.BON, date_effet='2025-09-01')
        self._post(self.ENTETE + '101;dupont;lea;lea@ex.fr;A;PTSI;G-9\n', date_effet='2025-11-03')
        etu = Etudiant.objects.get(id_externe='101')
        self.assertEqual(etu.groupes.count(), 2)
        self.assertEqual(groupe_actuel(etu).id_groupe, 'G-9')

    def test_lettre_qui_change(self):
        from django_education.models import Groupe
        self._post(self.BON)
        r = self._post(self.ENTETE + '101;dupont;lea;lea@ex.fr;C;PTSI;G-1\n').json()
        self.assertEqual(r['resume']['groupes_renommes'], 1)
        self.assertEqual(Groupe.objects.get(id_groupe='G-1').lettre, 'C')

    def test_lignes_invalides_n_arretent_pas_l_import(self):
        r = self._post(self.ENTETE + '1;a;b;pas-un-mail;A;PTSI;G\n2;c;d;ok@ex.fr;A;5E;G\n3;e;f;bon@ex.fr;A;PTSI;G\n').json()
        self.assertEqual((r['resume']['crees'], r['resume']['erreurs']), (1, 2))

    def test_conflit_id_et_email(self):
        self._post(self.BON)
        r = self._post(self.ENTETE + '101;x;y;tom@ex.fr;A;PTSI;G-1\n').json()
        self.assertEqual(r['lignes'][0]['action'], 'erreur')

    def test_colonne_manquante_et_encodage_excel(self):
        self.assertEqual(self._post('Id;Nom\n1;a\n').status_code, 400)
        r = self._post(self.ENTETE + '7;Éloïse;Zoé;eloise@ex.fr;A;PTSI;G\n', encodage='cp1252')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['resume']['crees'], 1)

    def test_reserve_aux_enseignants(self):
        f = SimpleUploadedFile('e.csv', self.BON.encode())
        self.assertEqual(connecte(creer_eleve('x')).post(API + 'admin-tools/import-eleves/', {'file': f}, format='multipart').status_code, 403)


class ComptesRendusTests(StockagePrive):
    def setUp(self):
        super().setUp()
        self.prof = creer_prof()
        self.a, self.b, self.c = creer_eleve('a'), creer_eleve('b'), creer_eleve('c')
        self.d = creer_eleve('d')
        self.g = creer_groupe('G-1', 'A', [self.a, self.b, self.c])
        creer_groupe('G-2', 'B', [self.d])
        self.ilot = creer_ilot()
        for u in (self.a, self.b, self.c):
            u.email = u.username + '@ex.fr'
            u.save()
        self.prof.email = 'prof@ex.fr'
        self.prof.save()

    def deposer(self, user=None, fichier=None, ilot=None):
        return connecte(user or self.a).post(API + 'comptes-rendus/', {'ilot': (ilot or self.ilot).id, 'fichier': fichier or pdf()},
                                             format='multipart')

    def depose(self):
        r = self.deposer()
        self.assertEqual(r.status_code, 201, r.content)
        return CompteRendu.objects.get(pk=r.json()['id'])

    def semaine_passee(self, cr):
        CompteRendu.objects.filter(pk=cr.pk).update(cree_le=lundi_courant() - timedelta(seconds=1))

    # ── dépôt ──
    def test_depot_par_le_groupe_actuel(self):
        cr = self.depose()
        self.assertEqual((cr.groupe_id, cr.depose_par_id, cr.taille), (self.g.id, self.a.pk, len(PDF)))
        self.assertTrue(Path(self._tmp, cr.fichier.name).exists())
        self.assertNotIn('cr.pdf', cr.fichier.name)  # renommé

    def test_ancien_groupe_ne_depose_pas(self):
        e = creer_eleve('e')
        creer_groupe('G-old', 'Z', [e], date(2024, 9, 1))
        nouveau = creer_groupe('G-new', 'Y', [e], date(2025, 9, 1))
        self.assertEqual(CompteRendu.objects.get(pk=self.deposer(e).json()['id']).groupe_id, nouveau.id)

    def test_un_seul_cr_par_groupe_et_ilot(self):
        self.depose()
        self.assertEqual(self.deposer(self.b).status_code, 409)
        self.assertEqual(self.deposer(self.b).json()['error']['code'], 'already_exists')

    def test_validation_du_fichier(self):
        self.assertEqual(self.deposer(fichier=pdf('cr.docx')).json()['error']['code'], 'invalid_file')
        self.assertEqual(self.deposer(fichier=pdf('cr.pdf', b'MZ pas un pdf')).json()['error']['code'], 'invalid_file')
        with override_settings(CR_MAX_BYTES=10):
            self.assertEqual(self.deposer(fichier=pdf()).json()['error']['code'], 'file_too_large')
        self.assertEqual(CompteRendu.objects.count(), 0)

    def test_sans_groupe_ou_prof(self):
        self.assertEqual(self.deposer(creer_eleve('seul')).json()['error']['code'], 'no_group')
        self.assertEqual(self.deposer(self.prof).status_code, 403)
        self.assertEqual(APIClient().post(API + 'comptes-rendus/').status_code, 401)

    # ── blocage de la semaine courante ──
    def test_semaine_courante_masquee_aux_autres_groupes(self):
        cr = self.depose()
        url = API + 'comptes-rendus/%d/fichier/' % cr.id
        liste = API + 'systemes/%d/comptes-rendus/' % self.ilot.systeme_id
        self.assertEqual(connecte(self.b).get(url).status_code, 200)             # même groupe
        self.assertEqual(connecte(self.prof).get(url).status_code, 200)          # enseignant
        self.assertEqual(connecte(self.d).get(url).status_code, 404)             # autre groupe : masqué
        self.assertEqual(connecte(self.d).get(API + 'comptes-rendus/%d/' % cr.id).status_code, 404)
        self.assertEqual(connecte(self.d).get(liste).json(), [])
        self.assertEqual(len(connecte(self.b).get(liste).json()), 1)
        self.assertEqual(APIClient().get(url).status_code, 401)                  # non connecté
        self.assertEqual(APIClient().get(liste).status_code, 401)

    def test_visible_des_la_semaine_suivante_sans_note_ni_commentaire(self):
        cr = self.depose()
        connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 12, 'commentaire': 'Bien'})
        self.semaine_passee(cr)
        c = connecte(self.d)
        self.assertEqual(c.get(API + 'comptes-rendus/%d/fichier/' % cr.id).status_code, 200)
        ligne = c.get(API + 'systemes/%d/comptes-rendus/' % self.ilot.systeme_id).json()[0]
        self.assertEqual(ligne['groupe']['lettre'], 'A')
        for interdit in ('note', 'commentaire', 'corrige_par'):
            self.assertNotIn(interdit, ligne)
        self.assertNotIn('membres', ligne['groupe'])
        self.assertFalse(ligne['mine'])

    def test_correction_ou_modification_ne_remasque_pas(self):
        cr = self.depose()
        self.semaine_passee(cr)
        CompteRendu.objects.filter(pk=cr.pk).update(modifie_le=timezone.now())  # modifié cette semaine
        self.assertEqual(connecte(self.d).get(API + 'comptes-rendus/%d/fichier/' % cr.id).status_code, 200)

    def test_contenu_du_fichier_et_en_tetes(self):
        cr = self.depose()
        r = connecte(self.a).get(API + 'comptes-rendus/%d/fichier/' % cr.id, HTTP_ACCEPT='text/html')
        self.assertEqual(b''.join(r.streaming_content), PDF)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertEqual(r['X-Frame-Options'], 'SAMEORIGIN')
        self.assertIn('no-store', r['Cache-Control'])

    def test_xaccel_redirect_pour_nginx(self):
        cr = self.depose()
        with override_settings(CR_XACCEL=True):
            r = connecte(self.a).get(API + 'comptes-rendus/%d/fichier/' % cr.id)
        self.assertEqual(r['X-Accel-Redirect'], '/protected-cr/' + cr.fichier.name)
        self.assertEqual(r.content, b'')
        with override_settings(CR_XACCEL=True):  # et le contrôle d'accès reste appliqué
            self.assertEqual(connecte(self.d).get(API + 'comptes-rendus/%d/fichier/' % cr.id).status_code, 404)

    # ── suppression / remplacement / verrouillage ──
    def test_suppression_par_le_groupe(self):
        cr = self.depose()
        chemin = Path(self._tmp, cr.fichier.name)
        self.assertEqual(connecte(self.b).delete(API + 'comptes-rendus/%d/' % cr.id).status_code, 204)
        self.assertFalse(chemin.exists())
        self.assertEqual(CompteRendu.objects.count(), 0)

    def test_autre_groupe_ne_peut_ni_supprimer_ni_remplacer(self):
        cr = self.depose()
        self.semaine_passee(cr)
        self.assertEqual(connecte(self.d).delete(API + 'comptes-rendus/%d/' % cr.id).status_code, 403)
        r = connecte(self.d).put(API + 'comptes-rendus/%d/' % cr.id, {'fichier': pdf()}, format='multipart')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(CompteRendu.objects.count(), 1)

    def test_remplacement_supprime_l_ancien_fichier(self):
        cr = self.depose()
        ancien = Path(self._tmp, cr.fichier.name)
        r = connecte(self.b).put(API + 'comptes-rendus/%d/' % cr.id, {'fichier': pdf('v2.pdf', PDF + b'%v2')}, format='multipart')
        self.assertEqual(r.status_code, 200, r.content)
        cr.refresh_from_db()
        self.assertFalse(ancien.exists())
        self.assertEqual(Path(self._tmp, cr.fichier.name).read_bytes(), PDF + b'%v2')
        self.assertEqual((cr.nom_original, cr.depose_par_id), ('v2.pdf', self.b.pk))
        self.assertEqual(connecte(self.prof).put(API + 'comptes-rendus/%d/' % cr.id, {'fichier': pdf()}, format='multipart').status_code, 403)

    def test_correction_verrouille_et_le_prof_deverrouille(self):
        cr = self.depose()
        p = connecte(self.prof)
        r = p.patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 15.5, 'commentaire': 'Bon travail'})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['verrouille'])
        self.assertEqual((r.json()['note'], r.json()['corrige_par']), (15.5, self.prof.username))
        el = connecte(self.a)
        self.assertEqual(el.delete(API + 'comptes-rendus/%d/' % cr.id).json()['error']['code'], 'locked')
        self.assertEqual(el.put(API + 'comptes-rendus/%d/' % cr.id, {'fichier': pdf()}, format='multipart').json()['error']['code'], 'locked')
        self.assertFalse(connecte(self.b).get(API + 'comptes-rendus/%d/' % cr.id).json()['peut_modifier'])
        self.assertEqual(el.post(API + 'comptes-rendus/%d/verrou/' % cr.id, {'verrouille': False}).status_code, 403)
        self.assertFalse(p.post(API + 'comptes-rendus/%d/verrou/' % cr.id, {'verrouille': False}).json()['verrouille'])
        self.assertEqual(el.put(API + 'comptes-rendus/%d/' % cr.id, {'fichier': pdf()}, format='multipart').status_code, 200)

    def test_le_prof_peut_supprimer_un_cr_verrouille(self):
        cr = self.depose()
        connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 10})
        self.assertEqual(connecte(self.prof).delete(API + 'comptes-rendus/%d/' % cr.id).status_code, 204)

    # ── correction ──
    def test_correction_envoie_un_mail_par_membre(self):
        cr = self.depose()
        r = connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 14, 'commentaire': 'ok'})
        self.assertEqual(r.json()['mails_envoyes'], 3)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['a@ex.fr', 'b@ex.fr', 'c@ex.fr'])
        self.assertNotIn('14', mail.outbox[0].body)  # la note n'est pas dans le mail
        self.assertIn('https://exemple.fr/comptes-rendus', mail.outbox[0].body)

    def test_correction_sans_notification_ni_changement(self):
        cr = self.depose()
        p = connecte(self.prof)
        self.assertEqual(p.patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 14, 'notifier': False}).json()['mails_envoyes'], 0)
        self.assertEqual(p.patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 14}).json()['mails_envoyes'], 0)  # inchangé
        self.assertEqual(len(mail.outbox), 0)

    def test_note_invalide_ou_non_prof(self):
        cr = self.depose()
        self.assertEqual(connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 21}).status_code, 400)
        self.assertEqual(connecte(self.a).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 20}).status_code, 403)

    def test_panne_smtp_n_empeche_pas_la_correction(self):
        cr = self.depose()
        with mock.patch('api.services.notifications.mail.get_connection', side_effect=OSError('SMTP down')):
            r = connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 9})
        self.assertEqual((r.status_code, r.json()['mails_envoyes'], r.json()['note']), (200, 0, 9.0))

    def test_note_visible_du_groupe_seulement(self):
        cr = self.depose()
        connecte(self.prof).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 11})
        self.assertEqual(connecte(self.c).get(API + 'comptes-rendus/%d/' % cr.id).json()['note'], 11.0)
        self.semaine_passee(cr)
        self.assertNotIn('note', connecte(self.d).get(API + 'comptes-rendus/%d/' % cr.id).json())

    def test_file_de_correction_des_profs(self):
        cr = self.depose()
        p = connecte(self.prof)
        self.assertEqual(len(p.get(API + 'comptes-rendus/?corrige=0').json()), 1)
        self.assertEqual(p.get(API + 'comptes-rendus/?corrige=1').json(), [])
        self.assertEqual(p.get(API + 'comptes-rendus/%d/' % cr.id).json()['groupe']['membres'].__len__(), 3)
        self.assertEqual(connecte(self.a).get(API + 'comptes-rendus/').status_code, 403)

    def test_espace_eleve(self):
        self.depose()
        d = connecte(self.b).get(API + 'comptes-rendus/mes/').json()
        self.assertEqual((d['groupe']['lettre'], len(d['groupe']['membres']), len(d['comptes_rendus'])), ('A', 3, 1))
        self.assertTrue(d['ilots'][0]['deja_depose'])
        self.assertFalse(connecte(self.d).get(API + 'comptes-rendus/mes/').json()['ilots'][0]['deja_depose'])
        self.assertEqual(connecte(self.prof).get(API + 'comptes-rendus/mes/').status_code, 403)


class RecapHebdoTests(StockagePrive):
    def setUp(self):
        super().setUp()
        self.p1, self.p2 = creer_prof('p1'), creer_prof('p2')
        for p in (self.p1, self.p2):
            p.email = p.username + '@ex.fr'
            p.save()
        self.a = creer_eleve('a')
        self.g = creer_groupe('G-1', 'A', [self.a])
        self.ilot = creer_ilot()

    def depose(self):
        r = connecte(self.a).post(API + 'comptes-rendus/', {'ilot': self.ilot.id, 'fichier': pdf()}, format='multipart')
        return CompteRendu.objects.get(pk=r.json()['id'])

    def test_envoi_aux_profs_puis_rien_de_nouveau(self):
        self.depose()
        call_command('envoyer_recap_cr', stdout=StringIO())
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['p1@ex.fr', 'p2@ex.fr'])
        self.assertIn('Groupe A', mail.outbox[0].body)
        self.assertIn('[Nouveau]', mail.outbox[0].body)
        self.assertEqual(RecapCR.objects.count(), 1)
        mail.outbox.clear()
        call_command('envoyer_recap_cr', stdout=StringIO())
        self.assertEqual(mail.outbox, [])  # rien de neuf

    def test_modification_signalee_mais_pas_la_simple_correction(self):
        cr = self.depose()
        call_command('envoyer_recap_cr', stdout=StringIO())
        mail.outbox.clear()
        connecte(self.p1).patch(API + 'comptes-rendus/%d/correction/' % cr.id, {'note': 12, 'notifier': False})
        call_command('envoyer_recap_cr', stdout=StringIO())
        self.assertEqual(mail.outbox, [])                                        # corrigé : non signalé
        CompteRendu.objects.filter(pk=cr.pk).update(modifie_le=timezone.now() + timedelta(seconds=5))
        call_command('envoyer_recap_cr', stdout=StringIO())
        self.assertIn('[Modifié]', mail.outbox[0].body)

    def test_rien_a_signaler(self):
        out = StringIO()
        call_command('envoyer_recap_cr', stdout=out)
        self.assertEqual(mail.outbox, [])
        self.assertIn('rien envoyé', out.getvalue())

    def test_dry_run(self):
        self.depose()
        out = StringIO()
        call_command('envoyer_recap_cr', '--dry-run', stdout=out)
        self.assertEqual((mail.outbox, RecapCR.objects.count()), ([], 0))
        self.assertIn('Groupe A', out.getvalue())

    def test_rattrapage_apres_echec_smtp(self):
        self.depose()
        with mock.patch('api.services.notifications.mail.get_connection', side_effect=OSError('SMTP down')):
            with self.assertRaises(CommandError):
                call_command('envoyer_recap_cr', stdout=StringIO())
        self.assertEqual(RecapCR.objects.count(), 0)          # échec non enregistré…
        call_command('envoyer_recap_cr', stdout=StringIO())   # …donc rattrapé à l'exécution suivante
        self.assertEqual(len(mail.outbox), 2)
