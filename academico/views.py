# =====================================================================
# academico/views.py · Vistas Basadas en Clases (CBVs) del Sistema Académico
# =====================================================================
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Avg, Count, Max, Min, ProtectedError, Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from core.mixins import (
    ComprobantePdfMixin,
    ExportarMixin,
    RolRequeridoMixin,
    UsuarioRegistroMixin,
)
from core.utils import exportar_word, generar_qr_base64

from .forms import (
    CarreraForm,
    CursoForm,
    EstandarCalificacionForm,
    EstudianteForm,
    FacultadForm,
    FiltroCarreraForm,
    FiltroCursoForm,
    FiltroEstandarForm,
    FiltroEstudianteForm,
    FiltroFacultadForm,
    FiltroMatriculaForm,
    FiltroPeriodoForm,
    FiltroProfesorForm,
    FiltroSeccionForm,
    FiltroTutoriaForm,
    FiltroUniversidadForm,
    MatriculaForm,
    NotaFormSet,
    PeriodoForm,
    ProfesorForm,
    SeccionForm,
    SemestreForm,
    TutoriaForm,
    UniversidadForm,
)
from .models import (
    Carrera,
    Curso,
    EstandarCalificacion,
    EstadoNota,
    Estudiante,
    Facultad,
    Matricula,
    Nota,
    Periodo,
    Profesor,
    RolUsuario,
    Seccion,
    Semestre,
    Tutoria,
    Universidad,
)


def obtener_rol(user):
    if user.is_superuser:
        return RolUsuario.ADMINISTRADOR
    perfil = getattr(user, "perfil", None)
    return perfil.rol if perfil else RolUsuario.ADMINISTRADOR


# =====================================================================
# PANEL DE INICIO (con Rango de Notas y Detección de Mejor Promedio)
# =====================================================================
class InicioView(LoginRequiredMixin, TemplateView):
    template_name = "academico/inicio.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        total_notas = Nota.objects.count()
        aprobados = Nota.objects.filter(estado=EstadoNota.APROBADO).count()
        reprobados = total_notas - aprobados
        stats = Nota.objects.aggregate(
            nota_max=Max("promedio"),
            nota_min=Min("promedio"),
            prom_global=Avg("promedio"),
        )
        nota_max = stats["nota_max"] or Decimal("0.00")
        nota_min = stats["nota_min"] or Decimal("0.00")
        rango_notas = (nota_max - nota_min).quantize(Decimal("0.01")) if total_notas else Decimal("0.00")

        mejores_estudiantes = (
            Estudiante.objects.select_related("carrera")
            .annotate(promedio_general=Avg("matriculas__nota__promedio"))
            .filter(promedio_general__isnull=False)
            .order_by("-promedio_general")[:5]
        )

        ctx.update(
            {
                "rol_usuario": obtener_rol(self.request.user),
                "total_estudiantes": Estudiante.objects.count(),
                "total_profesores": Profesor.objects.count(),
                "total_secciones": Seccion.objects.filter(periodo__activo=True).count(),
                "total_matriculas": Matricula.objects.count(),
                "total_tutorias": Tutoria.objects.count(),
                "aprobados": aprobados,
                "reprobados": reprobados,
                "porcentaje_aprobados": round(aprobados * 100 / total_notas, 1) if total_notas else 0,
                "nota_max": nota_max,
                "nota_min": nota_min,
                "rango_notas": rango_notas,
                "promedio_global": round(stats["prom_global"] or 0, 2),
                "mejor_estudiante": mejores_estudiantes[0] if mejores_estudiantes else None,
                "mejores_estudiantes": mejores_estudiantes,
                "estandares": EstandarCalificacion.objects.all(),
            }
        )
        return ctx


