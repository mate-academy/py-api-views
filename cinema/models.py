from django.db import models


class Genre(models.Model):
    name = models.CharField(max_length=55, unique=True)


class Actor(models.Model):
    first_name = models.CharField(max_length=77)
    last_name = models.CharField(max_length=77)


class CinemaHall(models.Model):
    name = models.CharField(max_length=77)
    rows = models.PositiveIntegerField()
    seats_in_row = models.PositiveIntegerField()


class Movie(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    actors = models.ManyToManyField(Actor, related_name="movies", blank=True)
    genres = models.ManyToManyField(Genre, related_name="movies", blank=True)
    duration = models.IntegerField()

    def __str__(self):
        return self.title
