from django.db import models

class District(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
    def __str__(self):
        return self.name

class Town(models.Model):
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name="towns")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        unique_together = ("district", "slug")
    def __str__(self):
        return f"{self.name}, {self.district.name}"

class Locality(models.Model):
    town = models.ForeignKey(Town, on_delete=models.CASCADE, related_name="localities")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        unique_together = ("town", "slug")
        verbose_name_plural = "Localities"
    def __str__(self):
        return f"{self.name}, {self.town.name}"
