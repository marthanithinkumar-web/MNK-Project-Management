from django.db import migrations


def seed_projects(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    for slug, name in (
        ("posp", "POSP"),
        ("fileweave", "FileWeave"),
        ("max", "Max"),
        ("mnk-cloud", "MNK Cloud"),
        ("mnk-os", "MNK OS"),
        ("railconnect", "RailConnect"),
    ):
        Project.objects.using(schema_editor.connection.alias).get_or_create(
            slug=slug, defaults={"name": name}
        )


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]
    operations = [migrations.RunPython(seed_projects, migrations.RunPython.noop)]