# =====================================================================
# CLASE BASE PARA ELIMINACIÓN SEGURA (ProtectedError)
# =====================================================================
class BaseDeleteView(LoginRequiredMixin, RolRequeridoMixin, DeleteView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    template_name = "academico/confirmar_eliminar.html"
    mensaje_protegido = "No se puede eliminar este registro porque tiene elementos relacionados."

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        try:
            return self.delete(request, *args, **kwargs)
        except ProtectedError:
            messages.error(request, self.mensaje_protegido)
            return redirect(self.success_url)

    def delete(self, request, *args, **kwargs):
        messages.success(request, f"{self.model._meta.verbose_name} eliminado correctamente.")
        return super().delete(request, *args, **kwargs)


# =====================================================================
# 1. UNIVERSIDAD
# =====================================================================
class UniversidadListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Universidad
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    filtro_form_class = FiltroUniversidadForm
    campos_disponibles = [
        ("siglas", "Siglas"),
        ("nombre", "Nombre"),
        ("ciudad", "Ciudad"),
        ("total_facultades", "Facultades"),
    ]
    campos_por_defecto = ["siglas", "nombre", "ciudad", "total_facultades"]
    titulo_reporte = "Listado de Universidades"
    nombre_archivo = "universidades"
    extra_context = {
        "titulo_pagina": "Universidades",
        "url_crear": "academico:universidad_crear",
        "url_detalle": "academico:universidad_detalle",
        "url_editar": "academico:universidad_editar",
        "url_eliminar": "academico:universidad_eliminar",
        "url_pdf": "academico:universidad_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(Q(nombre__icontains=t) | Q(siglas__icontains=t))
        if datos.get("ciudad"):
            queryset = queryset.filter(ciudad__icontains=datos["ciudad"])
        return queryset


class UniversidadCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Universidad
    form_class = UniversidadForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:universidad_lista")
    success_message = "Universidad registrada correctamente."
    extra_context = {"titulo_pagina": "Nueva Universidad", "url_lista": "academico:universidad_lista", "multipart": True}


class UniversidadUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Universidad
    form_class = UniversidadForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:universidad_lista")
    success_message = "Universidad actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Universidad", "url_lista": "academico:universidad_lista", "multipart": True}


class UniversidadDetailView(LoginRequiredMixin, DetailView):
    model = Universidad
    template_name = "academico/universidad_detalle.html"


class UniversidadDeleteView(BaseDeleteView):
    model = Universidad
    success_url = reverse_lazy("academico:universidad_lista")
    mensaje_protegido = "No se puede eliminar la universidad: tiene facultades registradas."


class UniversidadPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Universidad
    template_pdf = "academico/pdf/universidad_ficha.html"
    nombre_archivo = "universidad"


# =====================================================================
# 2. FACULTAD
# =====================================================================
class FacultadListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Facultad
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    queryset = Facultad.objects.select_related("universidad")
    filtro_form_class = FiltroFacultadForm
    campos_disponibles = [
        ("universidad__siglas", "Universidad"),
        ("nombre", "Nombre"),
        ("decano", "Decano/a"),
    ]
    campos_por_defecto = ["universidad__siglas", "nombre", "decano"]
    titulo_reporte = "Listado de Facultades"
    nombre_archivo = "facultades"
    extra_context = {
        "titulo_pagina": "Facultades",
        "url_crear": "academico:facultad_crear",
        "url_detalle": "academico:facultad_detalle",
        "url_editar": "academico:facultad_editar",
        "url_eliminar": "academico:facultad_eliminar",
        "url_pdf": "academico:facultad_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("universidad"):
            queryset = queryset.filter(universidad=datos["universidad"])
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(Q(nombre__icontains=t) | Q(decano__icontains=t))
        return queryset


class FacultadCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Facultad
    form_class = FacultadForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:facultad_lista")
    success_message = "Facultad registrada correctamente."
    extra_context = {"titulo_pagina": "Nueva Facultad", "url_lista": "academico:facultad_lista"}


class FacultadUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Facultad
    form_class = FacultadForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:facultad_lista")
    success_message = "Facultad actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Facultad", "url_lista": "academico:facultad_lista"}


class FacultadDetailView(LoginRequiredMixin, DetailView):
    model = Facultad
    template_name = "academico/facultad_detalle.html"


class FacultadDeleteView(BaseDeleteView):
    model = Facultad
    success_url = reverse_lazy("academico:facultad_lista")
    mensaje_protegido = "No se puede eliminar la facultad: tiene carreras registradas."


class FacultadPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Facultad
    template_pdf = "academico/pdf/facultad_ficha.html"
    nombre_archivo = "facultad"


# =====================================================================
# 3. CARRERA
# =====================================================================
class CarreraListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Carrera
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    queryset = Carrera.objects.select_related("facultad__universidad")
    filtro_form_class = FiltroCarreraForm
    campos_disponibles = [
        ("codigo", "Código"),
        ("nombre", "Nombre"),
        ("facultad__nombre", "Facultad"),
        ("facultad__universidad__siglas", "Universidad"),
        ("duracion_semestres", "Semestres"),
    ]
    campos_por_defecto = ["codigo", "nombre", "facultad__nombre", "duracion_semestres"]
    titulo_reporte = "Listado de Carreras"
    nombre_archivo = "carreras"
    extra_context = {
        "titulo_pagina": "Carreras",
        "url_crear": "academico:carrera_crear",
        "url_detalle": "academico:carrera_detalle",
        "url_editar": "academico:carrera_editar",
        "url_eliminar": "academico:carrera_eliminar",
        "url_pdf": "academico:carrera_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("universidad"):
            queryset = queryset.filter(facultad__universidad=datos["universidad"])
        if datos.get("facultad"):
            queryset = queryset.filter(facultad=datos["facultad"])
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(Q(codigo__icontains=t) | Q(nombre__icontains=t))
        return queryset


class CarreraCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Carrera
    form_class = CarreraForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:carrera_lista")
    success_message = "Carrera registrada correctamente."
    extra_context = {"titulo_pagina": "Nueva Carrera", "url_lista": "academico:carrera_lista"}


class CarreraUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Carrera
    form_class = CarreraForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:carrera_lista")
    success_message = "Carrera actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Carrera", "url_lista": "academico:carrera_lista"}


class CarreraDetailView(LoginRequiredMixin, DetailView):
    model = Carrera
    template_name = "academico/carrera_detalle.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["cursos"] = self.object.cursos.select_related("semestre").order_by("semestre__numero", "codigo")
        return ctx


class CarreraDeleteView(BaseDeleteView):
    model = Carrera
    success_url = reverse_lazy("academico:carrera_lista")
    mensaje_protegido = "No se puede eliminar la carrera: tiene cursos o estudiantes asociados."


class CarreraPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Carrera
    template_pdf = "academico/pdf/carrera_malla.html"
    nombre_archivo = "malla_carrera"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["cursos"] = self.object.cursos.select_related("semestre").order_by("semestre__numero", "codigo")
        return ctx


# =====================================================================
# 4. SEMESTRE
# =====================================================================
class SemestreListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Semestre
    template_name = "academico/lista_generica.html"
    paginate_by = 12
    campos_disponibles = [("numero", "Número"), ("nombre", "Nombre")]
    campos_por_defecto = ["numero", "nombre"]
    titulo_reporte = "Listado de Semestres"
    nombre_archivo = "semestres"
    extra_context = {
        "titulo_pagina": "Semestres",
        "url_crear": "academico:semestre_crear",
        "url_detalle": "academico:semestre_detalle",
        "url_editar": "academico:semestre_editar",
        "url_eliminar": "academico:semestre_eliminar",
        "url_pdf": "academico:semestre_pdf",
    }


class SemestreCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Semestre
    form_class = SemestreForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:semestre_lista")
    success_message = "Semestre registrado correctamente."
    extra_context = {"titulo_pagina": "Nuevo Semestre", "url_lista": "academico:semestre_lista"}


class SemestreUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Semestre
    form_class = SemestreForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:semestre_lista")
    success_message = "Semestre actualizado correctamente."
    extra_context = {"titulo_pagina": "Editar Semestre", "url_lista": "academico:semestre_lista"}


class SemestreDetailView(LoginRequiredMixin, DetailView):
    model = Semestre
    template_name = "academico/semestre_detalle.html"


class SemestreDeleteView(BaseDeleteView):
    model = Semestre
    success_url = reverse_lazy("academico:semestre_lista")
    mensaje_protegido = "No se puede eliminar el semestre: tiene cursos asociados."


class SemestrePdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Semestre
    template_pdf = "academico/pdf/semestre_ficha.html"
    nombre_archivo = "semestre"


# =====================================================================
# 5. PERIODO
# =====================================================================
class PeriodoActivoMixin:
    """Garantiza que solo exista un periodo activo a la vez."""

    def form_valid(self, form):
        if form.cleaned_data.get("activo"):
            Periodo.objects.exclude(pk=form.instance.pk).update(activo=False)
        return super().form_valid(form)


class PeriodoListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Periodo
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    filtro_form_class = FiltroPeriodoForm
    campos_disponibles = [
        ("nombre", "Nombre"),
        ("fecha_inicio", "Inicio"),
        ("fecha_fin", "Fin"),
        ("activo", "Activo"),
    ]
    campos_por_defecto = ["nombre", "fecha_inicio", "fecha_fin", "activo"]
    titulo_reporte = "Listado de Periodos"
    nombre_archivo = "periodos"
    extra_context = {
        "titulo_pagina": "Periodos Académicos",
        "url_crear": "academico:periodo_crear",
        "url_detalle": "academico:periodo_detalle",
        "url_editar": "academico:periodo_editar",
        "url_eliminar": "academico:periodo_eliminar",
        "url_pdf": "academico:periodo_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            queryset = queryset.filter(nombre__icontains=datos["texto"])
        if datos.get("activo") in ("1", "0"):
            queryset = queryset.filter(activo=(datos["activo"] == "1"))
        return queryset


class PeriodoCreateView(LoginRequiredMixin, RolRequeridoMixin, PeriodoActivoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Periodo
    form_class = PeriodoForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:periodo_lista")
    success_message = "Periodo creado correctamente."
    extra_context = {"titulo_pagina": "Nuevo Periodo", "url_lista": "academico:periodo_lista"}


class PeriodoUpdateView(LoginRequiredMixin, RolRequeridoMixin, PeriodoActivoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Periodo
    form_class = PeriodoForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:periodo_lista")
    success_message = "Periodo actualizado correctamente."
    extra_context = {"titulo_pagina": "Editar Periodo", "url_lista": "academico:periodo_lista"}


class PeriodoDetailView(LoginRequiredMixin, DetailView):
    model = Periodo
    template_name = "academico/periodo_detalle.html"


class PeriodoDeleteView(BaseDeleteView):
    model = Periodo
    success_url = reverse_lazy("academico:periodo_lista")
    mensaje_protegido = "No se puede eliminar el periodo: tiene secciones abiertas."


class PeriodoPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Periodo
    template_pdf = "academico/pdf/periodo_resumen.html"
    nombre_archivo = "periodo"


# =====================================================================
# 6. CURSO
# =====================================================================
class CursoListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Curso
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    queryset = Curso.objects.select_related("carrera", "semestre")
    filtro_form_class = FiltroCursoForm
    campos_disponibles = [
        ("codigo", "Código"),
        ("nombre", "Asignatura"),
        ("carrera__nombre", "Carrera"),
        ("semestre__nombre", "Semestre"),
        ("creditos", "Créditos"),
    ]
    campos_por_defecto = ["codigo", "nombre", "carrera__nombre", "semestre__nombre", "creditos"]
    titulo_reporte = "Listado de Asignaturas / Cursos"
    nombre_archivo = "cursos"
    extra_context = {
        "titulo_pagina": "Asignaturas / Cursos",
        "url_crear": "academico:curso_crear",
        "url_detalle": "academico:curso_detalle",
        "url_editar": "academico:curso_editar",
        "url_eliminar": "academico:curso_eliminar",
        "url_pdf": "academico:curso_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("carrera"):
            queryset = queryset.filter(carrera=datos["carrera"])
        if datos.get("semestre"):
            queryset = queryset.filter(semestre=datos["semestre"])
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(Q(codigo__icontains=t) | Q(nombre__icontains=t))
        return queryset


class CursoCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Curso
    form_class = CursoForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:curso_lista")
    success_message = "Asignatura registrada correctamente."
    extra_context = {"titulo_pagina": "Nueva Asignatura", "url_lista": "academico:curso_lista"}


class CursoUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Curso
    form_class = CursoForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:curso_lista")
    success_message = "Asignatura actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Asignatura", "url_lista": "academico:curso_lista"}


class CursoDetailView(LoginRequiredMixin, DetailView):
    model = Curso
    template_name = "academico/curso_detalle.html"


class CursoDeleteView(BaseDeleteView):
    model = Curso
    success_url = reverse_lazy("academico:curso_lista")
    mensaje_protegido = "No se puede eliminar la asignatura: tiene secciones o tutorías."


class CursoPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Curso
    template_pdf = "academico/pdf/curso_ficha.html"
    nombre_archivo = "curso"


# =====================================================================
# 7. PROFESOR
# =====================================================================
class ProfesorListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Profesor
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    filtro_form_class = FiltroProfesorForm
    campos_disponibles = [
        ("cedula", "Cédula"),
        ("apellidos", "Apellidos"),
        ("nombres", "Nombres"),
        ("titulo", "Título"),
        ("email", "Correo"),
    ]
    campos_por_defecto = ["cedula", "apellidos", "nombres", "titulo", "email"]
    titulo_reporte = "Listado de Docentes"
    nombre_archivo = "docentes"
    extra_context = {
        "titulo_pagina": "Docentes",
        "url_crear": "academico:profesor_crear",
        "url_detalle": "academico:profesor_detalle",
        "url_editar": "academico:profesor_editar",
        "url_eliminar": "academico:profesor_eliminar",
        "url_pdf": "academico:profesor_pdf",
    }

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(
                Q(cedula__icontains=t) | Q(apellidos__icontains=t) | Q(nombres__icontains=t)
            )
        if datos.get("periodo"):
            queryset = queryset.filter(secciones__periodo=datos["periodo"]).distinct()
        return queryset


class ProfesorCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Profesor
    form_class = ProfesorForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:profesor_lista")
    success_message = "Docente registrado correctamente."
    extra_context = {"titulo_pagina": "Nuevo Docente", "url_lista": "academico:profesor_lista"}


class ProfesorUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Profesor
    form_class = ProfesorForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:profesor_lista")
    success_message = "Docente actualizado correctamente."
    extra_context = {"titulo_pagina": "Editar Docente", "url_lista": "academico:profesor_lista"}


class ProfesorDetailView(LoginRequiredMixin, DetailView):
    model = Profesor
    template_name = "academico/profesor_detalle.html"


class ProfesorDeleteView(BaseDeleteView):
    model = Profesor
    success_url = reverse_lazy("academico:profesor_lista")
    mensaje_protegido = "No se puede eliminar el docente: tiene secciones o tutorías asignadas."


class ProfesorPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Profesor
    template_pdf = "academico/pdf/profesor_carga.html"
    nombre_archivo = "docente_carga"


# =====================================================================
# 8. ESTUDIANTE + CERTIFICADO QR (PDF y WORD)
# =====================================================================
class EstudianteListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Estudiante
    template_name = "academico/estudiante_lista.html"
    paginate_by = 10
    queryset = Estudiante.objects.select_related("carrera__facultad__universidad")
    filtro_form_class = FiltroEstudianteForm
    campos_disponibles = [
        ("cedula", "Cédula"),
        ("apellidos", "Apellidos"),
        ("nombres", "Nombres"),
        ("email", "Correo"),
        ("telefono", "Teléfono"),
        ("fecha_nacimiento", "Nacimiento"),
        ("carrera__nombre", "Carrera"),
        ("carrera__facultad__nombre", "Facultad"),
    ]
    campos_por_defecto = ["cedula", "apellidos", "nombres", "email", "carrera__nombre"]
    titulo_reporte = "Listado de Estudiantes"
    nombre_archivo = "estudiantes"

    def get_queryset(self):
        qs = super().get_queryset()
        rol = obtener_rol(self.request.user)
        if rol == RolUsuario.ESTUDIANTE and hasattr(self.request.user, "estudiante"):
            qs = qs.filter(pk=self.request.user.estudiante.pk)
        return qs

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(
                Q(cedula__icontains=t) | Q(nombres__icontains=t) | Q(apellidos__icontains=t)
            )
        if datos.get("carrera"):
            queryset = queryset.filter(carrera=datos["carrera"])
        if datos.get("facultad"):
            queryset = queryset.filter(carrera__facultad=datos["facultad"])
        if datos.get("nacido_desde"):
            queryset = queryset.filter(fecha_nacimiento__gte=datos["nacido_desde"])
        if datos.get("nacido_hasta"):
            queryset = queryset.filter(fecha_nacimiento__lte=datos["nacido_hasta"])
        return queryset


class EstudianteCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Estudiante
    form_class = EstudianteForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:estudiante_lista")
    success_message = "Estudiante registrado correctamente."
    extra_context = {"titulo_pagina": "Nuevo Estudiante", "url_lista": "academico:estudiante_lista", "multipart": True}


class EstudianteUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Estudiante
    form_class = EstudianteForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:estudiante_lista")
    success_message = "Estudiante actualizado correctamente."
    extra_context = {"titulo_pagina": "Editar Estudiante", "url_lista": "academico:estudiante_lista", "multipart": True}


class EstudianteDetailView(LoginRequiredMixin, DetailView):
    model = Estudiante
    template_name = "academico/estudiante_detalle.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        matriculas = self.object.matriculas.select_related(
            "seccion__curso", "seccion__periodo", "seccion__profesor", "nota"
        )
        agg = matriculas.aggregate(
            general=Avg("nota__promedio"),
            maxima=Max("nota__promedio"),
            minima=Min("nota__promedio"),
        )
        mejor = (
            Estudiante.objects.annotate(prom=Avg("matriculas__nota__promedio"))
            .filter(prom__isnull=False)
            .order_by("-prom")
            .first()
        )
        url_qr = self.request.build_absolute_uri(
            reverse("academico:verificar_certificado", args=[self.object.codigo_certificado])
        )
        ctx.update(
            {
                "matriculas": matriculas,
                "promedio_general": round(agg["general"] or 0, 2),
                "nota_maxima": agg["maxima"] or 0,
                "nota_minima": agg["minima"] or 0,
                "rango_notas": round((agg["maxima"] or 0) - (agg["minima"] or 0), 2),
                "es_mejor_promedio": bool(mejor and mejor.pk == self.object.pk),
                "qr_data_uri": generar_qr_base64(url_qr),
                "url_verificacion": url_qr,
            }
        )
        return ctx


class EstudianteDeleteView(BaseDeleteView):
    model = Estudiante
    success_url = reverse_lazy("academico:estudiante_lista")
    mensaje_protegido = "No se puede eliminar: el estudiante tiene matrículas registradas."


class EstudiantePdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Estudiante
    template_pdf = "academico/pdf/estudiante_ficha.html"
    nombre_archivo = "certificado_notas"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        matriculas = self.object.matriculas.select_related(
            "seccion__curso", "seccion__periodo", "seccion__profesor", "nota"
        )
        agg = matriculas.aggregate(
            general=Avg("nota__promedio"),
            maxima=Max("nota__promedio"),
            minima=Min("nota__promedio"),
        )
        mejor = (
            Estudiante.objects.annotate(prom=Avg("matriculas__nota__promedio"))
            .filter(prom__isnull=False)
            .order_by("-prom")
            .first()
        )
        url_qr = self.request.build_absolute_uri(
            reverse("academico:verificar_certificado", args=[self.object.codigo_certificado])
        )
        ctx.update(
            {
                "matriculas": matriculas,
                "promedio_general": round(agg["general"] or 0, 2),
                "nota_maxima": agg["maxima"] or 0,
                "nota_minima": agg["minima"] or 0,
                "rango_notas": round((agg["maxima"] or 0) - (agg["minima"] or 0), 2),
                "es_mejor_promedio": bool(mejor and mejor.pk == self.object.pk),
                "qr_data_uri": generar_qr_base64(url_qr),
                "url_verificacion": url_qr,
            }
        )
        return ctx


class EstudianteWordView(LoginRequiredMixin, DetailView):
    """Exporta el certificado de notas de un estudiante en formato Word (.docx)."""

    model = Estudiante

    def render_to_response(self, context, **response_kwargs):
        est = self.object
        matriculas = est.matriculas.select_related(
            "seccion__curso", "seccion__periodo", "nota"
        )
        agg = matriculas.aggregate(general=Avg("nota__promedio"))
        encabezados = ["Periodo", "Código", "Asignatura", "Jornada", "N1", "N2", "N3", "Promedio", "Estado"]
        filas = []
        for m in matriculas:
            nota = getattr(m, "nota", None)
            filas.append(
                [
                    m.seccion.periodo.nombre,
                    m.seccion.curso.codigo,
                    m.seccion.curso.nombre,
                    m.seccion.get_jornada_display(),
                    nota.n1 if nota else "-",
                    nota.n2 if nota else "-",
                    nota.n3 if nota else "-",
                    nota.promedio if nota else "-",
                    nota.get_estado_display() if nota else "Sin nota",
                ]
            )
        subtitulo = (
            f"Estudiante: {est.nombre_completo} (Cédula: {est.cedula}) · "
            f"Carrera: {est.carrera.nombre} · Promedio General: {round(agg['general'] or 0, 2)} · "
            f"Código QR: {est.codigo_certificado}"
        )
        return exportar_word(
            f"Certificado de Notas - {est.nombre_completo}",
            subtitulo,
            encabezados,
            filas,
            f"certificado_notas_{est.cedula}",
        )


class VerificarCertificadoView(LoginRequiredMixin, DetailView):
    """Página que valida el código QR de un certificado de notas (requiere login)."""

    model = Estudiante
    slug_field = "codigo_certificado"
    slug_url_kwarg = "codigo"
    template_name = "academico/verificar_certificado.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        matriculas = self.object.matriculas.select_related("seccion__curso", "seccion__periodo", "nota")
        agg = matriculas.aggregate(general=Avg("nota__promedio"))
        ctx["matriculas"] = matriculas
        ctx["promedio_general"] = round(agg["general"] or 0, 2)
        return ctx


# =====================================================================
# 9. SECCIÓN
# =====================================================================
class SeccionListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Seccion
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    queryset = Seccion.objects.select_related("curso__carrera", "periodo", "profesor")
    filtro_form_class = FiltroSeccionForm
    campos_disponibles = [
        ("curso__codigo", "Código"),
        ("curso__nombre", "Asignatura"),
        ("periodo__nombre", "Periodo"),
        ("paralelo", "Paralelo"),
        ("jornada", "Jornada"),
        ("profesor", "Docente"),
        ("cupo", "Cupo"),
        ("inscritos", "Inscritos"),
    ]
    campos_por_defecto = ["curso__codigo", "curso__nombre", "paralelo", "jornada", "profesor", "cupo", "inscritos"]
    titulo_reporte = "Listado de Secciones y Paralelos"
    nombre_archivo = "secciones"
    extra_context = {
        "titulo_pagina": "Secciones / Paralelos",
        "url_crear": "academico:seccion_crear",
        "url_detalle": "academico:seccion_detalle",
        "url_editar": "academico:seccion_editar",
        "url_eliminar": "academico:seccion_eliminar",
        "url_pdf": "academico:seccion_pdf",
    }

    def get_queryset(self):
        qs = super().get_queryset()
        rol = obtener_rol(self.request.user)
        if rol == RolUsuario.DOCENTE and hasattr(self.request.user, "profesor"):
            qs = qs.filter(profesor=self.request.user.profesor)
        return qs

    def filtrar(self, queryset, datos):
        if datos.get("periodo"):
            queryset = queryset.filter(periodo=datos["periodo"])
        if datos.get("carrera"):
            queryset = queryset.filter(curso__carrera=datos["carrera"])
        if datos.get("jornada"):
            queryset = queryset.filter(jornada=datos["jornada"])
        if datos.get("profesor"):
            queryset = queryset.filter(profesor=datos["profesor"])
        return queryset


class SeccionCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Seccion
    form_class = SeccionForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:seccion_lista")
    success_message = "Sección registrada correctamente."
    extra_context = {"titulo_pagina": "Nueva Sección", "url_lista": "academico:seccion_lista"}


class SeccionUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = Seccion
    form_class = SeccionForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:seccion_lista")
    success_message = "Sección actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Sección", "url_lista": "academico:seccion_lista"}


class SeccionDetailView(LoginRequiredMixin, DetailView):
    model = Seccion
    template_name = "academico/seccion_detalle.html"


class SeccionDeleteView(BaseDeleteView):
    model = Seccion
    success_url = reverse_lazy("academico:seccion_lista")
    mensaje_protegido = "No se puede eliminar la sección: tiene estudiantes matriculados."


class SeccionPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Seccion
    template_pdf = "academico/pdf/seccion_acta.html"
    nombre_archivo = "acta_calificaciones"


# =====================================================================
# 10. MATRÍCULA + NOTA (maestro-detalle 1:1)
# =====================================================================
class MatriculaNotaMixin:
    """Maneja en la misma pantalla el formulario de Matrícula y su Nota (1:1)."""

    model = Matricula
    form_class = MatriculaForm
    template_name = "academico/matricula_form.html"
    success_url = reverse_lazy("academico:matricula_lista")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.POST:
            ctx["nota_formset"] = NotaFormSet(self.request.POST, instance=self.object)
        else:
            ctx["nota_formset"] = NotaFormSet(instance=self.object)
        return ctx

    def post(self, request, *args, **kwargs):
        self.object = self.get_object() if hasattr(self, "get_object") and self.kwargs.get("pk") else None
        form = self.get_form()
        nota_formset = NotaFormSet(request.POST, instance=self.object)
        if form.is_valid() and nota_formset.is_valid():
            return self.form_valid(form, nota_formset)
        return self.form_invalid(form, nota_formset)

    def form_valid(self, form, nota_formset):
        with transaction.atomic():
            form.instance.user = self.request.user
            self.object = form.save()
            nota_formset.instance = self.object
            notas = nota_formset.save(commit=False)
            for nota in notas:
                nota.user = self.request.user
                nota.save()
        messages.success(self.request, self.success_message)
        return redirect(self.success_url)

    def form_invalid(self, form, nota_formset):
        return self.render_to_response(self.get_context_data(form=form, nota_formset=nota_formset))


class MatriculaListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Matricula
    template_name = "academico/matricula_lista.html"
    paginate_by = 10
    queryset = Matricula.objects.select_related(
        "estudiante__carrera", "seccion__curso", "seccion__periodo", "seccion__profesor", "nota"
    )
    filtro_form_class = FiltroMatriculaForm
    campos_disponibles = [
        ("estudiante__cedula", "Cédula"),
        ("estudiante", "Estudiante"),
        ("seccion__curso__nombre", "Asignatura"),
        ("seccion__paralelo", "Paralelo"),
        ("seccion__jornada", "Jornada"),
        ("seccion__periodo__nombre", "Periodo"),
        ("seccion__profesor", "Docente"),
        ("nota__n1", "N1"),
        ("nota__n2", "N2"),
        ("nota__n3", "N3"),
        ("nota__promedio", "Promedio"),
        ("nota__estado", "Estado"),
        ("fecha", "Fecha"),
    ]
    campos_por_defecto = [
        "estudiante__cedula",
        "estudiante",
        "seccion__curso__nombre",
        "seccion__jornada",
        "nota__promedio",
        "nota__estado",
    ]
    titulo_reporte = "Reporte de Matrículas y Calificaciones"
    nombre_archivo = "matriculas_notas"

    def get_queryset(self):
        qs = super().get_queryset()
        rol = obtener_rol(self.request.user)
        if rol == RolUsuario.DOCENTE and hasattr(self.request.user, "profesor"):
            qs = qs.filter(seccion__profesor=self.request.user.profesor)
        elif rol == RolUsuario.ESTUDIANTE and hasattr(self.request.user, "estudiante"):
            qs = qs.filter(estudiante=self.request.user.estudiante)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        agg = qs.aggregate(maxima=Max("nota__promedio"), minima=Min("nota__promedio"), prom=Avg("nota__promedio"))
        ctx["nota_max"] = agg["maxima"] or Decimal("0.00")
        ctx["nota_min"] = agg["minima"] or Decimal("0.00")
        ctx["rango_notas"] = (ctx["nota_max"] - ctx["nota_min"]).quantize(Decimal("0.01")) if agg["maxima"] is not None else Decimal("0.00")
        ctx["promedio_filtro"] = round(agg["prom"] or 0, 2)
        return ctx

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(
                Q(estudiante__cedula__icontains=t) | Q(estudiante__apellidos__icontains=t)
            )
        if datos.get("periodo"):
            queryset = queryset.filter(seccion__periodo=datos["periodo"])
        if datos.get("carrera"):
            queryset = queryset.filter(seccion__curso__carrera=datos["carrera"])
        if datos.get("curso"):
            queryset = queryset.filter(seccion__curso=datos["curso"])
        if datos.get("jornada"):
            queryset = queryset.filter(seccion__jornada=datos["jornada"])
        if datos.get("estado"):
            queryset = queryset.filter(nota__estado=datos["estado"])
        if datos.get("promedio_desde") is not None:
            queryset = queryset.filter(nota__promedio__gte=datos["promedio_desde"])
        if datos.get("promedio_hasta") is not None:
            queryset = queryset.filter(nota__promedio__lte=datos["promedio_hasta"])
        return queryset


class MatriculaCreateView(LoginRequiredMixin, RolRequeridoMixin, MatriculaNotaMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR, RolUsuario.DOCENTE)
    success_message = "Matrícula y calificación registradas correctamente."
    extra_context = {"titulo_pagina": "Nueva Matrícula y Calificación"}


class MatriculaUpdateView(LoginRequiredMixin, RolRequeridoMixin, MatriculaNotaMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR, RolUsuario.DOCENTE)
    success_message = "Matrícula y calificación actualizadas correctamente."
    extra_context = {"titulo_pagina": "Editar Matrícula y Calificación"}


class MatriculaDetailView(LoginRequiredMixin, DetailView):
    model = Matricula
    template_name = "academico/matricula_detalle.html"


class MatriculaDeleteView(BaseDeleteView):
    model = Matricula
    success_url = reverse_lazy("academico:matricula_lista")


class MatriculaPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Matricula
    template_pdf = "academico/pdf/matricula_comprobante.html"
    nombre_archivo = "matricula"


# =====================================================================
# 11. TUTORÍAS
# =====================================================================
class TutoriaListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = Tutoria
    template_name = "academico/lista_generica.html"
    paginate_by = 10
    queryset = Tutoria.objects.select_related("estudiante", "profesor", "curso")
    filtro_form_class = FiltroTutoriaForm
    campos_disponibles = [
        ("fecha", "Fecha"),
        ("hora", "Hora"),
        ("estudiante", "Estudiante"),
        ("profesor", "Docente"),
        ("curso__nombre", "Asignatura"),
        ("tema", "Tema"),
        ("modalidad", "Modalidad"),
        ("estado", "Estado"),
    ]
    campos_por_defecto = ["fecha", "estudiante", "profesor", "tema", "modalidad", "estado"]
    titulo_reporte = "Listado de Tutorías Académicas"
    nombre_archivo = "tutorias"
    extra_context = {
        "titulo_pagina": "Tutorías Académicas",
        "url_crear": "academico:tutoria_crear",
        "url_detalle": "academico:tutoria_detalle",
        "url_editar": "academico:tutoria_editar",
        "url_eliminar": "academico:tutoria_eliminar",
        "url_pdf": "academico:tutoria_pdf",
    }

    def get_queryset(self):
        qs = super().get_queryset()
        rol = obtener_rol(self.request.user)
        if rol == RolUsuario.DOCENTE and hasattr(self.request.user, "profesor"):
            qs = qs.filter(profesor=self.request.user.profesor)
        elif rol == RolUsuario.ESTUDIANTE and hasattr(self.request.user, "estudiante"):
            qs = qs.filter(estudiante=self.request.user.estudiante)
        return qs

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(
                Q(tema__icontains=t)
                | Q(estudiante__apellidos__icontains=t)
                | Q(profesor__apellidos__icontains=t)
            )
        if datos.get("profesor"):
            queryset = queryset.filter(profesor=datos["profesor"])
        if datos.get("modalidad"):
            queryset = queryset.filter(modalidad=datos["modalidad"])
        if datos.get("estado"):
            queryset = queryset.filter(estado=datos["estado"])
        return queryset


class TutoriaCreateView(LoginRequiredMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    model = Tutoria
    form_class = TutoriaForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:tutoria_lista")
    success_message = "Tutoría programada correctamente."
    extra_context = {"titulo_pagina": "Nueva Tutoría", "url_lista": "academico:tutoria_lista"}


class TutoriaUpdateView(LoginRequiredMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    model = Tutoria
    form_class = TutoriaForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:tutoria_lista")
    success_message = "Tutoría actualizada correctamente."
    extra_context = {"titulo_pagina": "Editar Tutoría", "url_lista": "academico:tutoria_lista"}


class TutoriaDetailView(LoginRequiredMixin, DetailView):
    model = Tutoria
    template_name = "academico/tutoria_detalle.html"


class TutoriaDeleteView(BaseDeleteView):
    model = Tutoria
    roles_permitidos = (RolUsuario.ADMINISTRADOR, RolUsuario.DOCENTE)
    success_url = reverse_lazy("academico:tutoria_lista")


class TutoriaPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = Tutoria
    template_pdf = "academico/pdf/tutoria_ficha.html"
    nombre_archivo = "tutoria"


# =====================================================================
# 12. ESTÁNDAR DE CALIFICACIONES
# =====================================================================
class EstandarListView(LoginRequiredMixin, ExportarMixin, ListView):
    model = EstandarCalificacion
    template_name = "academico/estandar_lista.html"
    paginate_by = 10
    filtro_form_class = FiltroEstandarForm
    campos_disponibles = [
        ("nombre", "Categoría"),
        ("equivalencia", "Equivalencia"),
        ("nota_minima", "Nota Mínima"),
        ("nota_maxima", "Nota Máxima"),
        ("aprueba", "¿Aprueba?"),
        ("descripcion", "Descripción"),
    ]
    campos_por_defecto = ["nombre", "equivalencia", "nota_minima", "nota_maxima", "aprueba"]
    titulo_reporte = "Estándar de Calificaciones"
    nombre_archivo = "estandar_calificaciones"

    def filtrar(self, queryset, datos):
        if datos.get("texto"):
            t = datos["texto"]
            queryset = queryset.filter(Q(nombre__icontains=t) | Q(equivalencia__icontains=t))
        if datos.get("aprueba") in ("1", "0"):
            queryset = queryset.filter(aprueba=(datos["aprueba"] == "1"))
        return queryset

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        agg = Nota.objects.aggregate(maxima=Max("promedio"), minima=Min("promedio"), prom=Avg("promedio"))
        nota_max = agg["maxima"] or Decimal("0.00")
        nota_min = agg["minima"] or Decimal("0.00")
        mejor = (
            Estudiante.objects.select_related("carrera")
            .annotate(prom=Avg("matriculas__nota__promedio"))
            .filter(prom__isnull=False)
            .order_by("-prom")
            .first()
        )
        ctx.update(
            {
                "nota_max": nota_max,
                "nota_min": nota_min,
                "rango_notas": (nota_max - nota_min).quantize(Decimal("0.01")) if agg["maxima"] is not None else Decimal("0.00"),
                "mejor_estudiante": mejor,
            }
        )
        return ctx


class EstandarCreateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, CreateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = EstandarCalificacion
    form_class = EstandarCalificacionForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:estandar_lista")
    success_message = "Estándar de calificación registrado."
    extra_context = {"titulo_pagina": "Nuevo Estándar de Calificación", "url_lista": "academico:estandar_lista"}


class EstandarUpdateView(LoginRequiredMixin, RolRequeridoMixin, UsuarioRegistroMixin, SuccessMessageMixin, UpdateView):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)
    model = EstandarCalificacion
    form_class = EstandarCalificacionForm
    template_name = "academico/form_generico.html"
    success_url = reverse_lazy("academico:estandar_lista")
    success_message = "Estándar de calificación actualizado."
    extra_context = {"titulo_pagina": "Editar Estándar de Calificación", "url_lista": "academico:estandar_lista"}


class EstandarDetailView(LoginRequiredMixin, DetailView):
    model = EstandarCalificacion
    template_name = "academico/estandar_detalle.html"


class EstandarDeleteView(BaseDeleteView):
    model = EstandarCalificacion
    success_url = reverse_lazy("academico:estandar_lista")


class EstandarPdfView(LoginRequiredMixin, ComprobantePdfMixin, DetailView):
    model = EstandarCalificacion
    template_pdf = "academico/pdf/estandar_ficha.html"
    nombre_archivo = "estandar_calificacion"
