# -*- coding:utf-8 -*-

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ObjectDoesNotExist
import datetime
from django.urls import reverse
from django.core.validators import MaxValueValidator, MinValueValidator
import unicodedata
from math import ceil

def remove_accents(input_str):
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return u"".join([c for c in nfkd_form if not unicodedata.combining(c)])

github_raw='https://raw.githubusercontent.com/Costadoat/'
github='https://github.com/Costadoat/'


def current_year():
    return datetime.date.today().year

def max_value_current_year(value):
    return MaxValueValidator(current_year())(value)

def annee_scolaire(date):
    if 1 <= date.month <= 8:
        return str(date.year-1)+'-'+str(date.year)
    else:
        return str(date.year)+'-'+str(date.year+1)

class reglage_date(models.Model):
    nom = models.CharField(max_length=100)
    jour = models.DateField()
    def __str__(self):
        return self.nom+' : '+str(self.jour)


class sequence(models.Model):
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)

    def __str__(self):
        return "%02d" % self.numero+' '+self.nom

    def str_numero(self):
        return "%02d" % self.numero

    class Meta:
        ordering = ['numero']

    def get_absolute_url(self):
        return '/si/%i/' % self.numero

class sequence_info(models.Model):
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)

    def __str__(self):
        return str(self.numero)+' '+self.nom

    def str_numero(self):
        return "%02d" % self.numero

    class Meta:
        ordering = ['numero']


class filiere_prepa(models.Model):
    sigle=models.CharField(max_length=30)
    nom = models.CharField(max_length=100)

    def __str__(self):
        return str(self.sigle)

    class Meta:
            ordering = ['id']


class ecole(models.Model):
    sigle=models.CharField(max_length=30)
    nom = models.CharField(max_length=100)


class concours(models.Model):
    filiere = models.ForeignKey('filiere_prepa', on_delete=models.CASCADE)
    nom = models.CharField(max_length=100)

    def __str__(self):
        return self.nom+' ('+str(self.filiere)+')'

    class Meta:
            ordering = ['nom']

class systeme(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    image = models.FileField(upload_to='systemes/')
    sysml = models.BooleanField(default=False)
    def __str__(self):
        return self.nom

    def files_type(self):
        return [fichier.id for fichier in fichier_systeme.objects.filter(systeme=self)]

    def uses(self):
        liste_ressources=ressource.objects.filter(systeme=self)
        return len(liste_ressources)

    def url(self):
        return remove_accents(github + 'Sciences-Ingenieur/tree/main/Systemes/' + self.nom + '/')

    class Meta:
            ordering = ['nom']

    def get_absolute_url(self):
        return '/systeme/%i/' % self.id


class grandeur(models.Model):
    nom = models.CharField(max_length=100)
    unite = models.CharField(max_length=100)

    def __str__(self):
        return self.nom


class parametre(models.Model):
    grandeur = models.ForeignKey('grandeur', on_delete=models.CASCADE)
    valeur = models.FloatField()
    systeme = models.ForeignKey('systeme', on_delete=models.CASCADE)

    def __str__(self):
        return str(self.systeme)+' ('+str(self.grandeur)+')'


class type_de_fichier(models.Model):
    nom = models.CharField(max_length=100)
    icone = models.CharField(max_length=100)
    extension = models.CharField(max_length=100)
    nom_latex = models.CharField(max_length=100)

    def __str__(self):
        return self.nom

class type_image_systeme(models.Model):
    nom = models.CharField(max_length=100)
    extension = models.CharField(max_length=100)
    nom_latex = models.CharField(max_length=100)

    def __str__(self):
        return self.nom

class fichier_systeme(models.Model):
    type_de_fichier = models.ForeignKey('type_de_fichier', on_delete=models.CASCADE)
    nom = models.CharField(max_length=100)
    nom_fichier = models.CharField(max_length=100)
    systeme = models.ForeignKey('systeme', on_delete=models.CASCADE)
    def __str__(self):
        return str(self.type_de_fichier)+': '+str(self.nom)
    def url_fichier(self):
        return remove_accents(github_raw + 'Sciences-Ingenieur/master/Systemes/' + self.systeme.nom + '/' + \
                  self.nom_fichier + '.' + self.type_de_fichier.extension)

class image_systeme(models.Model):
    type_image_systeme = models.ForeignKey('type_image_systeme', on_delete=models.CASCADE)
    nom = models.CharField(max_length=100)
    nom_image = models.CharField(max_length=100)
    systeme = models.ForeignKey('systeme', on_delete=models.CASCADE)
    def __str__(self):
        return str(self.type_image_systeme)+': '+str(self.nom)
    def url_image(self):
        return remove_accents(github_raw + 'Sciences-Ingenieur/master/Systemes/' + self.systeme.nom + '/' + \
                  self.nom_image + '.' + self.type_image_systeme.extension)


class sujet(models.Model):
    concours = models.ForeignKey('concours', on_delete=models.CASCADE)
    annee = models.IntegerField(('year'), validators=[MinValueValidator(1984), max_value_current_year])
    systeme = models.OneToOneField(systeme, on_delete=models.PROTECT, null=True, blank=True)
    SUJET_PT = [('SiA', 'SiA'),('SiB', 'SiB'),('SiC', 'SiC')]
    sujet_pt = models.CharField(max_length=3,choices=SUJET_PT,default='',null=True, blank=True)

    def __str__(self):
        return str(self.systeme)+' ('+str(self.concours)+' '+str(self.annee)+')'

    class Meta:
            ordering = ['systeme__nom']


class famille_competence(models.Model):
    reference = models.CharField(max_length=30)
    nom = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)

    def __str__(self):
        return str(self.reference)+' '+self.nom

    def image(self):
        return self.nom.lower().replace('é','e')+'.jp2'

