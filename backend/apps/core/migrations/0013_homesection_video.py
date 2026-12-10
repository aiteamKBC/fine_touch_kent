import apps.core.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0012_homesectionitem_video'),
    ]

    operations = [
        migrations.AddField(
            model_name='homesection',
            name='video',
            field=models.FileField(blank=True, help_text='Hero only. Replaces the photo with a muted looping video (MP4 or WebM). The image above is shown while the video loads.', upload_to='home/videos/', validators=[apps.core.models.validate_video], verbose_name='Background video'),
        ),
    ]
