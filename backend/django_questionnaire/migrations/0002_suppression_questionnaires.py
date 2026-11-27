"""Suppression des questionnaires de TP (remplacés par le dépôt de comptes rendus).

IRRÉVERSIBLE : les tables et leurs données sont supprimées. Sauvegardez la base avant de migrer.
Les images téléversées par les élèves (dossier media/…/work_*) ne sont pas supprimées du disque.
Les modèles enfants sont supprimés avant leurs parents.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('django_questionnaire', '0001_initial'),
    ]

    operations = [
        migrations.DeleteModel(name='Work_QCM_Proposition'),
        migrations.DeleteModel(name='Work_QCM'),
        migrations.DeleteModel(name='Work_Picture'),
        migrations.DeleteModel(name='Work'),
        migrations.DeleteModel(name='Job'),
        migrations.DeleteModel(name='Question_QCM_Proposition'),
        migrations.DeleteModel(name='Question_QCM'),
        migrations.DeleteModel(name='Question_Picture'),
        migrations.DeleteModel(name='Question'),
        migrations.DeleteModel(name='Quiz'),
    ]