class competence(models.Model):
    famille=models.ForeignKey(famille_competence, on_delete=models.CASCADE)
    parent = models.ManyToManyField('self')
    reference = models.CharField(max_length=30)
    nom = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)
    semestre = models.IntegerField()
    active = models.BooleanField()

    def __str__(self):
        return str(self.reference)+' '+self.nom

    class Meta:
        ordering = ['id']

    def get_absolute_url(self):
        return '/competence/%i/%i' % (self.famille.id,self.id)

#class competence_info(models.Model):
#    reference = models.CharField(max_length=30)
#    description = models.CharField(max_length=1000)
#    active = models.BooleanField()

#    def __str__(self):
#        return str(self.reference)+' '+self.nom

#    class Meta:
#        ordering = ['id']


class ressource(models.Model):
    competence = models.ManyToManyField(competence)
    sequence = models.ForeignKey(sequence, on_delete=models.CASCADE)
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    systeme = models.ManyToManyField('systeme', blank=True)

    def str_numero(self):
        return "%02d" % self.numero

    #: (nom de la sous-classe, code court affiché)
    TYPES = (('cours', 'C'), ('td', 'TD'), ('tp', 'TP'), ('khole', 'KH'))

    def type_de_ressource(self):
        """Retourne (nom_sous_classe, code). Ex : ('td', 'TD')."""
        nom_classe = type(self).__name__
        for name, code in self.TYPES:
            if nom_classe == name:
                return name, code
        for name, code in self.TYPES:
            try:
                if getattr(self, name, None) is not None:
                    return name, code
            except ObjectDoesNotExist:
                continue
        return 'ressource', '?'

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+self.type_de_ressource()[1]+str("%02d" % self.numero)+' '+self.nom

    def ilot(self):
        # Les ilots sont portés par le modèle `ilot` ; une ressource n'en a pas.
        return 0

    def url_pdf(self):
        return url(self,"si","pdf",self.type_de_ressource()[1],self.ilot())

    def url_prive(self):
        return url(self,"si","prive",self.type_de_ressource()[1],self.ilot())

    def url_git(self):
        return url(self,"si","git",self.type_de_ressource()[1],self.ilot())

    class Meta:
        ordering = ['sequence', 'numero']

    def exist_video(self):
        return video.objects.filter(ressource=self)

    def exist_fiche(self):
        return fiche_synthese.objects.filter(ressource=self).first()

