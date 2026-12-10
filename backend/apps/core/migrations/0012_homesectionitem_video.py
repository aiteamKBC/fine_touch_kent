import apps.core.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0011_sitesettings_cancel_fee_percent_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='homesectionitem',
            name='video',
            field=models.FileField(blank=True, help_text='Hero slides only. MP4 or WebM, up to 60 MB, played muted on a loop. The image is shown while the video loads.', upload_to='home/videos/', validators=[apps.core.models.validate_video], verbose_name='Video'),
        ),
    ]
