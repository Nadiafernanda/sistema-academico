# =====================================================================
# core/models.py · Modelo base abstracto heredado por todos los modelos
# =====================================================================
from django.contrib.auth.models import User
from django.db import models


class ModeloBase(models.Model):
    """Molde abstracto con auditoría básica de usuario y fechas."""

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="%(app_label)s_%(class)s_registrados",
        verbose_name="Registrado por",
    )
    fecha_creacion = models.DateTimeField("Fecha de creación", auto_now_add=True)
    fecha_modificacion = models.DateTimeField("Última modificación", auto_now=True)

    class Meta:
        abstract = True