def url(self,matiere,lien,type,ilot):
    if matiere=='si':
        if ilot==0:
            dossier_raw = github_raw + 'Sciences-Ingenieur/master/' + str("S%02d" % self.sequence.numero) + ' ' + \
              self.sequence.nom + '/' + type + ("%02d" % self.numero) \
              + " " + self.nom + "/"
            dossier = github + 'Sciences-Ingenieur/tree/main/' + str("S%02d" % self.sequence.numero) + ' ' + \
              self.sequence.nom + '/' + type + ("%02d" % self.numero) \
              + " " + self.nom + "/"
            if lien == 'git':
               return dossier
            elif lien == 'pdf':
                return dossier_raw + str("%02d" % self.sequence.numero) + '-' + type + ("%02d" % self.numero) + ".pdf"
            elif lien == 'prive':
                return dossier_raw + str("%02d" % self.sequence.numero) + '-' + type + ("%02d" % self.numero) + "_prive.pdf"
        else:
            dossier_raw = github_raw + 'Sciences-Ingenieur/master/' + str("S%02d" % self.tp.sequence.numero) + ' ' + \
              self.tp.sequence.nom + '/' + type + ("%02d" % self.tp.numero) \
              + " " + self.tp.nom + "/Ilot_" + ("%02d" % self.numero) + " " + self.systeme.nom + "/"
            dossier = github + 'Sciences-Ingenieur/tree/main/' + str("S%02d" % self.tp.sequence.numero) + ' ' + \
              self.tp.sequence.nom + '/' + type + ("%02d" % self.tp.numero) \
              + " " + self.tp.nom + "/Ilot_" + ("%02d" % self.numero) + " " + self.systeme.nom + "/"
            if lien == 'git':
               return dossier
            elif lien == 'pdf':
                return dossier_raw + str("%02d" % self.tp.sequence.numero) + '-' + type + ("%02d" % self.tp.numero) + '-I' + ("%02d" % self.numero) + ".pdf"
            elif lien == 'prive':
                return dossier_raw + str("%02d" % self.tp.sequence.numero) + '-' + type + ("%02d" % self.tp.numero) + '-I' + ("%02d" % self.numero) + "_prive.pdf"
    else:
        if type == 'C':
            nom_type = 'Cours'
        else:
            nom_type = type
        dossier_raw = github_raw + 'Informatique/master/' + nom_type + '/' + type + ("%02d" % self.numero) \
          + " " + self.nom + "/"
        dossier = github + 'Informatique/tree/master/' + nom_type + '/' + type + ("%02d" % self.numero) \
          + " " + self.nom + "/"
        if lien == 'git':
            return dossier
        elif lien == 'pdf':
            return dossier_raw + 'I-' + type + ("%02d" % self.numero) + ".pdf"
        elif lien == 'prive':
            return dossier_raw + 'I-' + type + ("%02d" % self.numero) + "_prive.pdf"
        elif lien == 'python':
            return dossier + 'Code/I-' + type + ("%02d" % self.numero) + ".py"

class cours(ressource):

    def __str__(self):
        return str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"si","pdf","C",0)

    def url_prive(self):
        return url(self,"si","prive","C",0)

    def url_git(self):
        return url(self,"si","git","C",0)



class td(ressource):

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def reference(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"si","pdf","TD",0)

    def url_prive(self):
        return url(self,"si","prive","TD",0)

    def url_git(self):
        return url(self,"si","git","TD",0)


class tp(ressource):

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def reference(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)

    def str_numero(self):
        return str("%02d" % self.numero)

    def ilots(self):
        ilots=ilot.objects.filter(tp=self)
        return ilots

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"si","pdf","TP",0)

    def url_prive(self):
        return url(self,"si","prive","TP",0)

    def url_git(self):
        return url(self,"si","git","TP",0)

