# Agrega el estado en que se recibe el libro al devolverlo (buen o mal estado) y sus observaciones.

from django.db import migrations, models


class AgregarCampoSiFalta(migrations.AddField):
    """AddField que no falla si la columna ya existe (por ejemplo, si la tabla se creó con
    database/schema.sql, que ya incluye estas columnas)."""

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        modelo = to_state.apps.get_model(app_label, self.model_name)
        with schema_editor.connection.cursor() as cursor:
            columnas = {
                c.name
                for c in schema_editor.connection.introspection.get_table_description(
                    cursor, modelo._meta.db_table
                )
            }
        if self.name in columnas:
            return
        super().database_forwards(app_label, schema_editor, from_state, to_state)


class Migration(migrations.Migration):

    dependencies = [
        ("prestamos", "0001_initial"),
    ]

    operations = [
        AgregarCampoSiFalta(
            model_name="prestamo",
            name="estado_devolucion",
            field=models.CharField(
                blank=True,
                choices=[("BUENO", "Buen estado"), ("MALO", "Mal estado")],
                default="",
                max_length=10,
            ),
        ),
        AgregarCampoSiFalta(
            model_name="prestamo",
            name="observaciones_devolucion",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
    ]
