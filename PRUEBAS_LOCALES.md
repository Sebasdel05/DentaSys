# Evidencia de pruebas locales del paquete desplegable

Fecha de ejecución: 6 de diciembre de 2026 (hora del entorno de construcción: 7 de diciembre UTC).

Se ejecutaron pruebas automatizadas manuales sobre FastAPI y SQLite local mediante TestClient. No son pruebas de aceptación con usuarios ni evidencia de un despliegue público.

| Caso | Acción | Resultado observado |
|---|---|---|
| T01 | Consultar `/health` | HTTP 200; estado `ok`. |
| T02 | Iniciar sesión con cuenta de prueba configurada por entorno | HTTP 200. |
| T03 | Registrar paciente ficticio | HTTP 201. |
| T04 | Registrar profesional ficticio | HTTP 201. |
| T05 | Crear cita | HTTP 201. |
| T06 | Crear otra cita superpuesta para el mismo profesional | HTTP 409; conflicto rechazado. |

Para la entrega académica se deben repetir estos casos en la URL pública después del despliegue y guardar capturas fechadas. No se deben presentar estas pruebas locales como pruebas realizadas en el servidor ni como validación con usuarios.
