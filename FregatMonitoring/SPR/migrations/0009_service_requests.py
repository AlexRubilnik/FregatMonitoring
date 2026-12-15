from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('SPR', '0008_auto_20250828_1103'),
    ]

    operations = [
        migrations.CreateModel(
            name='ServiceRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('author', models.CharField(max_length=150)),
                ('problem_description', models.TextField()),
                ('process_stopped', models.BooleanField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('equipment', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='SPR.equipment')),
                ('location', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='SPR.locations')),
                ('node', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='SPR.nodes')),
                ('section', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='SPR.sections')),
            ],
            options={
                'db_table': 'Service_requests',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='ServiceRequestPhoto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image', models.FileField(upload_to='service_requests/%Y/%m/%d/')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('service_request', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='photos', to='SPR.servicerequest')),
            ],
            options={
                'db_table': 'Service_request_photos',
            },
        ),
        migrations.CreateModel(
            name='ServiceRequestService',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('service', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='SPR.services')),
                ('service_request', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='SPR.servicerequest')),
            ],
            options={
                'db_table': 'Service_request_services',
            },
        ),
        migrations.AddField(
            model_name='servicerequest',
            name='services',
            field=models.ManyToManyField(related_name='service_requests', through='SPR.ServiceRequestService', to='SPR.services'),
        ),
        migrations.AddConstraint(
            model_name='servicerequestservice',
            constraint=models.UniqueConstraint(fields=('service_request', 'service'), name='unique_service_per_request'),
        ),
    ]
