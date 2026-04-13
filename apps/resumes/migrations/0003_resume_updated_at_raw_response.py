from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('resumes', '0002_resume_progress_parsedresume_rebuild'),
    ]

    operations = [
        migrations.AddField(
            model_name='parsedresume',
            name='raw_response',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='resume',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AlterField(
            model_name='resume',
            name='file_url',
            field=models.CharField(blank=True, max_length=1000),
        ),
        migrations.AlterField(
            model_name='resume',
            name='job_id',
            field=models.UUIDField(db_index=True),
        ),
        migrations.AlterField(
            model_name='resume',
            name='parse_status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('processing', 'Processing'),
                    ('completed', 'Completed'),
                    ('failed', 'Failed'),
                ],
                db_index=True,
                default='pending',
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='resume',
            name='uploaded_by',
            field=models.UUIDField(db_index=True),
        ),
    ]
