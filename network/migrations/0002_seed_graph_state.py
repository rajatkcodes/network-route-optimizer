import uuid

from django.db import migrations

GRAPH_STATE_PK = 1


def seed(apps, schema_editor):  # pylint: disable=unused-argument
    GraphState = apps.get_model("network", "GraphState")
    GraphState.objects.get_or_create(pk=GRAPH_STATE_PK, defaults={"revision": uuid.uuid4().hex})


class Migration(migrations.Migration):
    dependencies = [("network", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
