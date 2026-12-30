# Preguntas tipo examen

## CI/CD

### El lint pasa, pero la web devuelve `500` en todas las rutas. ¿Cómo es posible?

- A) Es imposible: si el lint pasa, el código funciona.
- B) El lint no ejecuta el código; el fallo puede estar en la configuración, por ejemplo en la contraseña de la base de datos.
- C) El lint se ha ejecutado con una versión distinta de Python.
- D) Hay que activar el formateador para que detecte errores `500`.

**Correcta: B.** El lint lee el código, no lo ejecuta: no ve variables de entorno, contraseñas ni si PostgreSQL responde.

- **A:** confunde código bien escrito con código que funciona. Eso lo comprueban los tests.
- **C:** podría cambiar qué sintaxis acepta el lint, pero no explica un `500` en marcha.
- **D:** el formateador solo cambia el aspecto del código (espacios, saltos de línea).

**Matiz:** si *falta* una variable obligatoria, la web ni arranca (en Kubernetes, `CrashLoopBackOff`). Si está pero su valor es *incorrecto*, arranca y falla al atender.
