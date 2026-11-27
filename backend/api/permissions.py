from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from django_education.models import Etudiant


def is_teacher(user):
    """Un enseignant, ou un super-utilisateur Django."""
    return bool(user and user.is_authenticated and (user.is_teacher or user.is_superuser))


def is_student(user):
    return bool(user and user.is_authenticated and user.is_student)


def user_role(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_teacher:
        return 'teacher'
    if user.is_student:
        return 'student'
    if user.is_superuser:
        return 'admin'
    return None


class IsTeacher(BasePermission):
    message = "Réservé aux enseignants."

    def has_permission(self, request, view):
        return is_teacher(request.user)


class IsStudent(BasePermission):
    message = "Réservé aux élèves."

    def has_permission(self, request, view):
        return is_student(request.user)


def get_accessible_etudiant(request, etudiant_id):
    """Renvoie l'élève demandé si l'utilisateur a le droit de le consulter.

    - un enseignant peut consulter n'importe quel élève ;
    - un élève ne peut consulter que ses propres données.
    """
    user = request.user
    if not (is_teacher(user) or (is_student(user) and user.pk == int(etudiant_id))):
        raise PermissionDenied("Vous n'avez pas accès aux données de cet élève.")
    return get_object_or_404(Etudiant.objects.select_related('user'), pk=etudiant_id)