class ilot(models.Model):
    tp = models.ForeignKey(tp, on_delete=models.CASCADE)
    numero = models.IntegerField()
    systeme = models.ForeignKey(systeme, on_delete=models.CASCADE)

    def __str__(self):
            return 'S'+str("%02d" % self.tp.sequence.numero)+'-TP'\
            +str("%02d" % self.tp.numero)+'-I'+str("%02d" % self.numero)\
            +' ('+str(self.systeme.nom)+')'

    def nom_tp(self):
            return 'S'+str("%02d" % self.tp.sequence.numero)+'-TP'\
            +str("%02d" % self.tp.numero)+' '+self.tp.nom+' Ilot '+str("%02d" % self.numero)

    def nom_court(self):
        return str("%02d" % self.numero)+' '+self.systeme.nom

    def nom(self):
        return str("%02d" % self.numero)+' '+self.systeme.nom

    class Meta:
        ordering = ['tp', 'numero']

    def url_pdf(self):
        return url(self,"si","pdf","TP",self.numero)

    def url_prive(self):
        return url(self,"si","prive","TP",self.numero)

    def url_git(self):
        return url(self,"si","git","TP",self.numero)

class khole(ressource):

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"si","pdf","KH",0)

    def url_prive(self):
        return url(self,"si","prive","KH",0)

    def url_git(self):
        return url(self,"si","git","KH",0)

class video(models.Model):
    competence = models.ManyToManyField(competence)
    ressource = models.ForeignKey(ressource, on_delete=models.CASCADE)
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    nom_fichier = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)
    systeme = models.ManyToManyField('systeme', blank=True)

    def __str__(self):
        return str("S%02d" % self.ressource.sequence.numero)+'-'+self.ressource.type_de_ressource()[1]+str("%02d" % self.ressource.numero)+' '+str("%02d" % self.numero)+' '+self.nom

    class Meta:
        ordering = ['ressource__sequence', 'ressource__numero', 'numero']

    def url(self):
        dossier = github_raw + 'Sciences-Ingenieur/master/' + str("S%02d" % self.ressource.sequence.numero) + ' ' + \
              self.ressource.sequence.nom +'/'+self.ressource.type_de_ressource()[1]+str("%02d" % self.ressource.numero)+' '+self.ressource.nom+ \
             '/Videos/'
        return dossier+self.nom_fichier+'?raw=true'

class videoyoutube(models.Model):
    competence = models.ManyToManyField(competence)
    sequence = models.ForeignKey(sequence, on_delete=models.CASCADE)
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    systeme = models.ManyToManyField('systeme', blank=True)
    url = models.CharField(max_length=100)

    def __str__(self):
        return str("S%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    class Meta:
        ordering = ['sequence', 'numero']

class application(models.Model):
    sequence = models.ForeignKey(sequence, on_delete=models.CASCADE)
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)

    def str_numero(self):
        return "%02d" % self.numero

    def __str__(self):
        return str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    class Meta:
            ordering = ['sequence', 'numero']

class ressource_info(models.Model):
    sequence = models.ForeignKey(sequence_info, on_delete=models.CASCADE)
    numero = models.IntegerField()
    nom = models.CharField(max_length=100)
    description = models.CharField(max_length=1000)
    basthon = models.CharField(max_length=1000,blank=True)

    def str_numero(self):
        return "%02d" % self.numero

    def type_de_ressource(self):
        for name in ['cours_info','td_info','tp_info']:
            try:
                attr = getattr(self, name)
                if isinstance(attr, self.__class__):
                    if name=='cours_info':
                        return name,'C'
                    elif name=='td_info':
                        return name,'TD'
                    else:
                        return name,'TP'
            except:
                pass
    def url_pdf(self):
        return url(self,"info","pdf",self.type_de_ressource()[1],0)

    def url_prive(self):
        return url(self,"info","prive",self.type_de_ressource()[1],0)

    def url_git(self):
        return url(self,"info","git",self.type_de_ressource()[1],0)


class cours_info(ressource_info):

    def __str__(self):
        return str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"info","pdf","C",0)

    def url_prive(self):
        return url(self,"info","prive","C",0)

    def url_git(self):
        return url(self,"info","git","C",0)

    def url_python(self):
        return url(self,"info","python","C",0)

class td_info(ressource_info):

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"info","pdf","TD",0)

    def url_prive(self):
        return url(self,"info","prive","TD",0)

    def url_git(self):
        return url(self,"info","git","TD",0)

    def url_python(self):
        return url(self,"info","python","TD",0)


