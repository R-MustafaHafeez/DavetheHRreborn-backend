# Generated manually — adds frontend-matching status choices to Candidate model
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('candidates', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='candidate',
            name='status',
            field=models.CharField(
                choices=[
                    ('new', 'New'),
                    ('pending', 'Pending'),
                    ('analyzing', 'Analyzing'),
                    ('shortlisted', 'Shortlisted'),
                    ('rejected', 'Rejected'),
                    ('ai_interviewed', 'AI Interviewed'),
                    ('hr_screened', 'HR Screened'),
                    ('interview_scheduled', 'Interview Scheduled'),
                    ('meeting_scheduled', 'Meeting Scheduled'),
                    ('interview_done', 'Interview Done'),
                    ('onsite_interviewed', 'Onsite Interviewed'),
                    ('offered', 'Offered'),
                    ('accepted', 'Accepted'),
                    ('hired', 'Hired'),
                    ('withdrawn', 'Withdrawn'),
                ],
                default='new',
                max_length=30,
            ),
        ),
    ]
