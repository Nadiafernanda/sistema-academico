# =====================================================================
# academico/admin.py · Panel de administración
# =====================================================================
from django.contrib import admin

from .models import (
    Carrera,
    Curso,
    EstandarCalificacion,
    Estudiante,
    Facultad,
    Matricula,
    Nota,
    PerfilUsuario,
    Periodo,
    Profesor,
    Seccion,
    Semestre,
    Tutoria,
    Universidad,
)


class BaseAdmin(admin.ModelAdmin):
    readonly_fields = ("user", "fecha_creacion", "fecha_modificacion")

    def save_model(self, request, obj, form, change):
        obj.user = request.user
        super().save_model(request, obj, form, change)


class NotaInline(admin.StackedInline):
    model = Nota
    max_num = 1
    extra = 1
    readonly_fields = ("promedio", "estado")


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(BaseAdmin):
    list_display = ("usuario", "rol", "fecha_creacion")
    list_filter = ("rol",)
    search_fields = ("usuario__username", "usuario__email")


@admin.register(Universidad)
class UniversidadAdmin(BaseAdmin):
    list_display = ("siglas", "nombre", "ciudad", "total_facultades")
    search_fields = ("nombre", "siglas", "ciudad")


@admin.register(Facultad)
class FacultadAdmin(BaseAdmin):
    list_display = ("nombre", "universidad", "decano")
    list_filter = ("universidad",)
    search_fields = ("nombre", "decano")


@admin.register(Carrera)
class CarreraAdmin(BaseAdmin):
    list_display = ("codigo", "nombre", "facultad", "duracion_semestres")
    list_filter = ("facultad", "facultad__universidad")
    search_fields = ("codigo", "nombre")


@admin.register(Semestre)
class SemestreAdmin(BaseAdmin):
    list_display = ("numero", "nombre")
    search_fields = ("nombre",)


@admin.register(Periodo)
class PeriodoAdmin(BaseAdmin):
    list_display = ("nombre", "fecha_inicio", "fecha_fin", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre",)


@admin.register(Curso)
class CursoAdmin(BaseAdmin):
    list_display = ("codigo", "nombre", "carrera", "semestre", "creditos")
    list_filter = ("carrera", "semestre")
    search_fields = ("codigo", "nombre")


@admin.register(Profesor)
class ProfesorAdmin(BaseAdmin):
    list_display = ("cedula", "apellidos", "nombres", "titulo", "email")
    search_fields = ("cedula", "apellidos", "nombres", "email")


@admin.register(Estudiante)
class EstudianteAdmin(BaseAdmin):
    list_display = ("cedula", "apellidos", "nombres", "carrera", "email")
    list_filter = ("carrera", "carrera__facultad")
    search_fields = ("cedula", "apellidos", "nombres", "email")
    readonly_fields = BaseAdmin.readonly_fields + ("codigo_certificado",)


@admin.register(Seccion)
class SeccionAdmin(BaseAdmin):
    list_display = ("curso", "periodo", "paralelo", "jornada", "profesor", "cupo", "inscritos")
    list_filter = ("periodo", "jornada", "curso__carrera")
    search_fields = ("curso__nombre", "curso__codigo", "profesor__apellidos")


@admin.register(Matricula)
class MatriculaAdmin(BaseAdmin):
    list_display = ("estudiante", "seccion", "fecha")
    list_filter = ("seccion__periodo", "seccion__jornada", "seccion__curso__carrera")
    search_fields = ("estudiante__cedula", "estudiante__apellidos", "seccion__curso__nombre")
    inlines = [NotaInline]


@admin.register(Nota)
class NotaAdmin(BaseAdmin):
    list_display = ("matricula", "n1", "n2", "n3", "promedio", "estado")
    list_filter = ("estado", "matricula__seccion__periodo")
    search_fields = ("matricula__estudiante__cedula", "matricula__estudiante__apellidos")
    readonly_fields = BaseAdmin.readonly_fields + ("promedio", "estado")


@admin.register(Tutoria)
class TutoriaAdmin(BaseAdmin):
    list_display = ("tema", "estudiante", "profesor", "curso", "fecha", "modalidad", "estado")
    list_filter = ("estado", "modalidad", "fecha")
    search_fields = ("tema", "estudiante__apellidos", "profesor__apellidos")


@admin.register(EstandarCalificacion)
class EstandarCalificacionAdmin(BaseAdmin):
    list_display = ("nombre", "equivalencia", "nota_minima", "nota_maxima", "aprueba")
    list_filter = ("aprueba",)
    search_fields = ("nombre", "equivalencia")