class tp_info(ressource_info):

    def __str__(self):
        return 'S'+str("%02d" % self.sequence.numero)+'-'+str("%02d" % self.numero)+' '+self.nom

    def str_numero(self):
        return str("%02d" % self.numero)

    class Meta:
        ordering = ['sequence', 'numero']

    def url_pdf(self):
        return url(self,"info","pdf","TP",0)

    def url_prive(self):
        return url(self,"info","prive","TP",0)

    def url_git(self):
        return url(self,"info","git","TP",0)

    def url_python(self):
        return url(self,"info","python","TP",0)


class matiere(models.Model):
    nom=models.CharField(max_length=100)

    def __str__(self):
        return self.nom

    class Meta:
        ordering = ['id']


class langue_vivante(matiere):
    langue=models.CharField(max_length=100)

    def __str__(self):
        return self.langue

    class Meta:
        ordering = ['id']


class Utilisateur(AbstractUser):
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)

    def __str__(self):
        return self.last_name+' '+self.first_name+' ('+self.username+')'

    def name_short(self):
        return self.last_name+' '+self.first_name

class Etudiant(models.Model):
    user = models.OneToOneField(Utilisateur, on_delete=models.CASCADE, primary_key=True)
    promotion = models.IntegerField(blank=True)
    ANNEE = [
        ('PTSI', 'PTSI'),
        ('PT', 'PT')
    ]
    annee = models.CharField(
        max_length=4,
        choices=ANNEE,
        default='PTSI',
    )
    lv1 = models.ForeignKey('langue_vivante', on_delete=models.PROTECT)
    #: Identifiant de l'élève dans l'outil de gestion (colonne « Id » du CSV d'import)
    id_externe = models.CharField(max_length=50, null=True, blank=True, unique=True)

    def __str__(self):
        return self.user.last_name+' '+self.user.first_name

class AutoEvaluation(models.Model):
    etudiant = models.ForeignKey('Etudiant', on_delete=models.CASCADE)
    competence = models.ForeignKey('competence', on_delete=models.CASCADE)
    note=models.FloatField(blank=True,validators = [MinValueValidator(0.0),MaxValueValidator(5.0)])

    def __str__(self):
        return self.etudiant.user.last_name+' '+self.etudiant.user.first_name+' '+str(self.competence.reference)

class Professeur(models.Model):
    user = models.OneToOneField(Utilisateur, on_delete=models.CASCADE, primary_key=True)
    ANNEE = [
        ('PTSI', 'PTSI'),
        ('PTSI/PT', 'PTSI/PT'),
        ('PT', 'PT')
    ]
    annee = models.CharField(
        max_length=7,
        choices=ANNEE,
        default='PTSI',
    )
    matiere = models.ForeignKey('matiere', on_delete=models.PROTECT)

    def __str__(self):
        return self.user.last_name+' '+self.user.first_name


def url_ds(self, lien):
    dossier_raw = github_raw + 'Sciences-Ingenieur/master/DS/' + annee_scolaire(self.date) +'/'+ self.type_de_ds + ("%02d" % self.numero) + "/"
    dossier = github + 'Sciences-Ingenieur/tree/main/DS/' + annee_scolaire(self.date) +'/'+ self.type_de_ds + ("%02d" % self.numero) + "/"
    if lien == 'git':
       return dossier
    elif lien == 'pdf':
        return dossier_raw + self.type_de_ds + str("%02d" % self.numero) + ".pdf"
    elif lien == 'prive':
        return dossier_raw + self.type_de_ds + str("%02d" % self.numero) + "_prive.pdf"

