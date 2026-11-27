# =====================================================================
# academico/forms.py · Formularios CRUD y de filtros con Bootstrap 5
# =====================================================================
from django import forms
from django.forms import inlineformset_factory

from .models import (
    Carrera,
    Curso,
    EstandarCalificacion,
    EstadoNota,
    EstadoTutoria,
    Estudiante,
    Facultad,
    Jornada,
    Matricula,
    ModalidadTutoria,
    Nota,
    Periodo,
    Profesor,
    Seccion,
    Semestre,
    Tutoria,
    Universidad,
)


class BootstrapFormMixin:
    """Aplica clases de Bootstrap 5 automáticamente a todos los campos del formulario."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = (widget.attrs.get("class", "") + " form-check-input").strip()
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs["class"] = (widget.attrs.get("class", "") + " form-select form-select-sm").strip()
            else:
                widget.attrs["class"] = (widget.attrs.get("class", "") + " form-control form-control-sm").strip()


def validar_cedula_10(cedula):
    if not cedula or not cedula.isdigit() or len(cedula) != 10:
        raise forms.ValidationError("La cédula debe tener exactamente 10 dígitos numéricos.")
    return cedula


# =====================================================================
# FORMULARIOS CRUD
# =====================================================================
class UniversidadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Universidad
        fields = ["nombre", "siglas", "ciudad", "logo"]


class FacultadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Facultad
        fields = ["universidad", "nombre", "decano"]


class CarreraForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Carrera
        fields = ["facultad", "codigo", "nombre", "duracion_semestres"]

    def clean_codigo(self):
        return self.cleaned_data["codigo"].strip().upper()


class SemestreForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Semestre
        fields = ["numero", "nombre"]


class PeriodoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Periodo
        fields = ["nombre", "fecha_inicio", "fecha_fin", "activo"]
        widgets = {
            "fecha_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "fecha_fin": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }


class CursoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Curso
        fields = ["carrera", "semestre", "codigo", "nombre", "creditos"]

    def clean_codigo(self):
        return self.cleaned_data["codigo"].strip().upper()


class ProfesorForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profesor
        fields = ["cedula", "nombres", "apellidos", "email", "titulo"]

    def clean_cedula(self):
        return validar_cedula_10(self.cleaned_data["cedula"])


class EstudianteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Estudiante
        fields = ["cedula", "nombres", "apellidos", "email", "telefono", "fecha_nacimiento", "carrera", "foto"]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_cedula(self):
        return validar_cedula_10(self.cleaned_data["cedula"])


class SeccionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Seccion
        fields = ["curso", "periodo", "profesor", "paralelo", "jornada", "cupo"]


class SeccionChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj} ({obj.inscritos}/{obj.cupo})"


class MatriculaForm(BootstrapFormMixin, forms.ModelForm):
    seccion = SeccionChoiceField(
        queryset=Seccion.objects.select_related("curso", "periodo", "profesor").filter(periodo__activo=True),
        label="Sección (inscritos/cupo)",
    )

    class Meta:
        model = Matricula
        fields = ["estudiante", "seccion", "fecha"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }


NotaFormSet = inlineformset_factory(
    Matricula,
    Nota,
    fields=["n1", "n2", "n3"],
    extra=1,
    max_num=1,
    can_delete=False,
    widgets={
        "n1": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.01", "min": "0", "max": "100"}),
        "n2": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.01", "min": "0", "max": "100"}),
        "n3": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.01", "min": "0", "max": "100"}),
    },
)


class TutoriaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Tutoria
        fields = ["estudiante", "profesor", "curso", "tema", "fecha", "hora", "modalidad", "estado", "observaciones"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }


class EstandarCalificacionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = EstandarCalificacion
        fields = ["nombre", "equivalencia", "nota_minima", "nota_maxima", "aprueba", "descripcion"]


# =====================================================================
# FORMULARIOS DE FILTRO
# =====================================================================
class FiltroUniversidadForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Nombre o siglas", required=False)
    ciudad = forms.CharField(label="Ciudad", required=False)


class FiltroFacultadForm(BootstrapFormMixin, forms.Form):
    universidad = forms.ModelChoiceField(queryset=Universidad.objects.all(), required=False, label="Universidad")
    texto = forms.CharField(label="Nombre o decano", required=False)


class FiltroCarreraForm(BootstrapFormMixin, forms.Form):
    universidad = forms.ModelChoiceField(queryset=Universidad.objects.all(), required=False, label="Universidad")
    facultad = forms.ModelChoiceField(queryset=Facultad.objects.all(), required=False, label="Facultad")
    texto = forms.CharField(label="Código o nombre", required=False)


class FiltroPeriodoForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Nombre", required=False)
    activo = forms.ChoiceField(
        label="Estado",
        required=False,
        choices=[("", "Todos"), ("1", "Activo"), ("0", "Inactivo")],
    )


class FiltroCursoForm(BootstrapFormMixin, forms.Form):
    carrera = forms.ModelChoiceField(queryset=Carrera.objects.all(), required=False, label="Carrera")
    semestre = forms.ModelChoiceField(queryset=Semestre.objects.all(), required=False, label="Semestre")
    texto = forms.CharField(label="Código o nombre", required=False)


class FiltroProfesorForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Cédula o apellidos", required=False)
    periodo = forms.ModelChoiceField(queryset=Periodo.objects.all(), required=False, label="Periodo")


class FiltroEstudianteForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Nombre o cédula", required=False)
    carrera = forms.ModelChoiceField(queryset=Carrera.objects.all(), required=False, label="Carrera")
    facultad = forms.ModelChoiceField(queryset=Facultad.objects.all(), required=False, label="Facultad")
    nacido_desde = forms.DateField(
        label="Nacido desde", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    nacido_hasta = forms.DateField(
        label="Nacido hasta", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )


class FiltroSeccionForm(BootstrapFormMixin, forms.Form):
    periodo = forms.ModelChoiceField(queryset=Periodo.objects.all(), required=False, label="Periodo")
    carrera = forms.ModelChoiceField(queryset=Carrera.objects.all(), required=False, label="Carrera")
    jornada = forms.ChoiceField(
        label="Jornada", required=False, choices=[("", "Todas")] + list(Jornada.choices)
    )
    profesor = forms.ModelChoiceField(queryset=Profesor.objects.all(), required=False, label="Profesor")


class FiltroMatriculaForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Cédula o apellido", required=False)
    periodo = forms.ModelChoiceField(queryset=Periodo.objects.all(), required=False, label="Periodo")
    carrera = forms.ModelChoiceField(queryset=Carrera.objects.all(), required=False, label="Carrera")
    curso = forms.ModelChoiceField(queryset=Curso.objects.all(), required=False, label="Curso")
    jornada = forms.ChoiceField(
        label="Jornada", required=False, choices=[("", "Todas")] + list(Jornada.choices)
    )
    estado = forms.ChoiceField(
        label="Estado", required=False, choices=[("", "Todos")] + list(EstadoNota.choices)
    )
    promedio_desde = forms.DecimalField(label="Promedio mín.", required=False, min_value=0, max_value=100)
    promedio_hasta = forms.DecimalField(label="Promedio máx.", required=False, min_value=0, max_value=100)


class FiltroTutoriaForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Tema, estudiante o docente", required=False)
    profesor = forms.ModelChoiceField(queryset=Profesor.objects.all(), required=False, label="Docente")
    modalidad = forms.ChoiceField(
        label="Modalidad", required=False, choices=[("", "Todas")] + list(ModalidadTutoria.choices)
    )
    estado = forms.ChoiceField(
        label="Estado", required=False, choices=[("", "Todos")] + list(EstadoTutoria.choices)
    )


class FiltroEstandarForm(BootstrapFormMixin, forms.Form):
    texto = forms.CharField(label="Categoría o equivalencia", required=False)
    aprueba = forms.ChoiceField(
        label="¿Aprueba?", required=False, choices=[("", "Todos"), ("1", "Sí aprueba"), ("0", "No aprueba")]
    )
