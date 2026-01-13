from django.db import models

class Course(models.Model):
    name = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    weekly_hours = models.DecimalField(max_digits=5, decimal_places=2)
    daily_teaching_limit = models.DecimalField(max_digits=4, decimal_places=2)

    def __str__(self):
        return self.name

class Module(models.Model):
    course = models.ForeignKey(Course, related_name='modules', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    order = models.IntegerField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.name} - {self.name}"

class Chapter(models.Model):
    module = models.ForeignKey(Module, related_name='chapters', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    order = models.IntegerField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.module.name} - {self.name}"

class Topic(models.Model):
    chapter = models.ForeignKey(Chapter, related_name='topics', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    order = models.IntegerField()
    content = models.TextField(blank=True, null=True) # Content for Llama analysis
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    complexity_score = models.IntegerField(null=True, blank=True)
    pedagogical_notes = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.chapter.name} - {self.name}"

class BenchmarkTable(models.Model):
    topic_category = models.CharField(max_length=255)
    blooms_level = models.CharField(max_length=50)
    difficulty = models.FloatField()  # 1-10
    time_weight = models.FloatField()  # Hrs
    embedding = models.JSONField(default=list)  # 384-dim vector

    def __str__(self):
        return self.topic_category

class SyllabusUpload(models.Model):
    raw_content = models.JSONField(default=dict) # Stores the input JSON
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='pending')  # pending, processing, completed, failed
    result = models.JSONField(null=True, blank=True)