class DS(models.Model):
    TYPE_DE_DS = [
        ('DS', 'DS'),
        ('DM', 'DM'),
        ('DC', 'DC'),
        ('CB', 'CB')
    ]
    type_de_ds=models.CharField(
        max_length=5,
        choices=TYPE_DE_DS,
        default='DS',
    )
    numero = models.IntegerField()
    date = models.DateField()
    sujet_support=models.ManyToManyField(sujet, blank=True)
    nb_questions=models.IntegerField(null=True, blank=True)
    nb_parties=models.IntegerField(null=True, blank=True)
    coefficients=models.CharField(max_length=1000, null=True, blank=True)
    ajustement=models.FloatField(null=True, blank=True)
    question_parties=models.CharField(max_length=100, null=True, blank=True)
    points_parties=models.CharField(max_length=100, null=True, blank=True)
    moyenne=models.FloatField(null=True, blank=True)
    ecart_type=models.FloatField(null=True, blank=True)

    def annee(self):
        return annee_scolaire(self.date)

    def support(self):
        if len(self.sujet_support.all())>0:
            return self.sujet_support.all()[0]
        else:
            return ''

    def __str__(self):
        if len(self.sujet_support.all())>0:
            support=' ('+str(self.sujet_support.all()[0])+')'
        else:
            support=''
        return str(self.date)+' '+str(self.type_de_ds)+str(self.numero)+support

    class Meta:
        ordering = ['-date']

    def url_ds_pdf(self):
        return url_ds(self,"pdf")

    def url_ds_prive(self):
        return url_ds(self,"prive")

    def url_ds_git(self):
        return url_ds(self,"git")

    def coefficients_liste(self):
        return [float(x) for x in self.coefficients[1:-1].split(',')]

    def question_parties_liste(self):
        return [int(x) for x in self.question_parties[1:-1].split(',')]

    def points_parties_liste(self):
        return [float(x) for x in self.points_parties[1:-1].split(',')]

    def parties_liste(self):
        parties=[]
        question_parties=self.question_parties_liste()
        points_parties=self.points_parties_liste()
        for i in range(len(question_parties)):
            parties.append([i+1,question_parties[i],points_parties[i]])
        return parties

    def calcul_note(self,coefficients,notes,ajustement,question_parties,points_parties):
        p,l_q=0,0
        note=0
        for (i,n) in enumerate(notes):
            if n=='X':
                n=0
            if i==sum(question_parties[0:p+1]):
                p+=1
                l_q=i
            note+=(points_parties[p]/(5.*sum(coefficients[l_q:question_parties[p]+l_q]))*n*coefficients[i])
        return ceil(10*(note+(20-note)*ajustement/10.))/10
        
    def notes_eleve_liste(self,etudiant):
        notes_ds=Note.objects.filter(etudiant=etudiant,ds=self).values('value').order_by('id')
        note=[]
        for notes in notes_ds:
            if notes['value']==None or float(notes['value'])==9.0:
                note.append('X')
            else:
                note.append(float(notes['value']))
        return(note)


    def note_eleve(self,etudiant):
        notes_ds=Note.objects.filter(etudiant=etudiant,ds=self).values('value').order_by('id')
        note=[]
        taux=0
        for notes in notes_ds:
            if notes['value']==None or float(notes['value'])==9.0:
                note.append('X')
            else:
                note.append(float(notes['value']))
                taux+=1
        taux='{:2.1f}%'.format(100*taux/len(notes_ds)) if len(notes_ds) else '0.0%'
        return(self.calcul_note(self.coefficients_liste(),note,self.ajustement,self.question_parties_liste(),self.points_parties_liste()),taux)

    def notes_classe_liste(self):
        etudiants=Note.objects.filter(ds=self).values('etudiant').order_by('etudiant').distinct()
        liste_notes=[]
        for etudiant in etudiants:
            liste_notes.append(self.note_eleve(etudiant['etudiant']))
        return(sorted(liste_notes, reverse = True))

    def classement_eleve(self,etudiant):
        classement=str(self.notes_classe_liste().index(self.note_eleve(etudiant))+1)+'/'+str(len(self.notes_classe_liste()))
        return classement

class Note(models.Model):
    etudiant = models.ForeignKey('Etudiant', on_delete=models.CASCADE)
    numero=models.IntegerField()
    competence = models.ForeignKey('competence', on_delete=models.CASCADE)
    ds = models.ForeignKey('DS', on_delete=models.CASCADE)
    value = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)

#    class Meta:
#        ordering = ['id']

    def __str__(self):
        return str(self.ds.date)+' '+self.etudiant.user.last_name.capitalize()+' '\
                +self.etudiant.user.first_name.capitalize()+' '+str(self.numero)


