# DentaSys MVP desplegable

Aplicación web de demostración para gestionar pacientes ficticios, profesionales y citas odontológicas administrativas. Incluye autenticación por sesión, API FastAPI, persistencia SQL y validación de solapamientos de agenda.

## Alcance y límites
- Incluye: login de administrador, CRUD de pacientes y profesionales, creación/edición/cancelación de citas, filtro por fecha, panel de conteos y prevención de cruces de horario.
- No incluye historia clínica, diagnóstico, facturación, pagos, mensajes automáticos ni portal de paciente.
- Usar únicamente datos ficticios. Antes de un uso real con datos personales se requiere revisión de seguridad, privacidad, cumplimiento legal, roles granulares, auditoría, backups y pruebas.

## Ejecutar localmente
Requiere Python 3.11 o 3.12.

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Configurar variables de entorno antes de iniciar:

```bash
# PowerShell
$env:APP_SECRET = "una-clave-larga-y-aleatoria"
$env:ADMIN_EMAIL = "admin@dentasys.demo"
$env:ADMIN_PASSWORD = "cambia-esta-clave"
# Bash
export APP_SECRET='una-clave-larga-y-aleatoria'
export ADMIN_EMAIL='admin@dentasys.demo'
export ADMIN_PASSWORD='cambia-esta-clave'
```

```bash
uvicorn main:app --reload
```
Abrir http://127.0.0.1:8000. La documentación de API está en `/docs`; comprobación en `/health`.

Por defecto se usa SQLite local (`dentasys.db`). Para producción configura `DATABASE_URL` con PostgreSQL administrado. No uses SQLite sobre el sistema de archivos efímero de un servicio gratuito.

## Despliegue en Render
1. Sube el contenido de esta carpeta a un repositorio Git privado o público del equipo. No incluyas `.env`, contraseñas ni bases de datos.
2. Crea una base PostgreSQL administrada (Render u otro proveedor) y copia su URL interna/externa según la red del servicio.
3. En Render selecciona **New > Blueprint** y conecta el repositorio; Render detectará `render.yaml`.
4. En las variables del servicio configura `DATABASE_URL`, `ADMIN_EMAIL` y `ADMIN_PASSWORD`. `APP_SECRET` se genera automáticamente por el blueprint. Usa una contraseña fuerte y única.
5. Despliega y espera el estado Live. Comprueba `https://TU-SERVICIO.onrender.com/health`, luego inicia sesión en la raíz `/` y revisa `/docs`.
6. Prueba registro de paciente/profesional, creación/edición/cancelación de citas y el rechazo de dos citas superpuestas para el mismo profesional.

La aplicación escucha en `0.0.0.0:$PORT` como requiere Render. El servicio web puede usar el plan gratuito, pero la base de datos PostgreSQL puede tener costo o limitaciones según el proveedor/plan elegido. Confirma las condiciones vigentes antes de crear recursos.

## Evidencia para el informe
- Captura del servicio en estado Live y URL pública.
- Captura de `/health` con `status: ok`.
- Capturas de inicio de sesión, pacientes, profesionales y agenda.
- Registro de casos de prueba con fecha, resultado y responsable.
- No afirmes validación con usuarios hasta realizarla y registrar consentimiento/resultados reales.
"# DentaSys" 
