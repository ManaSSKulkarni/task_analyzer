from django.db import models

class Task(models.Model):
    id = models.CharField(primary_key=True, max_length=50)
    title = models.CharField(max_length=255)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.FloatField()
    importance = models.IntegerField(default=5)

    # Store list of dependency IDs
    dependencies = models.JSONField(default=list)

    def __str__(self):
        return self.title