class fiche_synthese(models.Model):
    ressource = models.ForeignKey(ressource, on_delete=models.CASCADE)

    def __str__(self):
        return "%02d" % self.ressource.sequence.numero+' '+self.ressource.sequence.nom+' - '+\
    "%02d" % self.ressource.numero+' '+self.ressource.nom

    def reference(self):
        return "S%02d" % self.ressource.sequence.numero+'-'+self.ressource.type_de_ressource()[1]+\
    "%02d" % self.ressource.numero

    def nom_court(self):
        return "S%02d" % self.ressource.sequence.numero+'-'+self.ressource.type_de_ressource()[1]+\
    "%02d" % self.ressource.numero+' '+self.ressource.nom

class item_synthese(models.Model):
    fiche_synthese = models.ForeignKey(fiche_synthese, on_delete=models.CASCADE)
    numero = models.IntegerField()
    question = models.CharField(max_length=1000)
    image = models.ImageField(upload_to='uploads/images_ressources/', blank = True)
    #, height_field=None, width_field=None, max_length=100, **options)
    COLOR = [
        ('text-white bg-primary','Primary'),
        ('text-white bg-secondary','Secondary'),
        ('text-white bg-success','Success'),
        ('text-white bg-danger','Danger'),
        ('text-white bg-warning','Warning'),
        ('bg-light','Light'),
        ('text-white bg-dark','Dark'),
        ]
    couleur = models.CharField(
        max_length=100,
        choices=COLOR,
        default='Light',
    )
    reponse = models.CharField(max_length=1000)

    class Meta:
        ordering = ['fiche_synthese', 'numero']

    def __str__(self):
        return "%02d" % self.fiche_synthese.ressource.sequence.numero+' '+self.fiche_synthese.ressource.sequence.nom\
                    +" - %02d" % self.fiche_synthese.ressource.numero+' '\
               +self.fiche_synthese.ressource.nom\
               +' '+ "%02d" % self.numero

    def reference(self):
        return "%02d" % self.fiche_synthese.ressource.sequence.numero+'_'+"%02d" % self.fiche_synthese.ressource.numero+'_'+ "%02d" % self.numero

    def short_name(self):
        return "S%02d" % self.fiche_synthese.ressource.sequence.numero+'-'+self.fiche_synthese.ressource.type_de_ressource()[1]+"%02d" % self.fiche_synthese.ressource.numero+' '+ "%02d" % self.numero

class reponse_item_synthese(models.Model):
    item_synthese = models.ForeignKey(item_synthese, on_delete=models.CASCADE)
    etudiant = models.ForeignKey('Etudiant', on_delete=models.CASCADE)
    reponse = models.CharField(max_length=1000, null=True, blank=True)

    class Meta:
        ordering = ['item_synthese']

    def __str__(self):
        return "%02d" % self.item_synthese.fiche_synthese.ressource.sequence.numero+' '\
               +self.item_synthese.fiche_synthese.ressource.sequence.nom\
            +" - %02d" % self.item_synthese.fiche_synthese.ressource.numero+' '\
               +self.item_synthese.fiche_synthese.ressource.nom\
               +' '+ "%02d" % self.item_synthese.numero+' '+str(self.etudiant.user.id)


class seance(models.Model):
    ressource=models.ForeignKey('ressource', on_delete=models.CASCADE)
    rang = models.IntegerField()
    duree_seance = models.IntegerField()
    class Meta:
        ordering = ['rang']

    def __str__(self):
        return "%02d" % self.rang+' S'+str("%02d" % self.ressource.sequence.numero)+'-'+self.ressource.type_de_ressource()[1]\
               +str("%02d" % self.ressource.numero)+' '+self.ressource.nom


class note_suivi(models.Model):
    etudiant = models.ForeignKey('Etudiant', on_delete=models.CASCADE)
    date = models.DateField()
    note = models.TextField(max_length=1000)
    def __str__(self):
        return str(self.date)+' '+self.etudiant.user.last_name+' '+self.etudiant.user.first_name


