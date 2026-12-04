from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0006_activo_marca_activo_modelo'),
    ]

    operations = [
        migrations.AddField(
            model_name='segmentoenlace',
            name='motivo_revision',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='segmentoenlace',
            name='requiere_revision',
            field=models.BooleanField(default=False),
        ),
    ]

