import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('resumes', '0001_initial'),
    ]

    operations = [
        # Add progress fields to Resume
        migrations.AddField(
            model_name='resume',
            name='parse_progress',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='resume',
            name='parse_step',
            field=models.CharField(blank=True, max_length=100),
        ),

        # Drop all old ParsedResume fields except id, resume, parsed_at
        migrations.RemoveField(model_name='parsedresume', name='full_name'),
        migrations.RemoveField(model_name='parsedresume', name='email'),
        migrations.RemoveField(model_name='parsedresume', name='phone'),
        migrations.RemoveField(model_name='parsedresume', name='linkedin_url'),
        migrations.RemoveField(model_name='parsedresume', name='location'),
        migrations.RemoveField(model_name='parsedresume', name='summary'),
        migrations.RemoveField(model_name='parsedresume', name='skills'),
        migrations.RemoveField(model_name='parsedresume', name='experience_years'),
        migrations.RemoveField(model_name='parsedresume', name='education'),
        migrations.RemoveField(model_name='parsedresume', name='work_history'),
        migrations.RemoveField(model_name='parsedresume', name='certifications'),
        migrations.RemoveField(model_name='parsedresume', name='languages'),
        migrations.RemoveField(model_name='parsedresume', name='raw_text'),

        # Add new fields
        migrations.AddField(
            model_name='parsedresume',
            name='full_name',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='parsedresume',
            name='email',
            field=models.EmailField(blank=True),
        ),
        migrations.AddField(
            model_name='parsedresume',
            name='phone',
            field=models.CharField(blank=True, max_length=30),
        ),
        migrations.AddField(
            model_name='parsedresume',
            name='experience_years',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='parsedresume',
            name='parsed_data',
            field=models.JSONField(default=dict),
        ),
    ]