class tp_data(models.Model):
    ilot=models.ForeignKey('ilot', on_delete=models.CASCADE)
    data=models.JSONField()

    def __str__(self):
        return self.ilot.nom_tp()


# ═══════════════════════════════════════════════════════════════════════════
# Groupes de TP et comptes rendus
# ═══════════════════════════════════════════════════════════════════════════
import uuid as _uuid

from django.core.validators import FileExtensionValidator
from django.utils import timezone as _timezone

from .storage import CompteRenduStorage


class Groupe(models.Model):
    """Composition d'un groupe de TP (3 élèves).

    Quand la composition change, on crée un NOUVEAU groupe (nouvel `id_groupe`) : les élèves
    gardent ainsi l'historique de leurs groupes. Le groupe actuel d'un élève est le plus récent
    (`date`), et seul celui-ci peut déposer de nouveaux comptes rendus."""
    id_groupe = models.CharField(max_length=50, unique=True, verbose_name='IdGroupe (identifiant stable)')
    lettre = models.CharField(max_length=10, verbose_name='Lettre')
    annee = models.CharField(max_length=4, choices=Etudiant.ANNEE, default='PTSI')
    date = models.DateField(verbose_name="Date d'effet")
    etudiants = models.ManyToManyField(Etudiant, related_name='groupes', blank=True)

    class Meta:
        ordering = ['-date', 'annee', 'lettre']

    def __str__(self):
        return 'Groupe %s (%s) depuis le %s' % (self.lettre, self.annee, self.date)

    def noms_membres(self):
        return [str(e) for e in self.etudiants.select_related('user')]


def groupe_actuel(etudiant):
    """Groupe le plus récent de l'élève (None s'il n'en a pas)."""
    return etudiant.groupes.order_by('-date', '-id').first()


def cr_upload_path(instance, filename):
    return '%d/%s.pdf' % (instance.groupe_id, _uuid.uuid4().hex)


class CompteRendu(models.Model):
    """Compte rendu de TP d'un groupe pour un ilot (un tp + un système). PDF privé."""
    groupe = models.ForeignKey(Groupe, on_delete=models.PROTECT, related_name='comptes_rendus')
    ilot = models.ForeignKey('ilot', on_delete=models.PROTECT, related_name='comptes_rendus')
    fichier = models.FileField(upload_to=cr_upload_path, storage=CompteRenduStorage(),
                               validators=[FileExtensionValidator(['pdf'])], max_length=255)
    nom_original = models.CharField(max_length=255, blank=True)
    taille = models.PositiveIntegerField(default=0)
    depose_par = models.ForeignKey(Utilisateur, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    cree_le = models.DateTimeField(auto_now_add=True)
    #: dernière modification DU FICHIER (une correction ne la change pas : le récapitulatif
    #: hebdomadaire ne doit pas signaler les CR simplement notés).
    modifie_le = models.DateTimeField(default=_timezone.now)
    verrouille = models.BooleanField(default=False)
    note = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True,
                               validators=[MinValueValidator(0), MaxValueValidator(20)])
    commentaire = models.TextField(blank=True)
    corrige_par = models.ForeignKey(Utilisateur, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    corrige_le = models.DateTimeField(null=True, blank=True)
    #: dernière annotation du PDF par un enseignant. Ne modifie PAS `modifie_le` (le récapitulatif
    #: hebdomadaire ne doit pas signaler les CR annotés) ni `cree_le` (règle de visibilité).
    annote_par = models.ForeignKey(Utilisateur, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    annote_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-cree_le']
        constraints = [models.UniqueConstraint(fields=['groupe', 'ilot'], name='un_cr_par_groupe_et_ilot')]

    def __str__(self):
        return 'CR %s – %s' % (self.groupe.lettre, self.ilot)

    @property
    def est_corrige(self):
        return self.note is not None or bool(self.commentaire)


class RecapCR(models.Model):
    """Trace des récapitulatifs hebdomadaires envoyés aux enseignants (rattrapage si un envoi est manqué)."""
    envoye_le = models.DateTimeField(default=_timezone.now)
    nb_comptes_rendus = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-envoye_le']

