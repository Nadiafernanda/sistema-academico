# =====================================================================
# academico/tests.py · Pruebas automáticas del Sistema Académico
# =====================================================================
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import (
    Carrera,
    Curso,
    EstandarCalificacion,
    EstadoNota,
    Estudiante,
    Facultad,
    Jornada,
    Matricula,
    Nota,
    PerfilUsuario,
    Periodo,
    Profesor,
    RolUsuario,
    Seccion,
    Semestre,
    Tutoria,
    Universidad,
)


class SistemaAcademicoTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("admin_test", "admin@test.ec", "pass1234")
        PerfilUsuario.objects.create(usuario=self.user, rol=RolUsuario.ADMINISTRADOR)

        self.uni = Universidad.objects.create(nombre="UNEMI", siglas="UNEMI", ciudad="Milagro")
        self.fac = Facultad.objects.create(universidad=self.uni, nombre="Ciencias e Ingenierías")
        self.car_sof = Carrera.objects.create(facultad=self.fac, codigo="SOF", nombre="Software")
        self.car_adm = Carrera.objects.create(facultad=self.fac, codigo="ADM", nombre="Administración")
        self.sem = Semestre.objects.create(numero=1, nombre="Primero")
        self.per = Periodo.objects.create(
            nombre="2026-2", fecha_inicio=date(2026, 9, 1), fecha_fin=date(2027, 2, 28), activo=True
        )
        self.curso = Curso.objects.create(
            carrera=self.car_sof, semestre=self.sem, codigo="SOF-101", nombre="POO", creditos=4
        )
        self.prof = Profesor.objects.create(cedula="0911111111", nombres="Daniel", apellidos="Vera")
        self.sec = Seccion.objects.create(
            curso=self.curso, periodo=self.per, profesor=self.prof, paralelo="A1", jornada=Jornada.DIURNA, cupo=1
        )
        self.est1 = Estudiante.objects.create(
            cedula="0912345678", nombres="Ana", apellidos="Pérez", carrera=self.car_sof
        )
        self.est2 = Estudiante.objects.create(
            cedula="0987654321", nombres="Luis", apellidos="Mora", carrera=self.car_sof
        )
        self.est_adm = Estudiante.objects.create(
            cedula="0922222222", nombres="Eva", apellidos="Ruiz", carrera=self.car_adm
        )
        self.mat = Matricula.objects.create(estudiante=self.est1, seccion=self.sec)
        self.nota = Nota.objects.create(matricula=self.mat, n1=Decimal("90"), n2=Decimal("85"), n3=Decimal("95"))
        self.tutoria = Tutoria.objects.create(
            estudiante=self.est1, profesor=self.prof, curso=self.curso, tema="Repaso POO"
        )
        self.estandar = EstandarCalificacion.objects.create(
            nombre="Excelente", equivalencia="A", nota_minima=Decimal("90"), nota_maxima=Decimal("100"), aprueba=True
        )

    def test_requiere_login(self):
        resp = self.client.get(reverse("academico:inicio"))
        self.assertEqual(resp.status_code, 302)

    def test_calculo_nota_aprobado_y_reprobado(self):
        self.assertEqual(self.nota.promedio, Decimal("90.00"))
        self.assertEqual(self.nota.estado, EstadoNota.APROBADO)

        self.nota.n1 = Decimal("50")
        self.nota.n2 = Decimal("55")
        self.nota.n3 = Decimal("60")
        self.nota.save()
        self.assertEqual(self.nota.estado, EstadoNota.REPROBADO)

    def test_validacion_carrera_y_cupo_en_matricula(self):
        # Carrera distinta
        m_otra = Matricula(estudiante=self.est_adm, seccion=self.sec)
        with self.assertRaises(ValidationError):
            m_otra.full_clean()

        # Cupo lleno (cupo=1 y ya está est1)
        m_lleno = Matricula(estudiante=self.est2, seccion=self.sec)
        with self.assertRaises(ValidationError):
            m_lleno.full_clean()

    def test_listas_y_exportaciones_excel_pdf_word(self):
        self.client.force_login(self.user)
        rutas_lista = [
            "academico:inicio",
            "academico:universidad_lista",
            "academico:facultad_lista",
            "academico:carrera_lista",
            "academico:semestre_lista",
            "academico:periodo_lista",
            "academico:curso_lista",
            "academico:profesor_lista",
            "academico:estudiante_lista",
            "academico:seccion_lista",
            "academico:matricula_lista",
            "academico:tutoria_lista",
            "academico:estandar_lista",
        ]
        for ruta in rutas_lista:
            r = self.client.get(reverse(ruta))
            self.assertEqual(r.status_code, 200, f"Falló {ruta}")

        # Exportaciones filtradas de estudiantes
        url_est = reverse("academico:estudiante_lista")
        r_excel = self.client.get(url_est + "?texto=Ana&exportar=excel")
        self.assertEqual(r_excel.status_code, 200)
        self.assertIn("spreadsheetml", r_excel["Content-Type"])

        r_word = self.client.get(url_est + "?texto=Ana&exportar=word")
        self.assertEqual(r_word.status_code, 200)
        self.assertIn("wordprocessingml", r_word["Content-Type"])

        r_pdf = self.client.get(url_est + "?texto=Ana&exportar=pdf")
        self.assertEqual(r_pdf.status_code, 200)
        self.assertTrue(r_pdf.content.startswith(b"%PDF"))

    def test_certificado_qr_pdf_word_y_verificacion(self):
        self.client.force_login(self.user)
        r_pdf = self.client.get(reverse("academico:estudiante_pdf", args=[self.est1.pk]))
        self.assertEqual(r_pdf.status_code, 200)
        self.assertTrue(r_pdf.content.startswith(b"%PDF"))

        r_word = self.client.get(reverse("academico:estudiante_word", args=[self.est1.pk]))
        self.assertEqual(r_word.status_code, 200)
        self.assertIn("wordprocessingml", r_word["Content-Type"])

        r_verif = self.client.get(reverse("academico:verificar_certificado", args=[self.est1.codigo_certificado]))
        self.assertEqual(r_verif.status_code, 200)
        self.assertContains(r_verif, self.est1.nombre_completo)
